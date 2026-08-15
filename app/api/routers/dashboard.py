"""dashboard 路由：概览 KPI / Top10 反馈类型（M1 聚类后填充主题）"""

from typing import Optional

from fastapi import APIRouter
from sqlalchemy import func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import TopicORM, VoiceORM
from app.services.store_scope import store_topic_ids

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/overview")
async def overview(store_id: Optional[str] = None):
    async with eshop_pg_client_manager.session_factory() as session:
        vstmt = select(VoiceORM)
        if store_id:
            vstmt = vstmt.where(VoiceORM.store_id == store_id)
        total = (await session.execute(select(func.count()).select_from(vstmt.subquery()))).scalar() or 0
        complaint = (await session.execute(
            select(func.count()).select_from(VoiceORM).where(
                VoiceORM.is_complaint.is_(True),
                *([VoiceORM.store_id == store_id] if store_id else []),
            )
        )).scalar() or 0
        # 品类声量
        prod_stmt = select(VoiceORM.product_id, VoiceORM.product_title, func.count())
        if store_id:
            prod_stmt = prod_stmt.where(VoiceORM.store_id == store_id)
        prod_rows = (await session.execute(
            prod_stmt.group_by(VoiceORM.product_id, VoiceORM.product_title)
            .order_by(func.count().desc())
        )).all()
        per_product = [
            {
                "product_id": r[0],
                "product_title": (r[1] or "")[:80],
                "count": r[2],
                "share": round(r[2] / total * 100, 2) if total else 0,
            }
            for r in prod_rows
        ]
        # 情感分布
        sent_stmt = select(VoiceORM.emotion_final, func.count())
        if store_id:
            sent_stmt = sent_stmt.where(VoiceORM.store_id == store_id)
        sent_rows = (await session.execute(
            sent_stmt.group_by(VoiceORM.emotion_final)
        )).all()
        sentiment_dist = {r[0]: r[1] for r in sent_rows}
        # 按天
        day_stmt = select(func.date(VoiceORM.voice_date), func.count())
        if store_id:
            day_stmt = day_stmt.where(VoiceORM.store_id == store_id)
        day_rows = (await session.execute(
            day_stmt.group_by(func.date(VoiceORM.voice_date)).order_by(func.date(VoiceORM.voice_date))
        )).all()
        daily_trend = {str(r[0]): r[1] for r in day_rows}
        # 主题/建议/闭环计数
        from app.models import SuggestionORM, ClosedLoopTaskORM
        tstmt = select(TopicORM)
        sstmt = select(SuggestionORM)
        cstmt = select(ClosedLoopTaskORM)
        if store_id:
            ids = await store_topic_ids(session, store_id)
            if not ids:
                topics_count = suggestions_count = closed_total = closed_done = 0
            else:
                tstmt = tstmt.where(TopicORM.id.in_(ids))
                sstmt = sstmt.where(SuggestionORM.topic_id.in_(ids))
                sug_ids = (await session.execute(select(SuggestionORM.id).where(SuggestionORM.topic_id.in_(ids)))).scalars().all()
                if sug_ids:
                    cstmt = cstmt.where(ClosedLoopTaskORM.suggestion_id.in_(sug_ids))
                else:
                    cstmt = cstmt.where(False)
                topics_count = (await session.execute(select(func.count()).select_from(tstmt.subquery()))).scalar() or 0
                suggestions_count = (await session.execute(select(func.count()).select_from(sstmt.subquery()))).scalar() or 0
                closed_total = (await session.execute(select(func.count()).select_from(cstmt.subquery()))).scalar() or 0
                closed_done = (await session.execute(
                    select(func.count()).select_from(
                        cstmt.where(ClosedLoopTaskORM.status.in_(["done", "verified"])).subquery()
                    )
                )).scalar() or 0
        else:
            topics_count = (await session.execute(select(func.count()).select_from(TopicORM))).scalar() or 0
            suggestions_count = (await session.execute(select(func.count()).select_from(SuggestionORM))).scalar() or 0
            closed_total = (await session.execute(select(func.count()).select_from(ClosedLoopTaskORM))).scalar() or 0
            closed_done = (await session.execute(
                select(func.count()).select_from(ClosedLoopTaskORM).where(
                    ClosedLoopTaskORM.status.in_(["done", "verified"])
                )
            )).scalar() or 0

    return {
        "total": total,
        "complaint_count": complaint,
        "complaint_share": round(complaint / total * 100, 2) if total else 0,
        "per_product": per_product,
        "sentiment_dist": sentiment_dist,
        "daily_trend": daily_trend,
        "topics_count": topics_count,
        "suggestions_count": suggestions_count,
        "closed_loop_done": closed_done,
        "closed_loop_total": closed_total,
    }


@router.get("/top10")
async def top10(store_id: Optional[str] = None):
    """最低成果 A：Top10 反馈类型及占比（真实聚类主题）"""
    async with eshop_pg_client_manager.session_factory() as session:
        tstmt = select(TopicORM)
        vstmt = select(VoiceORM)
        if store_id:
            ids = await store_topic_ids(session, store_id)
            if not ids:
                return {"total": 0, "top": []}
            tstmt = tstmt.where(TopicORM.id.in_(ids))
            vstmt = vstmt.where(VoiceORM.store_id == store_id)
        topics = (await session.execute(
            tstmt.order_by(TopicORM.voice_count.desc()).limit(10)
        )).scalars().all()
        total = (await session.execute(
            select(func.count()).select_from(vstmt.subquery())
        )).scalar() or 0
    return {
        "total": total,
        "top": [
            {
                "id": t.id,
                "name": t.name,
                "category": t.taxonomy_category,
                "count": t.voice_count,
                "share": float(t.share_pct or 0),
            }
            for t in topics
        ],
    }
