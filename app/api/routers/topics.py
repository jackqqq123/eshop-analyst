"""topics 路由：主题列表 / 详情 / 编辑 / 确认（V2-M2 F7 扩展筛选）"""

from collections import Counter
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import TopicMembershipORM, TopicORM, VoiceORM
from app.services.store_scope import product_topic_ids, store_topic_ids
from app.services.window import data_reference_date, dt_end, dt_start, resolve_window

router = APIRouter(prefix="/api", tags=["topics"])


def _to_dict(t, override: dict | None = None):
    d = {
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
    if override:
        d.update(override)
    return d


class TopicEditIn(BaseModel):
    name: str | None = None
    description: str | None = None
    category: str | None = None


async def _topic_window_stats(session, store_id, product_id, start, end, topic_ids):
    """按 店铺×产品×时间窗 重算主题声量/占比/情感/趋势/商品分布（V2-M2 F7）"""
    stmt = select(
        TopicMembershipORM.topic_id,
        VoiceORM.voice_date,
        VoiceORM.emotion_final,
        VoiceORM.product_id,
    ).join(VoiceORM, VoiceORM.id == TopicMembershipORM.voice_id)
    conds = []
    if store_id:
        conds.append(VoiceORM.store_id == store_id)
    if product_id:
        conds.append(VoiceORM.product_id == product_id)
    if start:
        conds.append(VoiceORM.voice_date >= dt_start(start))
    if end:
        conds.append(VoiceORM.voice_date <= dt_end(end))
    if topic_ids is not None:
        conds.append(TopicMembershipORM.topic_id.in_(topic_ids))
    if conds:
        stmt = stmt.where(*conds)
    rows = (await session.execute(stmt)).all()

    cnt: Counter = Counter()
    daily: dict[int, Counter] = {}
    sentiment: dict[int, Counter] = {}
    prod: dict[int, Counter] = {}
    for tid, vdate, emotion, pid in rows:
        cnt[tid] += 1
        day = vdate.date().isoformat() if vdate else "unknown"
        daily.setdefault(tid, Counter())[day] += 1
        sentiment.setdefault(tid, Counter())[emotion or "neutral"] += 1
        if pid:
            prod.setdefault(tid, Counter())[pid] += 1

    total = sum(cnt.values())
    stats = {}
    for tid, c in cnt.items():
        stats[tid] = {
            "voice_count": c,
            "share_pct": round(c / total * 100, 2) if total else 0,
            "daily_trend": dict(sorted(daily.get(tid, {}).items())),
            "sentiment_dist": dict(sentiment.get(tid, {})),
            "product_dist": dict(prod.get(tid, {})),
        }
    return stats


@router.get("/topics")
async def list_topics(
    store_id: Optional[str] = None,
    product_id: Optional[str] = None,
    window: Optional[str] = Query(None, pattern="^(1m|7d|custom)$"),
    start: Optional[str] = None,
    end: Optional[str] = None,
):
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(TopicORM)
        topic_ids: set[int] | None = None
        if store_id:
            ids = await store_topic_ids(session, store_id)
            if not ids:
                return []
            topic_ids = set(ids)
        if product_id:
            ids = await product_topic_ids(session, product_id)
            if not ids:
                return []
            topic_ids = set(ids) if topic_ids is None else (topic_ids & set(ids))
            if not topic_ids:
                return []

        w = resolve_window(window, start, end, await data_reference_date(session))
        windowed = False
        override_by_id = {}
        if w:
            windowed = True
            override_by_id = await _topic_window_stats(
                session, store_id, product_id, w[0], w[1], topic_ids
            )
            if not override_by_id:
                return []
            topic_ids = set(override_by_id.keys())

        if topic_ids is not None:
            stmt = stmt.where(TopicORM.id.in_(topic_ids))
        rows = (await session.execute(
            stmt.order_by(TopicORM.voice_count.desc())
        )).scalars().all()

        if windowed:
            def sort_key(t):
                return override_by_id.get(t.id, {}).get("voice_count", 0)
            rows = sorted(rows, key=sort_key, reverse=True)
            return {
                "topics": [_to_dict(t, override_by_id.get(t.id)) for t in rows],
                "window": {
                    "key": window,
                    "start": w[0].isoformat() if w else None,
                    "end": w[1].isoformat() if w else None,
                },
            }
    # 未指定时间窗：保持原数组形态（向后兼容）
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
