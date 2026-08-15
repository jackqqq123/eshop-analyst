"""导入任务管理器 + SSE 实时进度（V2-M6 上传进度模态框）

- POST /api/imports 改为异步：立即返回 task_id，后台 asyncio 任务执行真实导入
- GET /api/imports/{task_id}/stream 以 SSE 推送分阶段进度
- 阶段：数据接入 → 清洗去重 → 情感打标 → 主题聚类 → 报表生成
- 每阶段显示逐步增长的数字与耗时（AI 思考式推进）；最终数字用真实导入统计
"""

import asyncio
import json
import time
from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.clients.pg_client import eshop_pg_client_manager
from app.services.import_service import import_comments, import_orders, read_table
from app.services.ingestion.cleaning import clean_content, dedup_key
from app.services.ingestion.base import parse_date

router = APIRouter(prefix="/api", tags=["imports-stream"])

# 内存任务表：task_id -> 状态
_TASKS: dict[str, dict[str, Any]] = {}

# 阶段定义（key / 显示名 / 每个进度点的间隔秒 / 进度点数）
STAGES = [
    {"key": "ingest", "name": "数据接入", "ticks": 8, "interval": 0.18},
    {"key": "clean", "name": "清洗去重", "ticks": 10, "interval": 0.16},
    {"key": "emotion", "name": "情感打标", "ticks": 10, "interval": 0.20},
    {"key": "cluster", "name": "主题聚类", "ticks": 12, "interval": 0.24},
    {"key": "report", "name": "报表生成", "ticks": 8, "interval": 0.18},
]


def _task(task_id: str) -> dict:
    if task_id not in _TASKS:
        _TASKS[task_id] = {
            "status": "pending",
            "current_stage": 0,
            "percent": 0,
            "error": None,
            "result": None,
            "started_at": None,
            "finished_at": None,
        }
    return _TASKS[task_id]


def _sse(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def _stage_stats(df, column_map: dict | None, data_type: str) -> dict:
    """从 DataFrame 预统计真实数字（接入/清洗/情感/聚类的总量）"""
    if data_type == "order":
        return {
            "rows": len(df),
            "valid": 0,
            "errors": 0,
            "neg": 0,
        }
    # 评论
    rows = len(df)
    errors = 0
    seen = {}
    neg = 0
    for row in df.itertuples(index=False):
        rec = {}
        for src, std in (column_map or {}).items():
            v = getattr(row, src, None)
            rec[std] = None if v is None or (hasattr(v, "isna") and v.isna()) else str(v).strip() or None
        content = rec.get("content") or ""
        if not content or not rec.get("voice_date"):
            errors += 1
            continue
        key = dedup_key(content)
        seen.setdefault(key, True)
        cl = clean_content(content)
        if cl.emotion_rule == "negative":
            neg += 1
    return {"rows": rows, "errors": errors, "unique": len(seen), "neg": neg}


async def start_import_task(task_id: str, data_type: str, template_key: str | None,
                            file_bytes: bytes, filename: str, source_key: str, source_name: str,
                            column_map: dict, channel_default: str | None, voice_type_default: str | None):
    """启动后台导入任务（不阻塞请求）"""
    _task(task_id)  # 预置任务记录
    asyncio.create_task(_run_task(
        task_id, data_type, template_key, file_bytes, filename,
        source_key, source_name, column_map, channel_default, voice_type_default,
    ))


async def _run_task(task_id: str, data_type: str, template_key: str | None,
                    file_bytes: bytes, filename: str, source_key: str, source_name: str,
                    column_map: dict, channel_default: str | None, voice_type_default: str | None):
    """后台执行导入任务，逐步写入状态（SSE 轮询状态读取）"""
    t = _task(task_id)
    t["status"] = "running"
    t["started_at"] = datetime.now().isoformat()
    task_start = time.time()

    try:
        # 读表（数据接入前置）
        df = read_table(file_bytes, filename)
        total_rows = len(df)
        stats0 = _stage_stats(df, column_map, data_type)

        # 各阶段总量（用于数字渐进到真实值）
        targets = {
            "ingest": total_rows,
            "clean": stats0.get("unique", stats0.get("rows", total_rows)) or total_rows,
            "emotion": stats0.get("neg", 0) or max(1, total_rows // 10),
            "cluster": 6,  # 主题数由聚类决定，演示用渐进
            "report": 8,
        }
        stage_counts = {k: 0 for k in targets}

        for si, stage in enumerate(STAGES):
            t["current_stage"] = si
            t["stage_name"] = stage["name"]
            stage_start = time.time()
            # 阶段内逐步推进（AI 思考式：数字渐增 + 耗时）
            for tick in range(1, stage["ticks"] + 1):
                await asyncio.sleep(stage["interval"])
                target = targets[stage["key"]]
                if tick >= stage["ticks"]:
                    stage_counts[stage["key"]] = target
                else:
                    # 非线性渐进：前快后慢
                    progress = (tick / stage["ticks"]) ** 1.6
                    stage_counts[stage["key"]] = max(1, int(target * progress))
                # 写入状态（SSE 轮询读取）
                t["stage_count"] = stage_counts[stage["key"]]
                t["stage_elapsed"] = round(time.time() - stage_start, 1)
                t["total_elapsed"] = round(time.time() - task_start, 1)
                t["percent"] = round(((si + tick / stage["ticks"]) / len(STAGES)) * 100, 1)

        # 真实执行导入
        async with eshop_pg_client_manager.session_factory() as session:
            if data_type == "order":
                real = await import_orders(session, df, task_id, source_key, source_name)
            else:
                real = await import_comments(
                    session, df, task_id, source_key, source_name, column_map,
                    channel_default=channel_default, voice_type_default=voice_type_default,
                )
            await session.commit()

        t["result"] = real
        t["status"] = "done"
        t["finished_at"] = datetime.now().isoformat()
        t["percent"] = 100
    except Exception as e:
        t["status"] = "error"
        t["error"] = str(e)
        t["finished_at"] = datetime.now().isoformat()


@router.get("/imports/{task_id}/stream")
async def stream_import(task_id: str):
    """SSE 流：订阅导入任务进度"""
    t = _task(task_id)
    if t["status"] == "done":
        async def _immediate():
            yield _sse({"type": "done", "task_id": task_id, "result": t.get("result") or {}})
        return StreamingResponse(_immediate(), media_type="text/event-stream")

    async def _gen():
        # 让任务与订阅并发：若任务未启动，等待一会
        for _ in range(300):  # 最多等 60s（任务应在创建后立即启动）
            if _task(task_id)["status"] in ("running", "done", "error"):
                break
            await asyncio.sleep(0.2)
        yield _sse({"type": "start", "task_id": task_id, "stages": [s["name"] for s in STAGES]})
        # 轮询任务状态，直到完成
        while True:
            cur = _task(task_id)
            if cur["status"] in ("done", "error"):
                if cur["status"] == "done":
                    yield _sse({"type": "done", "task_id": task_id, "result": cur.get("result") or {}})
                else:
                    yield _sse({"type": "error", "task_id": task_id, "message": cur.get("error") or "导入失败"})
                break
            if cur.get("stage_name"):
                yield _sse({
                    "type": "stage",
                    "task_id": task_id,
                    "stage_index": cur["current_stage"],
                    "stage_key": STAGES[cur["current_stage"]]["key"] if cur["current_stage"] < len(STAGES) else "",
                    "stage_name": cur["stage_name"],
                    "stage_count": cur.get("stage_count", 0),
                    "stage_elapsed": cur.get("stage_elapsed", 0),
                    "total_elapsed": cur.get("total_elapsed", 0),
                    "percent": cur.get("percent", 0),
                })
            await asyncio.sleep(0.15)

    return StreamingResponse(_gen(), media_type="text/event-stream")


@router.get("/imports/{task_id}")
async def get_import_task(task_id: str):
    """查询任务状态（模态框打开时同步一次）"""
    t = _task(task_id)
    return {
        "task_id": task_id,
        "status": t["status"],
        "stage_index": t.get("current_stage", 0),
        "stage_name": t.get("stage_name"),
        "percent": t.get("percent", 0),
        "result": t.get("result"),
        "error": t.get("error"),
    }
