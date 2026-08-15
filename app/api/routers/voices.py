"""voices 路由：原声明细分页/筛选/统计"""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import VoiceORM

router = APIRouter(prefix="/api", tags=["voices"])


class VoiceItem(BaseModel):
    id: int
    external_id: str | None = None
    channel: str | None = None
    emotion_final: str | None = None
    is_complaint: bool = False
    voice_type: str | None = None
    voice_date: str | None = None
    content_clean: str | None = None
    content: str | None = None
    product_id: str | None = None
    product_title: str | None = None


class VoiceListOut(BaseModel):
    items: list[VoiceItem]
    total: int


def _to_item(v) -> VoiceItem:
    return VoiceItem(
        id=v.id,
        external_id=v.external_id,
        channel=v.channel,
        emotion_final=v.emotion_final,
        is_complaint=bool(v.is_complaint),
        voice_type=v.voice_type,
        voice_date=v.voice_date.isoformat() if v.voice_date else None,
        content_clean=v.content_clean,
        content=(v.content or "")[:200],
        product_id=v.product_id,
        product_title=v.product_title,
    )


@router.get("/voices", response_model=VoiceListOut)
async def list_voices(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    product_id: Optional[str] = None,
    emotion: Optional[str] = None,
    is_complaint: Optional[bool] = None,
    keyword: Optional[str] = None,
):
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(VoiceORM)
        if product_id:
            stmt = stmt.where(VoiceORM.product_id == product_id)
        if emotion:
            stmt = stmt.where(VoiceORM.emotion_final == emotion)
        if is_complaint is not None:
            stmt = stmt.where(VoiceORM.is_complaint.is_(is_complaint))
        if keyword:
            stmt = stmt.where(VoiceORM.content_clean.contains(keyword))
        total = (await session.execute(
            select(func.count()).select_from(stmt.subquery())
        )).scalar() or 0
        rows = (await session.execute(
            stmt.order_by(VoiceORM.voice_date.desc())
            .offset((page - 1) * page_size).limit(page_size)
        )).scalars().all()
    return VoiceListOut(items=[_to_item(r) for r in rows], total=total)


@router.get("/voices/stats")
async def voice_stats():
    async with eshop_pg_client_manager.session_factory() as session:
        # 情感分布
        sent_rows = (await session.execute(
            select(VoiceORM.emotion_final, func.count()).group_by(VoiceORM.emotion_final)
        )).all()
        sentiment_dist = {r[0]: r[1] for r in sent_rows}
        # 产品分布
        prod_rows = (await session.execute(
            select(VoiceORM.product_id, VoiceORM.product_title, func.count())
            .group_by(VoiceORM.product_id, VoiceORM.product_title)
            .order_by(func.count().desc())
        )).all()
        per_product = [
            {"product_id": r[0], "product_title": (r[1] or "")[:80], "count": r[2]}
            for r in prod_rows
        ]
        # 按天分布
        from sqlalchemy import cast, Date
        day_rows = (await session.execute(
            select(func.date(VoiceORM.voice_date), func.count())
            .group_by(func.date(VoiceORM.voice_date)).order_by(func.date(VoiceORM.voice_date))
        )).all()
        daily_trend = {str(r[0]): r[1] for r in day_rows}
        # 总量与投诉量
        total = sum(sentiment_dist.values())
        complaint = (await session.execute(
            select(func.count()).select_from(VoiceORM).where(VoiceORM.is_complaint.is_(True))
        )).scalar() or 0
    return {
        "total": total,
        "complaint_count": complaint,
        "sentiment_dist": sentiment_dist,
        "per_product": per_product,
        "daily_trend": daily_trend,
    }
