"""opportunities 路由：改进机会列表 / 详情（5 因子分项）"""

from typing import Optional

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import OpportunityORM, TopicORM
from app.services.store_scope import store_topic_ids

router = APIRouter(prefix="/api", tags=["opportunities"])


def _to_dict(o, topic_name=None):
    return {
        "id": o.id,
        "topic_id": o.topic_id,
        "product_id": o.product_id,
        "product_name": o.product_name,
        "topic_name": topic_name or "",
        "voice_count": o.voice_count,
        "share_pct": float(o.share_pct or 0),
        "frequency_score": float(o.frequency_score or 0),
        "impact_score": float(o.impact_score or 0),
        "severity_score": float(o.severity_score or 0),
        "trend_score": float(o.trend_score or 0),
        "solvability_score": float(o.solvability_score or 0),
        "opportunity_score": float(o.opportunity_score or 0),
        "rank": o.rank,
        "status": o.status,
    }


@router.get("/opportunities")
async def list_opportunities(
    product_id: Optional[str] = None,
    store_id: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
):
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(OpportunityORM).order_by(OpportunityORM.opportunity_score.desc()).limit(limit)
        if product_id:
            stmt = stmt.where(OpportunityORM.product_id == product_id)
        if store_id:
            ids = await store_topic_ids(session, store_id)
            if not ids:
                return []
            stmt = stmt.where(OpportunityORM.topic_id.in_(ids))
        rows = (await session.execute(stmt)).scalars().all()
        topic_ids = {o.topic_id for o in rows if o.topic_id}
        topics = {t.id: t for t in (await session.execute(
            select(TopicORM).where(TopicORM.id.in_(topic_ids)) if topic_ids else select(TopicORM).where(False)
        )).scalars().all()} if topic_ids else {}
    return [_to_dict(o, topics.get(o.topic_id).name if o.topic_id in topics else None) for o in rows]


@router.get("/opportunities/{oid}")
async def get_opportunity(oid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        o = (await session.execute(
            select(OpportunityORM).where(OpportunityORM.id == oid)
        )).scalar_one_or_none()
        if not o:
            return {"detail": "not found"}
        topic = None
        if o.topic_id:
            topic = (await session.execute(
                select(TopicORM).where(TopicORM.id == o.topic_id)
            )).scalar_one_or_none()
    d = _to_dict(o, topic.name if topic else None)
    if topic:
        d["topic"] = {
            "name": topic.name,
            "description": topic.description,
            "category": topic.taxonomy_category,
            "keywords": topic.keywords,
            "representative_text": topic.representative_text,
        }
    return d
