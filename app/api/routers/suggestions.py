"""suggestions 路由：建议列表 / 编辑 / 确认 / 状态流转

V2-M3 F8：
- GET /api/suggestions 扩展 分页(page/page_size)+搜索(q)+筛选(store_id/product_id/status/priority)
  - 传入 page 时返回 {total, page, page_size, items}；不传 page 保持旧数组形态（向后兼容）
- PUT /api/suggestions/{sid} 支持 status 流转并同步闭环任务状态
- POST /api/suggestions/{sid}/confirm 状态流转 + 同步闭环任务
"""

from typing import Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import func, or_, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import ClosedLoopTaskORM, SuggestionORM
from app.services.store_scope import store_product_ids, store_topic_ids

router = APIRouter(prefix="/api", tags=["suggestions"])

# 状态流转与闭环任务状态映射（建议状态 → 任务状态）
SUG_STATUS_TASK = {
    "approved": "open",
    "implemented": "done",
    "closed": "verified",
}


def _to_dict(o):
    return {
        "id": o.id,
        "opportunity_id": o.opportunity_id,
        "topic_id": o.topic_id,
        "product_id": o.product_id,
        "title": o.title,
        "problem_desc": o.problem_desc,
        "root_cause_hypothesis": o.root_cause_hypothesis,
        "measures": o.measures or [],
        "expected_benefit": o.expected_benefit,
        "evidence_voice_ids": o.evidence_voice_ids or [],
        "evidence_texts": o.evidence_texts or [],
        "quantified_target": o.quantified_target or {},
        "involved_departments": o.involved_departments or [],
        "priority": o.priority,
        "priority_score": float(o.priority_score) if o.priority_score is not None else None,
        "priority_basis": o.priority_basis or {},
        "oa_ticket_no": o.oa_ticket_no,
        "pushed_at": o.pushed_at.isoformat() if o.pushed_at else None,
        "status": o.status,
        "source": o.source,
        "is_human_edited": o.is_human_edited,
        "edited_at": o.edited_at.isoformat() if o.edited_at else None,
        "created_at": o.created_at.isoformat() if o.created_at else None,
    }


async def _sync_tasks_on_suggestion_status(session, sid: int, status: str):
    """建议状态流转时同步闭环任务：approved→open / implemented→done / closed→verified"""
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


class SuggestionEditIn(BaseModel):
    title: str | None = None
    problem_desc: str | None = None
    root_cause_hypothesis: str | None = None
    measures: list[str] | None = None
    expected_benefit: str | None = None
    evidence_voice_ids: list | None = None
    evidence_texts: list | None = None
    quantified_target: dict | None = None
    involved_departments: list[str] | None = None
    priority: str | None = None
    status: str | None = None


@router.get("/suggestions")
async def list_suggestions(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    store_id: Optional[str] = None,
    product_id: Optional[str] = None,
    q: Optional[str] = None,
    page: Optional[int] = Query(None, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(SuggestionORM)

        if status:
            stmt = stmt.where(SuggestionORM.status == status)
        if priority:
            stmt = stmt.where(SuggestionORM.priority == priority)
        if product_id:
            stmt = stmt.where(SuggestionORM.product_id == product_id)
        if store_id:
            ids = await store_topic_ids(session, store_id)
            pids = await store_product_ids(session, store_id)
            if not ids and not pids:
                return [] if page is None else {"total": 0, "page": page, "page_size": page_size, "items": []}
            conds = []
            if ids:
                conds.append(SuggestionORM.topic_id.in_(ids))
            if pids:
                conds.append(SuggestionORM.product_id.in_(pids))
            stmt = stmt.where(or_(*conds))
        if q:
            like = f"%{q}%"
            stmt = stmt.where(or_(
                SuggestionORM.title.ilike(like),
                SuggestionORM.problem_desc.ilike(like),
            ))

        total = (await session.execute(select(func.count()).select_from(stmt.subquery()))).scalar() or 0

        stmt = stmt.order_by(SuggestionORM.id)
        if page is not None:
            stmt = stmt.offset((page - 1) * page_size).limit(page_size)
        rows = (await session.execute(stmt)).scalars().all()
        items = [_to_dict(o) for o in rows]

    if page is None:
        return items  # 向后兼容：不传 page 返回数组
    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.put("/suggestions/{sid}")
async def edit_suggestion(sid: int, body: SuggestionEditIn):
    async with eshop_pg_client_manager.session_factory() as session:
        o = (await session.execute(
            select(SuggestionORM).where(SuggestionORM.id == sid)
        )).scalar_one_or_none()
        if not o:
            return {"detail": "not found"}
        from datetime import datetime
        data = body.model_dump()
        new_status = data.pop("status", None)
        for k, v in data.items():
            if v is not None:
                setattr(o, k, v)
        if new_status is not None and new_status != o.status:
            o.status = new_status
            await _sync_tasks_on_suggestion_status(session, sid, new_status)
        o.is_human_edited = True
        o.source = "manual" if o.source != "ai" else "ai"
        o.edited_at = datetime.now()
        await session.commit()
    return _to_dict(o)


@router.post("/suggestions/{sid}/confirm")
async def confirm_suggestion(sid: int):
    """状态流转：draft→reviewed→approved→implemented→closed（同步闭环任务）"""
    FLOW = ["draft", "reviewed", "approved", "implemented", "closed"]
    async with eshop_pg_client_manager.session_factory() as session:
        o = (await session.execute(
            select(SuggestionORM).where(SuggestionORM.id == sid)
        )).scalar_one_or_none()
        if not o:
            return {"detail": "not found"}
        cur = o.status or "draft"
        idx = FLOW.index(cur) if cur in FLOW else 0
        if idx < len(FLOW) - 1:
            o.status = FLOW[idx + 1]
            await _sync_tasks_on_suggestion_status(session, sid, o.status)
            await session.commit()
    return _to_dict(o)
