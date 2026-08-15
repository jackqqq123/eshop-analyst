"""建议优先级综合评分（V2-M4 F11）

公式（PRD §F11）：
  priority_score = 0.3×机会分(含退货率) + 0.25×趋势恶化 + 0.2×退货率
                   + 0.15×好评率影响 + 0.1×可解决性
所有因子归一 0-100；无数据因子用默认值，priority_basis 记录各分项值供前端展开。

因子口径（均在 0-100 尺度，basis 记录原始值）：
- opportunity：机会子因子加权 0.35×频率 + 0.25×影响 + 0.25×严重 + 0.15×可解决 → 0-100
- trend_worsening：(trend_score - 0.5) × 200，clamp 0-100（趋势上升 = 恶化加重）
- return_rate：orders refunded/total(%) × 4 饱和（12% 退货 ≈ 48 分，25% ≈ 100）
- review_impact：100 - 好评率%（无评价数据默认 30 中性偏保守）
- solvability：solvability_score × 100

映射：score ≥ 50 → P0，≥ 40 → P1，否则 P2。
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import OpportunityORM, OrderORM, SuggestionORM, VoiceORM

WEIGHTS = {
    "opportunity": 0.30,
    "trend_worsening": 0.25,
    "return_rate": 0.20,
    "review_impact": 0.15,
    "solvability": 0.10,
}
# (threshold, level)：score ≥ 50 → P0，≥ 40 → P1，else P2
LEVELS = [(50.0, "P0"), (40.0, "P1")]
# 无评价数据时好评率影响的默认值（中性偏保守，不夸大）
REVIEW_DEFAULT = 30.0


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def opportunity_points(opp: OpportunityORM) -> float:
    """机会分（含退货率维度）：机会子因子加权 → 0-100"""
    if not opp:
        return 0.0
    freq = float(opp.frequency_score or 0)
    impact = float(opp.impact_score or 0)
    severity = float(opp.severity_score or 0)
    solv = float(opp.solvability_score or 0)
    return round(100 * (0.35 * freq + 0.25 * impact + 0.25 * severity + 0.15 * solv), 2)


def trend_worsening_points(opp: OpportunityORM) -> float:
    """趋势恶化：trend_score > 0.5 表示上升（恶化），0.65 → 30，0.75 → 50"""
    if not opp:
        return 0.0
    trend = float(opp.trend_score if opp.trend_score is not None else 0.5)
    return round(max(0.0, min(100.0, (trend - 0.5) * 200)), 2)


def return_rate_points(return_rate_pct: float | None) -> float:
    """退货率：refunded/total(%) × 4 饱和（12% → 48，25% → 100）"""
    if return_rate_pct is None:
        return 0.0
    return round(max(0.0, min(100.0, return_rate_pct * 4)), 2)


def review_impact_points(good_rate_pct: float | None) -> float:
    """好评率影响：100 - 好评率%；无评价数据默认中性偏保守"""
    if good_rate_pct is None:
        return REVIEW_DEFAULT
    return round(max(0.0, min(100.0, 100.0 - good_rate_pct)), 2)


def solvability_points(opp: OpportunityORM) -> float:
    if not opp:
        return 0.0
    return round(float(opp.solvability_score or 0) * 100, 2)


def level_for(score: float) -> str:
    for threshold, level in LEVELS:
        if score >= threshold:
            return level
    return "P2"


async def product_return_rate(session: AsyncSession, product_id: str | None) -> dict:
    """orders 退货率（refunded/total 含退款中），返回 {rate_pct, total, refunded, pending}"""
    if not product_id:
        return {"rate_pct": None, "total": 0, "refunded": 0, "pending": 0}
    total = (await session.execute(
        select(func.count()).select_from(OrderORM).where(OrderORM.product_id == product_id)
    )).scalar() or 0
    refunded = (await session.execute(
        select(func.count()).select_from(OrderORM).where(
            OrderORM.product_id == product_id, OrderORM.refund_status == "refunded"
        )
    )).scalar() or 0
    pending = (await session.execute(
        select(func.count()).select_from(OrderORM).where(
            OrderORM.product_id == product_id, OrderORM.refund_status == "pending"
        )
    )).scalar() or 0
    return {
        "rate_pct": round(refunded / total * 100, 2) if total else None,
        "total": total,
        "refunded": refunded,
        "pending": pending,
    }


async def product_good_review_rate(session: AsyncSession, product_id: str | None) -> dict:
    """voices 评价好评率（4-5 星/有评分），无评分返回 {good_rate: None, rated: 0}"""
    if not product_id:
        return {"good_rate": None, "rated": 0, "good": 0}
    rated = (await session.execute(
        select(func.count()).select_from(VoiceORM).where(
            VoiceORM.product_id == product_id, VoiceORM.star_rating.isnot(None)
        )
    )).scalar() or 0
    good = (await session.execute(
        select(func.count()).select_from(VoiceORM).where(
            VoiceORM.product_id == product_id, VoiceORM.star_rating >= 4
        )
    )).scalar() or 0
    return {
        "good_rate": round(good / rated * 100, 2) if rated else None,
        "rated": rated,
        "good": good,
    }


async def _load_opportunity(session: AsyncSession, suggestion: SuggestionORM) -> OpportunityORM | None:
    if not suggestion.opportunity_id:
        return None
    return (await session.execute(
        select(OpportunityORM).where(OpportunityORM.id == suggestion.opportunity_id)
    )).scalar_one_or_none()


async def compute_priority(
    session: AsyncSession,
    suggestion: SuggestionORM,
    opp: OpportunityORM | None = None,
    return_rate: dict | None = None,
    good_review: dict | None = None,
) -> dict:
    """计算单条建议的优先级，返回 {score, level, basis}（不落库）"""
    opp = opp if opp is not None else await _load_opportunity(session, suggestion)
    rr = return_rate if return_rate is not None else await product_return_rate(session, suggestion.product_id)
    gr = good_review if good_review is not None else await product_good_review_rate(session, suggestion.product_id)

    opp_pts = opportunity_points(opp)
    trend_pts = trend_worsening_points(opp)
    return_pts = return_rate_points(rr.get("rate_pct"))
    review_pts = review_impact_points(gr.get("good_rate"))
    solv_pts = solvability_points(opp)

    score = round(
        WEIGHTS["opportunity"] * opp_pts
        + WEIGHTS["trend_worsening"] * trend_pts
        + WEIGHTS["return_rate"] * return_pts
        + WEIGHTS["review_impact"] * review_pts
        + WEIGHTS["solvability"] * solv_pts,
        2,
    )

    basis = {
        "weights": dict(WEIGHTS),
        "factors": {
            "opportunity": {
                "points": opp_pts,
                "score": float(opp.opportunity_score) if opp and opp.opportunity_score is not None else None,
                "frequency": float(opp.frequency_score) if opp and opp.frequency_score is not None else None,
                "impact": float(opp.impact_score) if opp and opp.impact_score is not None else None,
                "severity": float(opp.severity_score) if opp and opp.severity_score is not None else None,
                "trend": float(opp.trend_score) if opp and opp.trend_score is not None else None,
                "return_rate_score": float(opp.return_rate_score) if opp and opp.return_rate_score is not None else None,
            },
            "trend_worsening": {"points": trend_pts, "trend_score": float(opp.trend_score) if opp and opp.trend_score is not None else None},
            "return_rate": {
                "points": return_pts,
                "rate_pct": rr.get("rate_pct"),
                "orders_total": rr.get("total"),
                "refunded": rr.get("refunded"),
                "pending": rr.get("pending"),
            },
            "review_impact": {
                "points": review_pts,
                "good_rate": gr.get("good_rate"),
                "rated": gr.get("rated"),
                "defaulted": gr.get("good_rate") is None,
            },
            "solvability": {"points": solv_pts, "solvability_score": float(opp.solvability_score) if opp and opp.solvability_score is not None else None},
        },
        "thresholds": {"P0": 50, "P1": 40},
        "level": level_for(score),
    }
    return {"score": score, "level": basis["level"], "basis": basis}


async def score_all_suggestions(session: AsyncSession) -> int:
    """回填所有建议的 priority_score/priority_basis + 同步 priority 映射（幂等）"""
    sugs = (await session.execute(select(SuggestionORM).order_by(SuggestionORM.id))).scalars().all()
    if not sugs:
        return 0
    opp_ids = {s.opportunity_id for s in sugs if s.opportunity_id}
    opps = {}
    if opp_ids:
        opps = {o.id: o for o in (await session.execute(
            select(OpportunityORM).where(OpportunityORM.id.in_(opp_ids))
        )).scalars().all()}
    count = 0
    for s in sugs:
        res = await compute_priority(session, s, opp=opps.get(s.opportunity_id))
        s.priority_score = res["score"]
        s.priority_basis = res["basis"]
        s.priority = res["level"]  # 同步映射 P0/P1/P2
        count += 1
    await session.commit()
    return count
