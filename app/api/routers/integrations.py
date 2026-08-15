"""integrations 路由：OA 对接 + 对外 webhook（V2-M4 F12）

- GET/PUT /api/integrations/oa：OA 配置读写（webhook_url/token/push_template，token 打码不落明文）
- POST /api/integrations/oa/push：推送建议/任务 → OA 工单（未配置 OA 返回 mock 回执，演示不阻断）
- POST /api/integrations/webhook：对外回调（token 鉴权 + 幂等 + payload 校验，更新建议/任务状态）
- GET /api/integrations/push-logs：推送/回调审计列表
"""

import time
from datetime import datetime

import httpx
from fastapi import APIRouter, Header, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import ClosedLoopTaskORM, IntegrationLogORM, SuggestionORM
from app.services.oa_config import load_oa_config, mask_token, save_oa_config

router = APIRouter(prefix="/api/integrations", tags=["integrations"])

# 建议状态流转 → 闭环任务状态（与 suggestions 路由一致）
SUG_STATUS_TASK = {
    "approved": "open",
    "implemented": "done",
    "closed": "verified",
}

SUGGESTION_STATUS_FLOW = ["draft", "reviewed", "approved", "implemented", "closed"]
TASK_STATUS_FLOW = ["open", "in_progress", "done", "verified", "cancelled"]
# OA 工单状态 → 建议/任务状态（默认映射，webhook 可带 action 精确指定）
OA_TICKET_TO_SUG = {
    "created": "reviewed",
    "reviewed": "reviewed",
    "approved": "approved",
    "implemented": "implemented",
    "closed": "closed",
    "resolved": "closed",
}
OA_TICKET_TO_TASK = {
    "open": "open",
    "in_progress": "in_progress",
    "implemented": "done",
    "done": "done",
    "verified": "verified",
    "closed": "verified",
    "cancelled": "cancelled",
}


class OaConfigIn(BaseModel):
    webhook_url: str | None = None
    token: str | None = None
    push_template: str | None = None


class OaConfigOut(BaseModel):
    webhook_url: str
    token_masked: str
    has_token: bool
    push_template: str


class OaPushIn(BaseModel):
    suggestion_id: int | None = None
    task_id: int | None = None
    comment: str | None = None


class WebhookIn(BaseModel):
    oa_ticket_no: str
    suggestion_id: int | None = None
    task_id: int | None = None
    ticket_status: str | None = None
    action: str | None = None
    comment: str | None = None


class WebhookTestIn(BaseModel):
    oa_ticket_no: str = "MOCK-TEST-1"
    suggestion_id: int | None = None
    task_id: int | None = None
    ticket_status: str | None = None
    action: str | None = None


# ---------- OA 配置 ----------

@router.get("/oa", response_model=OaConfigOut)
async def get_oa_config():
    cfg = load_oa_config()
    return OaConfigOut(
        webhook_url=cfg["webhook_url"],
        token_masked=mask_token(cfg["token"]),
        has_token=bool(cfg["token"]),
        push_template=cfg["push_template"],
    )


@router.put("/oa", response_model=OaConfigOut)
async def put_oa_config(body: OaConfigIn):
    cfg = load_oa_config()
    if body.webhook_url is not None:
        cfg["webhook_url"] = body.webhook_url.strip()
    if body.token is not None and body.token.strip():
        cfg["token"] = body.token.strip()  # 敏感 token 存库文件，不回显明文
    if body.push_template is not None:
        cfg["push_template"] = body.push_template.strip() or "default"
    save_oa_config(cfg)
    return OaConfigOut(
        webhook_url=cfg["webhook_url"],
        token_masked=mask_token(cfg["token"]),
        has_token=bool(cfg["token"]),
        push_template=cfg["push_template"],
    )


# ---------- OA 推送 ----------

def _build_push_payload(sug: SuggestionORM | None, task: ClosedLoopTaskORM | None, comment: str | None) -> dict:
    if sug:
        return {
            "suggestion_id": sug.id,
            "title": sug.title,
            "product_id": sug.product_id,
            "problem_desc": sug.problem_desc,
            "measures": sug.measures or [],
            "quantified_target": sug.quantified_target or {},
            "evidence_texts": (sug.evidence_texts or [])[:5],
            "involved_departments": sug.involved_departments or [],
            "priority": sug.priority,
            "priority_score": float(sug.priority_score) if sug.priority_score is not None else None,
            "status": sug.status,
            "comment": comment,
        }
    return {
        "task_id": task.id,
        "task_title": task.task_title,
        "task_desc": task.task_desc,
        "owner": task.owner,
        "department": task.department,
        "due_date": task.due_date.isoformat() if task.due_date else None,
        "status": task.status,
        "baseline_metric": task.baseline_metric or {},
        "comment": comment,
    }


async def _log(session, direction, target, suggestion_id, task_id, oa_ticket_no, payload, status):
    session.add(IntegrationLogORM(
        direction=direction,
        target=target,
        suggestion_id=suggestion_id,
        task_id=task_id,
        oa_ticket_no=oa_ticket_no,
        payload=payload,
        status=status,
    ))


@router.post("/oa/push")
async def oa_push(body: OaPushIn):
    """推送建议/任务 → OA 工单；未配置 OA 返回 mock 回执（演示不阻断）"""
    if not body.suggestion_id and not body.task_id:
        raise HTTPException(400, "suggestion_id 与 task_id 至少提供一个")
    async with eshop_pg_client_manager.session_factory() as session:
        sug = task = None
        if body.suggestion_id:
            sug = (await session.execute(select(SuggestionORM).where(SuggestionORM.id == body.suggestion_id))).scalar_one_or_none()
            if not sug:
                raise HTTPException(404, f"suggestion {body.suggestion_id} 不存在")
        if body.task_id:
            task = (await session.execute(select(ClosedLoopTaskORM).where(ClosedLoopTaskORM.id == body.task_id))).scalar_one_or_none()
            if not task:
                raise HTTPException(404, f"task {body.task_id} 不存在")

        payload = _build_push_payload(sug, task, body.comment)
        ref = f"s{body.suggestion_id}" if body.suggestion_id else f"t{body.task_id}"
        cfg = load_oa_config()
        oa_ticket_no = f"OA-{int(time.time() * 1000)}-{ref}"
        pushed = False
        note = None
        log_status = "mock"

        if cfg["webhook_url"]:
            try:
                async with httpx.AsyncClient(timeout=8) as client:
                    resp = await client.post(
                        cfg["webhook_url"],
                        headers={"Content-Type": "application/json", "X-OA-Token": cfg["token"]},
                        json={"oa_ticket_no": oa_ticket_no, **payload},
                    )
                    resp.raise_for_status()
                pushed = True
                log_status = "ok"
            except Exception as e:
                log_status = "error"
                note = f"OA webhook 调用失败：{e}"
        else:
            oa_ticket_no = f"MOCK-{int(time.time() * 1000)}-{ref}"
            note = "未配置 OA webhook_url，返回 mock 回执（演示不阻断）"

        now = datetime.now()
        if sug and pushed:
            sug.oa_ticket_no = oa_ticket_no
            sug.pushed_at = now
        await _log(session, "push", "oa", body.suggestion_id, body.task_id, oa_ticket_no, payload, log_status)
        await session.commit()

    return {
        "oa_ticket_no": oa_ticket_no,
        "pushed": pushed,
        "note": note,
        "suggestion_id": body.suggestion_id,
        "task_id": body.task_id,
        "status": log_status,
    }


# ---------- 对外 webhook（token 鉴权 + 幂等） ----------

@router.post("/webhook")
async def webhook_callback(
    body: WebhookIn,
    x_webhook_token: str | None = Header(None, alias="X-Webhook-Token"),
    x_oa_token: str | None = Header(None, alias="X-OA-Token"),
    token: str | None = Query(None),
):
    """OA 回调：token 鉴权 + 幂等（同 ticket_no 不重复处理）+ 更新建议/任务状态

    token 来源（任一）：query ?token= / header X-Webhook-Token / header X-OA-Token。
    """
    cfg = load_oa_config()
    if not cfg["token"]:
        raise HTTPException(403, "服务端未配置 OA token，无法校验回调；请先在 OA 配置中设置 token")
    provided = token or x_webhook_token or x_oa_token or ""
    if provided != cfg["token"]:
        raise HTTPException(401, "token 校验失败")

    if not body.oa_ticket_no:
        raise HTTPException(400, "payload 缺少 oa_ticket_no")

    async with eshop_pg_client_manager.session_factory() as session:
        # 幂等：同 ticket_no 已处理过则直接返回，不重复处理
        dup = (await session.execute(
            select(IntegrationLogORM).where(
                IntegrationLogORM.direction == "callback",
                IntegrationLogORM.oa_ticket_no == body.oa_ticket_no,
                IntegrationLogORM.status == "processed",
            )
        )).scalar_one_or_none()
        if dup:
            return {"received": True, "duplicate": True, "oa_ticket_no": body.oa_ticket_no}

        updated: dict = {}
        suggestion_id = body.suggestion_id
        task_id = body.task_id
        new_status = body.action

        if suggestion_id:
            sug = (await session.execute(select(SuggestionORM).where(SuggestionORM.id == suggestion_id))).scalar_one_or_none()
            if sug:
                status_target = new_status or OA_TICKET_TO_SUG.get(body.ticket_status or "")
                if status_target and status_target in SUGGESTION_STATUS_FLOW:
                    sug.status = status_target
                    await _sync_tasks(session, sug.id, status_target)
                    updated["suggestion_id"] = suggestion_id
                    updated["status"] = status_target
        elif task_id:
            task = (await session.execute(select(ClosedLoopTaskORM).where(ClosedLoopTaskORM.id == task_id))).scalar_one_or_none()
            if task:
                status_target = new_status or OA_TICKET_TO_TASK.get(body.ticket_status or "")
                if status_target and status_target in TASK_STATUS_FLOW:
                    task.status = status_target
                    updated["task_id"] = task_id
                    updated["status"] = status_target
        else:
            # 按 oa_ticket_no 反查建议（push 时写回 suggestions.oa_ticket_no）
            sug = (await session.execute(
                select(SuggestionORM).where(SuggestionORM.oa_ticket_no == body.oa_ticket_no)
            )).scalar_one_or_none()
            if sug:
                suggestion_id = sug.id
                status_target = new_status or OA_TICKET_TO_SUG.get(body.ticket_status or "")
                if status_target and status_target in SUGGESTION_STATUS_FLOW:
                    sug.status = status_target
                    await _sync_tasks(session, sug.id, status_target)
                    updated["suggestion_id"] = suggestion_id
                    updated["status"] = status_target

        await _log(
            session, "callback", "webhook",
            suggestion_id, task_id, body.oa_ticket_no,
            body.model_dump(), "processed",
        )
        await session.commit()
    return {"received": True, "duplicate": False, "oa_ticket_no": body.oa_ticket_no, "updated": updated}


async def _sync_tasks(session, sid: int, status: str):
    """建议状态流转同步闭环任务（approved→open / implemented→done / closed→verified）"""
    target = SUG_STATUS_TASK.get(status)
    if not target:
        return
    tasks = (await session.execute(
        select(ClosedLoopTaskORM).where(ClosedLoopTaskORM.suggestion_id == sid)
    )).scalars().all()
    for t in tasks:
        if target == "open" and t.status in ("done", "verified", "cancelled"):
            continue
        t.status = target


# ---------- 服务端 webhook 自测（demo：不暴露 token 到前端） ----------

@router.post("/test")
async def webhook_test(body: WebhookTestIn, request: Request):
    """用服务端已配置 token 调用本服务 webhook，验证鉴权/幂等/状态更新（前端测试按钮用）"""
    cfg = load_oa_config()
    if not cfg["token"]:
        raise HTTPException(400, "未配置 OA token，无法测试回调；请先保存 OA 配置")
    base = str(request.base_url).rstrip("/")
    payload = body.model_dump()
    try:
        async with httpx.AsyncClient(timeout=8) as client:
            resp = await client.post(
                f"{base}/api/integrations/webhook?token={cfg['token']}",
                json=payload,
            )
    except Exception as e:
        return {"received": False, "note": f"调用 webhook 失败：{e}"}
    try:
        data = resp.json()
    except Exception:
        data = {"body": resp.text}
    return {"received": resp.status_code == 200, "http": resp.status_code, **data}


# ---------- 推送/回调审计 ----------

@router.get("/push-logs")
async def push_logs(limit: int = Query(50, ge=1, le=200)):
    async with eshop_pg_client_manager.session_factory() as session:
        rows = (await session.execute(
            select(IntegrationLogORM).order_by(IntegrationLogORM.id.desc()).limit(limit)
        )).scalars().all()
    return [
        {
            "id": r.id,
            "direction": r.direction,
            "target": r.target,
            "suggestion_id": r.suggestion_id,
            "task_id": r.task_id,
            "oa_ticket_no": r.oa_ticket_no,
            "status": r.status,
            "payload": r.payload or {},
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]
