"""metrics 路由：体验度量（V2-M2 F6 / V2-M3 F9）

- GET /api/metrics/overview：好评率/中评率/差评率/退货率/投诉率，按 店铺×产品×时间窗 聚合
  - 好评率：评价类原声（voices.star_rating 1-5），4-5 星=好评 / 3=中评 / 1-2=差评
  - 无评分数据时返回 source=na + 空率（前端显示「暂无评价数据」，不编造）
  - 退货率：orders refunded/total（含退款中口径）
  - 时间窗 window=1m|7d|custom（custom 需 start/end，参考点为库内最新原声日期）
- GET /api/metrics/trend：产品指标日时序 + 措施落地时间线（闭环任务竖线） + 观察窗判定
"""

from typing import Optional
from datetime import date, timedelta

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import ClosedLoopTaskORM, OrderORM, ProductORM, SuggestionORM, VoiceORM
from app.services.effect import data_reference_for, metric_daily_series, task_topic_id
from app.services.product_settings import resolve_product_window
from app.services.window import data_reference_date, dt_end, dt_start, resolve_window

router = APIRouter(prefix="/api", tags=["metrics"])

TREND_METRICS = ["good_review_rate", "mid_review_rate", "bad_review_rate", "return_rate", "complaint_rate", "topic_share"]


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
        custom_window = False
        # V2-M4 F2：未显式传 window 且该产品配置 use_custom_window 时，按 产品统计跨度 计算窗口
        if not w and product_id:
            pw = await resolve_product_window(session, product_id)
            if pw:
                w = pw
                custom_window = True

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
                "key": "custom" if custom_window else (window or "all"),
                "start": (w[0].isoformat() if w else None),
                "end": (w[1].isoformat() if w else None),
                "custom_window": custom_window,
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


@router.get("/metrics/trend")
async def metrics_trend(
    product_id: Optional[str] = None,
    window: Optional[str] = Query(None, pattern="^(1m|7d|custom)$"),
    start: Optional[str] = None,
    end: Optional[str] = None,
    metric_type: Optional[str] = Query("complaint_rate", pattern="^(good_review_rate|mid_review_rate|bad_review_rate|return_rate|complaint_rate|topic_share)$"),
    topic_id: Optional[int] = None,
):
    """产品指标日时序曲线（F9 效果曲线）

    - 时序：按天聚合指标值（好评率/中评率/差评率/退货率/投诉占比/主题占比）
    - 落地线 landmarks：该产品有 measure_landed_date 的闭环任务（落地日竖线 + 观察窗/判定）
    - 无产品时不计算指标（需产品维度）
    """
    async with eshop_pg_client_manager.session_factory() as session:
        if not product_id:
            return {"product_id": None, "metric": metric_type, "points": [], "landmarks": []}

        ref = await data_reference_for(session, metric_type)
        if window == "custom" and start and end:
            try:
                s = date.fromisoformat(start)
                e = date.fromisoformat(end)
            except ValueError:
                return {"detail": "start/end 需为 YYYY-MM-DD"}
            if e < s:
                s, e = e, s
        elif window == "7d":
            s, e = ref - timedelta(days=7), ref
        elif window == "1m":
            s, e = ref - timedelta(days=30), ref
        else:
            s, e = None, ref

        points = await metric_daily_series(session, product_id, metric_type, topic_id, start=s, end=e)
        # V2-M4 M5 演示数据标注：auto=真实数据自动计算；na=窗口内无数据
        data_source = "auto" if any(p.get("value") is not None for p in points) else "na"

        # 落地线 landmarks：该产品有落地日配置的闭环任务
        sug_rows = (await session.execute(
            select(SuggestionORM).where(SuggestionORM.product_id == product_id)
        )).scalars().all()
        sug_ids = [r.id for r in sug_rows]
        landmarks = []
        if sug_ids:
            tasks = (await session.execute(
                select(ClosedLoopTaskORM).where(
                    ClosedLoopTaskORM.suggestion_id.in_(sug_ids),
                    ClosedLoopTaskORM.measure_landed_date.isnot(None),
                )
            )).scalars().all()
            for t in tasks:
                landmarks.append({
                    "task_id": t.id,
                    "task_title": t.task_title,
                    "date": t.measure_landed_date.isoformat(),
                    "effect_metric": t.effect_metric,
                    "effect_window_days": t.effect_window_days,
                    "effect_verdict": t.effect_verdict,
                    "baseline": (t.baseline_metric or {}).get("baseline"),
                })

        return {
            "product_id": product_id,
            "metric": metric_type,
            "window": {"key": window or "all", "start": s.isoformat() if s else None, "end": e.isoformat() if e else None},
            "data_source": data_source,
            "points": points,
            "landmarks": landmarks,
        }
