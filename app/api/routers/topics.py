"""topics 路由：主题列表 / 详情 / 编辑 / 确认"""

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import TopicMembershipORM, TopicORM, VoiceORM
from app.services.store_scope import store_topic_ids

router = APIRouter(prefix="/api", tags=["topics"])


def _to_dict(t):
    return {
        "id": t.id,
        "topic_no": t.topic_no,
        "name": t.name,
        "description": t.description,
        "category": t.taxonomy_category,
        "keywords": t.keywords or [],
        "representative_text": t.representative_text or [],
        "voice_count": t.voice_count,
        "share_pct": float(t.share_pct or 0),
        "sentiment_dist": t.sentiment_dist or {},
        "daily_trend": t.daily_trend or {},
        "product_dist": t.product_dist or {},
        "severity_llm": t.severity_llm,
        "solvability_llm": t.solvability_llm,
        "status": t.status,
        "batch_id": t.batch_id,
    }


class TopicEditIn(BaseModel):
    name: str | None = None
    description: str | None = None
    category: str | None = None


@router.get("/topics")
async def list_topics(store_id: Optional[str] = None):
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(TopicORM)
        if store_id:
            ids = await store_topic_ids(session, store_id)
            if not ids:
                return []
            stmt = stmt.where(TopicORM.id.in_(ids))
        rows = (await session.execute(
            stmt.order_by(TopicORM.voice_count.desc())
        )).scalars().all()
    return [_to_dict(t) for t in rows]


@router.get("/topics/{tid}")
async def get_topic(tid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        t = (await session.execute(select(TopicORM).where(TopicORM.id == tid))).scalar_one_or_none()
        if not t:
            return {"detail": "not found"}
    return _to_dict(t)


@router.get("/topics/{tid}/voices")
async def topic_voices(tid: int, limit: int = 50):
    async with eshop_pg_client_manager.session_factory() as session:
        members = (await session.execute(
            select(TopicMembershipORM).where(TopicMembershipORM.topic_id == tid).limit(limit)
        )).scalars().all()
        vids = [m.voice_id for m in members]
        if not vids:
            return []
        rows = (await session.execute(select(VoiceORM).where(VoiceORM.id.in_(vids)))).scalars().all()
        by_id = {v.id: v for v in rows}
    return [
        {
            "id": v.id,
            "content_clean": v.content_clean,
            "emotion_final": v.emotion_final,
            "product_title": v.product_title,
            "voice_date": v.voice_date.isoformat() if v.voice_date else None,
        }
        for v in (by_id.get(vid) for vid in vids) if v
    ]


@router.patch("/topics/{tid}")
async def edit_topic(tid: int, body: TopicEditIn):
    async with eshop_pg_client_manager.session_factory() as session:
        t = (await session.execute(select(TopicORM).where(TopicORM.id == tid))).scalar_one_or_none()
        if not t:
            return {"detail": "not found"}
        for k, v in body.model_dump().items():
            if v is not None:
                setattr(t, k, v)
        t.status = "confirmed" if t.status == "pending" else t.status
        await session.commit()
    return _to_dict(t)
