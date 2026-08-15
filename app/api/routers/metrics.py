"""metrics 路由：体验度量（V2-M2 F6）

- GET /api/metrics/overview：好评率/中评率/差评率/退货率/投诉率，按 店铺×产品×时间窗 聚合
  - 好评率：评价类原声（voices.star_rating 1-5），4-5 星=好评 / 3=中评 / 1-2=差评
  - 无评分数据时返回 source=na + 空率（前端显示「暂无评价数据」，不编造）
  - 退货率：orders refunded/total（含退款中口径）
  - 时间窗 window=1m|7d|custom（custom 需 start/end，参考点为库内最新原声日期）
"""

from typing import Optional

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import OrderORM, VoiceORM
from app.services.window import data_reference_date, dt_end, dt_start, resolve_window

router = APIRouter(prefix="/api", tags=["metrics"])


@router.get("/metrics/overview")
async def metrics_overview(
    store_id: Optional[str] = None,
    product_id: Optional[str] = None,
    window: Optional[str] = Query(None, pattern="^(1m|7d|custom)$"),
    start: Optional[str] = None,
    end: Optional[str] = None,
):
    async with eshop_pg_client_manager.session_factory() as session:
        ref = await data_reference_date(session)
        w = resolve_window(window, start, end, ref)

        vwhere = []
        if store_id:
            vwhere.append(VoiceORM.store_id == store_id)
        if product_id:
            vwhere.append(VoiceORM.product_id == product_id)
        if w:
            vwhere.append(VoiceORM.voice_date >= dt_start(w[0]))
            vwhere.append(VoiceORM.voice_date <= dt_end(w[1]))

        async def vcount(*extra):
            return (await session.execute(
                select(func.count()).select_from(VoiceORM).where(*vwhere, *extra)
            )).scalar() or 0

        voice_total = await vcount()
        complaint = await vcount(VoiceORM.is_complaint.is_(True))
        rated = await vcount(VoiceORM.star_rating.isnot(None))
        good = await vcount(VoiceORM.star_rating >= 4)
        mid = await vcount(VoiceORM.star_rating == 3)
        bad = await vcount(VoiceORM.star_rating <= 2)

        owhere = []
        if store_id:
            owhere.append(OrderORM.store_id == store_id)
        if product_id:
            owhere.append(OrderORM.product_id == product_id)
        if w:
            owhere.append(OrderORM.order_date >= w[0])
            owhere.append(OrderORM.order_date <= w[1])

        async def ocount(*extra):
            return (await session.execute(
                select(func.count()).select_from(OrderORM).where(*owhere, *extra)
            )).scalar() or 0

        order_total = await ocount()
        refunded = await ocount(OrderORM.refund_status == "refunded")
        pending = await ocount(OrderORM.refund_status == "pending")

        has_review = rated > 0
        review = {
            "rated_count": rated,
            "good_count": good,
            "mid_count": mid,
            "bad_count": bad,
            "good_rate": round(good / rated * 100, 2) if rated else None,
            "mid_rate": round(mid / rated * 100, 2) if rated else None,
            "bad_rate": round(bad / rated * 100, 2) if rated else None,
        }

        return {
            "source": "real" if has_review else "na",
            "window": {
                "key": window or "all",
                "start": (w[0].isoformat() if w else None),
                "end": (w[1].isoformat() if w else None),
            },
            "review": review,
            "voice_total": voice_total,
            "complaint_count": complaint,
            "complaint_rate": round(complaint / voice_total * 100, 2) if voice_total else None,
            "order_total": order_total,
            "refunded_count": refunded,
            "pending_refund_count": pending,
            "return_rate": round(refunded / order_total * 100, 2) if order_total else None,
            "return_rate_with_pending": round((refunded + pending) / order_total * 100, 2) if order_total else None,
        }
