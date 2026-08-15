"""imports 路由：数据录入模块（V2-M1 F3）

- POST /api/imports：multipart 上传 CSV/Excel + data_type + template_key / column_map，行级校验后入库
- GET/POST/DELETE /api/imports/templates：模板注册表（预置 + 自定义）
- GET /api/imports/batches：导入批次（查 sources）
- GET/POST /api/imports/connectors + GET /{id}：API 连接器注册表（本版只配置不调用）
"""

import io
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import ImportTemplateORM, SourceORM
from app.services.import_service import (
    PRESET_TEMPLATES,
    read_table,
    import_comments,
    import_orders,
)

router = APIRouter(prefix="/api", tags=["imports"])


# ---------- 连接器注册表（本版只配置不调用，内存态） ----------
DEFAULT_CONNECTORS = [
    {
        "id": "qianniu",
        "name": "千牛开放平台",
        "platform": "千牛",
        "enabled": False,
        "auth_endpoint": "https://open.taobao.com/oauth/authorize",
        "auth_type": "oauth2",
        "field_map": {"评价内容": "content", "评价时间": "voice_date", "订单号": "order_no"},
        "note": "需商家授权 token；本版本只配置不调用，后续扩展真实实现时写入技术文档",
    },
    {
        "id": "taobao",
        "name": "淘宝开放平台",
        "platform": "淘宝",
        "enabled": False,
        "auth_endpoint": "https://open.taobao.com/oauth/authorize",
        "auth_type": "oauth2",
        "field_map": {"商品退款状态": "refund_status", "子订单编号": "sub_order_no"},
        "note": "订单/退款接口需商家授权；本版本只配置不调用",
    },
    {
        "id": "jd",
        "name": "京东开放平台",
        "platform": "京东",
        "enabled": False,
        "auth_endpoint": "https://open.jd.com/oauth2/authorize",
        "auth_type": "oauth2",
        "field_map": {"评价内容": "content", "评价时间": "voice_date"},
        "note": "京麦商家后台导出 CSV 可直接走文件导入；API 仅配置",
    },
    {
        "id": "pdd",
        "name": "拼多多开放平台",
        "platform": "拼多多",
        "enabled": False,
        "auth_endpoint": "https://open.pinduoduo.com/application/document/browse",
        "auth_type": "oauth2",
        "field_map": {"评价内容": "content", "评价时间": "voice_date"},
        "note": "仅配置占位，不调用",
    },
]

# 内存连接器注册表（后续可落库）
_CONNECTORS: dict[str, dict] = {c["id"]: dict(c) for c in DEFAULT_CONNECTORS}


class ConnectorIn(BaseModel):
    id: str
    name: str | None = None
    platform: str | None = None
    enabled: bool | None = False
    auth_endpoint: str | None = None
    auth_type: str | None = None
    field_map: dict | None = None
    note: str | None = None


# ---------- 模板 ----------

async def ensure_preset_templates(session) -> None:
    """预置模板落库（幂等）；已存在的预置模板若 column_map 与代码定义不同则更新（V2-M2 F6 评分列）"""
    existing = {
        t.template_key: t
        for t in (await session.execute(select(ImportTemplateORM))).scalars().all()
    }
    added = 0
    updated = 0
    for t in PRESET_TEMPLATES:
        cur = existing.get(t["template_key"])
        if cur is None:
            session.add(ImportTemplateORM(
                template_key=t["template_key"],
                platform=t.get("platform"),
                content_type=t.get("content_type"),
                name=t.get("name"),
                column_map=t["column_map"],
                channel_default=t.get("channel_default"),
                voice_type_default=t.get("voice_type_default"),
                is_preset=True,
            ))
            added += 1
            continue
        if cur.is_preset and (cur.column_map or {}) != t["column_map"]:
            cur.column_map = t["column_map"]
            updated += 1
    if added or updated:
        await session.flush()


def _tmpl_dict(t):
    return {
        "id": t.id,
        "template_key": t.template_key,
        "platform": t.platform,
        "content_type": t.content_type,
        "name": t.name,
        "column_map": t.column_map or {},
        "channel_default": t.channel_default,
        "voice_type_default": t.voice_type_default,
        "is_preset": t.is_preset,
    }


@router.get("/imports/templates")
async def list_templates():
    async with eshop_pg_client_manager.session_factory() as session:
        await ensure_preset_templates(session)
        await session.commit()
        rows = (await session.execute(
            select(ImportTemplateORM).order_by(ImportTemplateORM.id)
        )).scalars().all()
    return [_tmpl_dict(t) for t in rows]


class TemplateIn(BaseModel):
    template_key: str
    name: str | None = None
    platform: str | None = "通用"
    content_type: str | None = "review"
    column_map: dict
    channel_default: str | None = None
    voice_type_default: str | None = None


@router.post("/imports/templates")
async def create_template(body: TemplateIn):
    async with eshop_pg_client_manager.session_factory() as session:
        exists = (await session.execute(
            select(ImportTemplateORM).where(ImportTemplateORM.template_key == body.template_key)
        )).scalar_one_or_none()
        if exists:
            raise HTTPException(409, f"template_key 已存在: {body.template_key}")
        t = ImportTemplateORM(
            template_key=body.template_key,
            name=body.name or body.template_key,
            platform=body.platform,
            content_type=body.content_type,
            column_map=body.column_map,
            channel_default=body.channel_default,
            voice_type_default=body.voice_type_default,
            is_preset=False,
        )
        session.add(t)
        await session.commit()
        await session.refresh(t)
    return _tmpl_dict(t)


@router.delete("/imports/templates/{tid}")
async def delete_template(tid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        t = (await session.execute(
            select(ImportTemplateORM).where(ImportTemplateORM.id == tid)
        )).scalar_one_or_none()
        if not t:
            raise HTTPException(404, "template not found")
        if t.is_preset:
            raise HTTPException(400, "预置模板不可删除")
        await session.delete(t)
        await session.commit()
    return {"ok": True}


# ---------- 数据导入 ----------

@router.post("/imports")
async def do_import(
    data_type: str = Form(..., description="comment|order"),
    template_key: str | None = Form(None),
    source_key: str | None = Form(None),
    source_name: str | None = Form(None),
    file: UploadFile = File(...),
):
    """上传 CSV/Excel 导入评论或订单数据。

    改为异步：立即返回 task_id，后台任务执行导入（含阶段进度），
    前端用 SSE（/api/imports/{task_id}/stream）订阅进度并展示模态框。
    """
    if data_type not in ("comment", "order"):
        raise HTTPException(400, "data_type 必须是 comment|order")

    filename = file.filename or "upload.csv"
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(400, "空文件")

    async with eshop_pg_client_manager.session_factory() as session:
        await ensure_preset_templates(session)
        await session.commit()

        if template_key:
            t = (await session.execute(
                select(ImportTemplateORM).where(ImportTemplateORM.template_key == template_key)
            )).scalar_one_or_none()
            if not t:
                raise HTTPException(404, f"模板不存在: {template_key}")
            # 兜底：模板类型必须与 data_type 匹配（review 模板=评论数据，order=订单）
            if t.content_type == "order":
                if data_type != "order":
                    raise HTTPException(400, f"模板 {template_key} 是订单模板，不能用于评论数据导入")
            else:
                if data_type != "comment":
                    raise HTTPException(400, f"模板 {template_key} 是评论模板，不能用于订单数据导入")
            column_map = t.column_map or {}
            channel_default = t.channel_default
            voice_type_default = t.voice_type_default
            content_type = t.content_type or data_type
        else:
            if data_type == "comment":
                raise HTTPException(400, "评论导入需要 template_key 或 column_map")
            column_map = {}
            channel_default = None
            voice_type_default = None
            content_type = data_type

        # 快速校验表可读（不在此执行完整导入）
        df = read_table(file_bytes, filename)
        if df.empty:
            raise HTTPException(400, "表为空")

        batch_id = f"import-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
        sk = source_key or f"{data_type}_{batch_id}"
        name = source_name or filename

    # 后台异步任务（阶段进度 + 真实导入）
    from app.api.routers.import_stream import start_import_task
    await start_import_task(
        task_id=batch_id,
        data_type=data_type,
        template_key=template_key,
        file_bytes=file_bytes,
        filename=filename,
        source_key=sk,
        source_name=name,
        column_map=column_map,
        channel_default=channel_default,
        voice_type_default=voice_type_default,
    )

    return {
        "task_id": batch_id,
        "data_type": data_type,
        "template_key": template_key,
        "source_key": sk,
        "status": "running",
        "message": "导入任务已启动，通过 /api/imports/{task_id}/stream 订阅进度",
    }


# ---------- 批次 ----------

@router.get("/imports/batches")
async def list_batches(limit: int = 30):
    async with eshop_pg_client_manager.session_factory() as session:
        rows = (await session.execute(
            select(SourceORM).order_by(SourceORM.created_at.desc()).limit(limit)
        )).scalars().all()
    return [
        {
            "id": r.id,
            "source_key": r.source_key,
            "source_type": r.source_type,
            "display_name": r.display_name,
            "batch_id": r.batch_id,
            "file_name": r.file_name,
            "row_count": r.row_count,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


# ---------- 连接器（仅配置） ----------

@router.get("/imports/connectors")
async def list_connectors():
    return list(_CONNECTORS.values())


@router.post("/imports/connectors")
async def upsert_connector(body: ConnectorIn):
    cur = _CONNECTORS.get(body.id, {"id": body.id})
    for k, v in body.model_dump().items():
        if v is not None:
            cur[k] = v
    _CONNECTORS[body.id] = cur
    return cur


@router.get("/imports/connectors/{cid}")
async def get_connector(cid: str):
    c = _CONNECTORS.get(cid)
    if not c:
        raise HTTPException(404, "connector not found")
    return {
        **c,
        "docs": (
            f"{c.get('name')}（{c.get('platform')}）接入说明：\n"
            f"1. 授权方式：{c.get('auth_type')}，授权端点 {c.get('auth_endpoint')}\n"
            "2. 本版本仅登记连接器配置，不发起真实调用\n"
            "3. 后续扩展真实实现时，将自动写入 /api/docs 技术文档"
        ),
    }
