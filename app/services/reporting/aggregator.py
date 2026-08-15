"""报告聚合：从 DB 聚合周报/月报所需数据"""

from sqlalchemy import func, select

from app.models import (
    ClosedLoopTaskORM,
    OpportunityORM,
    OrderORM,
    SuggestionORM,
    TaskMetricORM,
    TopicORM,
    VoiceORM,
)


async def aggregate_report(session, period_start, period_end, product_id=None) -> dict:
    """聚合报告数据：品类声量 / Top10 主题 / 建议 / 闭环状态"""
    # 品类声量
    vstmt = select(
        VoiceORM.product_id, VoiceORM.product_title, func.count()
    ).where(VoiceORM.voice_date >= period_start, VoiceORM.voice_date <= period_end)
    if product_id:
        vstmt = vstmt.where(VoiceORM.product_id == product_id)
    vstmt = vstmt.group_by(VoiceORM.product_id, VoiceORM.product_title)
    per_product = [
        {"product_id": r[0], "product_title": (r[1] or "")[:80], "count": r[2]}
        for r in (await session.execute(vstmt)).all()
    ]
    total = sum(p["count"] for p in per_product)

    # Top 主题
    tstmt = select(TopicORM).order_by(TopicORM.voice_count.desc()).limit(10)
    topics = (await session.execute(tstmt)).scalars().all()
    top_topics = [
        {
            "name": t.name,
            "category": t.taxonomy_category,
            "voice_count": t.voice_count,
            "share_pct": float(t.share_pct or 0),
            "sentiment_dist": t.sentiment_dist or {},
        }
        for t in topics
    ]

    # 建议清单
    sstmt = select(SuggestionORM)
    if product_id:
        sstmt = sstmt.where(SuggestionORM.product_id == product_id)
    suggestions = (await session.execute(sstmt)).scalars().all()
    suggestions_list = [
        {
            "title": s.title,
            "priority": s.priority,
            "status": s.status,
            "product_id": s.product_id,
            "measures": s.measures or [],
        }
        for s in suggestions
    ]

    # 闭环状态
    tasks = (await session.execute(select(ClosedLoopTaskORM))).scalars().all()
    status_counts = {}
    for t in tasks:
        status_counts[t.status or "open"] = status_counts.get(t.status or "open", 0) + 1
    task_effects = []
    for t in tasks:
        metrics = (await session.execute(
            select(TaskMetricORM).where(TaskMetricORM.task_id == t.id).order_by(TaskMetricORM.metric_date)
        )).scalars().all()
        task_effects.append({
            "task_title": t.task_title,
            "status": t.status,
            "baseline_metric": t.baseline_metric or {},
            "latest_share": float(metrics[-1].share_pct) if metrics and metrics[-1].share_pct else None,
            "delta": float(metrics[-1].delta) if metrics and metrics[-1].delta else None,
            "data_source": "demo" if metrics and any(m.source == "manual" for m in metrics) else "auto",
        })

    # 体验指标（V2-M4 M5）：好评率/退货率，有数据填、无则「暂无」
    vw = [VoiceORM.voice_date >= period_start, VoiceORM.voice_date <= period_end]
    if product_id:
        vw.append(VoiceORM.product_id == product_id)
    rated = (await session.execute(
        select(func.count()).select_from(VoiceORM).where(*vw, VoiceORM.star_rating.isnot(None))
    )).scalar() or 0
    good = (await session.execute(
        select(func.count()).select_from(VoiceORM).where(*vw, VoiceORM.star_rating >= 4)
    )).scalar() or 0
    mid = (await session.execute(
        select(func.count()).select_from(VoiceORM).where(*vw, VoiceORM.star_rating == 3)
    )).scalar() or 0
    bad = (await session.execute(
        select(func.count()).select_from(VoiceORM).where(*vw, VoiceORM.star_rating <= 2)
    )).scalar() or 0
    ow = [OrderORM.order_date >= period_start, OrderORM.order_date <= period_end]
    if product_id:
        ow.append(OrderORM.product_id == product_id)
    ototal = (await session.execute(
        select(func.count()).select_from(OrderORM).where(*ow)
    )).scalar() or 0
    refunded = (await session.execute(
        select(func.count()).select_from(OrderORM).where(*ow, OrderORM.refund_status == "refunded")
    )).scalar() or 0
    pending = (await session.execute(
        select(func.count()).select_from(OrderORM).where(*ow, OrderORM.refund_status == "pending")
    )).scalar() or 0
    experience_metrics = {
        "good_review_rate": round(good / rated * 100, 2) if rated else None,
        "mid_review_rate": round(mid / rated * 100, 2) if rated else None,
        "bad_review_rate": round(bad / rated * 100, 2) if rated else None,
        "rated_count": rated,
        "return_rate": round(refunded / ototal * 100, 2) if ototal else None,
        "return_rate_with_pending": round((refunded + pending) / ototal * 100, 2) if ototal else None,
        "order_total": ototal,
        "refunded_count": refunded,
        "pending_refund_count": pending,
        "review_note": "暂无" if not rated else None,
        "order_note": "暂无" if not ototal else None,
    }

    return {
        "period": {"start": period_start.isoformat(), "end": period_end.isoformat()},
        "product_id": product_id,
        "total_voices": total,
        "per_product": per_product,
        "top_topics": top_topics,
        "suggestions": suggestions_list,
        "experience_metrics": experience_metrics,
        "closed_loop": {"status_counts": status_counts, "task_effects": task_effects},
    }
