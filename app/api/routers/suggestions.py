"""suggestions 路由：建议列表 / 编辑 / 确认 / 状态流转"""

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import SuggestionORM
from app.services.store_scope import store_topic_ids

router = APIRouter(prefix="/api", tags=["suggestions"])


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
        "status": o.status,
        "source": o.source,
        "is_human_edited": o.is_human_edited,
        "edited_at": o.edited_at.isoformat() if o.edited_at else None,
    }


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


@router.get("/suggestions")
async def list_suggestions(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    store_id: Optional[str] = None,
):
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(SuggestionORM).order_by(SuggestionORM.id)
        if status:
            stmt = stmt.where(SuggestionORM.status == status)
        if priority:
            stmt = stmt.where(SuggestionORM.priority == priority)
        if store_id:
            ids = await store_topic_ids(session, store_id)
            if not ids:
                return []
            stmt = stmt.where(SuggestionORM.topic_id.in_(ids))
        rows = (await session.execute(stmt)).scalars().all()
    return [_to_dict(o) for o in rows]


@router.put("/suggestions/{sid}")
async def edit_suggestion(sid: int, body: SuggestionEditIn):
    async with eshop_pg_client_manager.session_factory() as session:
        o = (await session.execute(
            select(SuggestionORM).where(SuggestionORM.id == sid)
        )).scalar_one_or_none()
        if not o:
            return {"detail": "not found"}
        from datetime import datetime
        for k, v in body.model_dump().items():
            if v is not None:
                setattr(o, k, v)
        o.is_human_edited = True
        o.source = "manual" if o.source != "ai" else "ai"
        o.edited_at = datetime.now()
        await session.commit()
    return _to_dict(o)


@router.post("/suggestions/{sid}/confirm")
async def confirm_suggestion(sid: int):
    """状态流转：draft→reviewed→approved→implemented→closed"""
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
            await session.commit()
    return _to_dict(o)
