"""效果曲线与时效验证服务（V2-M3 F9）

- metric_daily_series：产品在时间窗内的指标日时序（好评率/中评率/差评率/退货率/投诉占比/主题声量占比）
- metric_value_at：某日期口径下的指标值（落地日基线，窗口内最接近值）
- refresh_effect_verdict：按 基线 + 观察窗内最新值 判定 有效/无效/待观察
- upsert_observation_snapshots：落地日之后观察窗内的指标快照写入 metric_snapshots

口径对齐 V2-M2 F6：
- 好评率 = 评价类原声 4-5 星 / 有评分原声；中评 = 3 星；差评 = 1-2 星（无评分数据 value=None）
- 退货率 = refunded / orders（每日）
- 投诉声量占比 = is_complaint / voices（每日）
- 主题声量占比 = 该主题原声 / voices（每日，需 topic_id）
"""

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ClosedLoopTaskORM, OrderORM, TopicMembershipORM, VoiceORM

# 负向指标：值下降代表改善
NEGATIVE_METRICS = {"return_rate", "complaint_rate", "topic_share"}


async def data_reference_for(session: AsyncSession, metric_type: str | None) -> date:
    """按指标类型取数据参考点（订单类用最新订单日期，其余用最新原声日期）"""
    if metric_type == "return_rate":
        d = (await session.execute(select(func.max(OrderORM.order_date)))).scalar()
        return d or date.today()
    d = (await session.execute(select(func.max(VoiceORM.voice_date)))).scalar()
    return d.date() if d else date.today()


async def metric_daily_series(
    session: AsyncSession,
    product_id: str,
    metric_type: str,
    topic_id: int | None = None,
    start: date | None = None,
    end: date | None = None,
) -> list[dict]:
    """产品在 [start, end] 内的指标日时序，按天聚合。

    返回 [{date, value(%), base_count}]，value 为 None 表示当日无数据。
    """
    if start and end and end < start:
        start, end = end, start

    # ---- 原声类指标：按 voice_date 分组 ----
    if metric_type in ("good_review_rate", "mid_review_rate", "bad_review_rate", "complaint_rate", "topic_share"):
        vwhere = [VoiceORM.product_id == product_id]
        if start:
            vwhere.append(VoiceORM.voice_date >= start)
        if end:
            vwhere.append(VoiceORM.voice_date <= end + timedelta(days=1))
        rows = (await session.execute(
            select(
                func.date(VoiceORM.voice_date).label("d"),
                VoiceORM.is_complaint,
                VoiceORM.star_rating,
            ).where(*vwhere)
        )).all()

        # 主题声量占比需要该主题原声 id 集合
        topic_voice_ids = set()
        if metric_type == "topic_share" and topic_id:
            tm = (await session.execute(
                select(TopicMembershipORM.voice_id).where(TopicMembershipORM.topic_id == topic_id)
            )).scalars().all()
            topic_voice_ids = set(tm)

        total_by_day: dict[date, int] = defaultdict(int)
        complaint_by_day: dict[date, int] = defaultdict(int)
        rated_by_day: dict[date, int] = defaultdict(int)
        good_by_day: dict[date, int] = defaultdict(int)
        mid_by_day: dict[date, int] = defaultdict(int)
        bad_by_day: dict[date, int] = defaultdict(int)
        topic_by_day: dict[date, int] = defaultdict(int)

        for d, is_complaint, star in rows:
            dd = d if isinstance(d, date) else d.date()
            total_by_day[dd] += 1
            if is_complaint:
                complaint_by_day[dd] += 1
            if star is not None:
                rated_by_day[dd] += 1
                if star >= 4:
                    good_by_day[dd] += 1
                elif star == 3:
                    mid_by_day[dd] += 1
                elif star <= 2:
                    bad_by_day[dd] += 1
            if dd in topic_voice_ids or d in topic_voice_ids:
                topic_by_day[dd] += 1

        all_days = sorted(total_by_day.keys())
        out = []
        for dd in all_days:
            if metric_type == "complaint_rate":
                value = round(complaint_by_day[dd] / total_by_day[dd] * 100, 2) if total_by_day[dd] else None
                base = total_by_day[dd]
            elif metric_type == "topic_share":
                value = round(topic_by_day[dd] / total_by_day[dd] * 100, 2) if total_by_day[dd] else None
                base = total_by_day[dd]
            else:
                rated = rated_by_day[dd]
                if not rated:
                    value = None
                elif metric_type == "good_review_rate":
                    value = round(good_by_day[dd] / rated * 100, 2)
                elif metric_type == "mid_review_rate":
                    value = round(mid_by_day[dd] / rated * 100, 2)
                else:
                    value = round(bad_by_day[dd] / rated * 100, 2)
                base = rated
            out.append({"date": dd.isoformat(), "value": value, "base_count": base})
        return out

    # ---- 订单类指标：退货率按 order_date 分组 ----
    if metric_type == "return_rate":
        owhere = [OrderORM.product_id == product_id]
        if start:
            owhere.append(OrderORM.order_date >= start)
        if end:
            owhere.append(OrderORM.order_date <= end)
        rows = (await session.execute(
            select(OrderORM.order_date, OrderORM.refund_status).where(*owhere)
        )).all()
        total_by_day: dict[date, int] = defaultdict(int)
        refund_by_day: dict[date, int] = defaultdict(int)
        for d, refund_status in rows:
            dd = d if isinstance(d, date) else d.date()
            total_by_day[dd] += 1
            if refund_status == "refunded":
                refund_by_day[dd] += 1
        out = []
        for dd in sorted(total_by_day.keys()):
            value = round(refund_by_day[dd] / total_by_day[dd] * 100, 2) if total_by_day[dd] else None
            out.append({"date": dd.isoformat(), "value": value, "base_count": total_by_day[dd]})
        return out

    return []


async def metric_value_at(
    session: AsyncSession,
    product_id: str,
    metric_type: str,
    topic_id: int | None,
    at: date,
    lookback_days: int = 7,
) -> dict | None:
    """落地日口径的指标值：优先 [at-lookback, at] 窗口内均值，否则取最接近 at 的单点。

    返回 {'value', 'date', 'base_count'}；无任何数据返回 None。
    """
    start = at - timedelta(days=lookback_days)
    series = await metric_daily_series(session, product_id, metric_type, topic_id, start=start, end=at)
    with_value = [p for p in series if p["value"] is not None]
    if not with_value:
        return None
    if len(with_value) == 1:
        p = with_value[0]
        return {"value": p["value"], "date": p["date"], "base_count": p["base_count"]}
    avg = round(sum(p["value"] for p in with_value) / len(with_value), 2)
    return {"value": avg, "date": with_value[-1]["date"], "base_count": sum(p["base_count"] for p in with_value)}


async def current_metric_value(
    session: AsyncSession,
    product_id: str,
    metric_type: str,
    topic_id: int | None,
    at: date,
    lookback_days: int = 7,
) -> dict | None:
    """观察时点指标值：取 [at-lookback, at] 内最新单点值（供判定对比）。"""
    start = at - timedelta(days=lookback_days)
    series = await metric_daily_series(session, product_id, metric_type, topic_id, start=start, end=at)
    with_value = [p for p in series if p["value"] is not None]
    if not with_value:
        return None
    p = with_value[-1]
    return {"value": p["value"], "date": p["date"], "base_count": p["base_count"]}


def evaluate_effect(baseline: float, current: float, metric_type: str) -> str:
    """按指标方向判定 有效/无效：负向指标下降=有效，正向指标（好评率）上升=有效。"""
    if baseline is None or current is None:
        return "observing"
    improved = current < baseline if metric_type in NEGATIVE_METRICS else current > baseline
    return "effective" if improved else "ineffective"


async def task_product_id(session: AsyncSession, task: ClosedLoopTaskORM) -> str | None:
    """任务关联建议的商品 id（建议→商品）"""
    if not task.suggestion_id:
        return None
    from app.models import SuggestionORM

    sug = (await session.execute(
        select(SuggestionORM).where(SuggestionORM.id == task.suggestion_id)
    )).scalar_one_or_none()
    return sug.product_id if sug else None


async def task_topic_id(session: AsyncSession, task: ClosedLoopTaskORM) -> int | None:
    """任务关联建议的主题 id"""
    if not task.suggestion_id:
        return None
    from app.models import SuggestionORM

    sug = (await session.execute(
        select(SuggestionORM).where(SuggestionORM.id == task.suggestion_id)
    )).scalar_one_or_none()
    return sug.topic_id if sug else None


async def refresh_effect_verdict(session: AsyncSession, task: ClosedLoopTaskORM) -> str:
    """按 落地日 + 观察窗 + 基线 刷新 effect_verdict 并持久化。

    判定规则：
    - 未配置落地日/指标 → pending
    - 数据参考点早于落地日 或 落地日无基线 → observing（待观察）
    - 参考点 - 落地日 < 观察窗 → observing（观察中，未到窗满）
    - 窗满后按 当前值 vs 基线 判定 effective/ineffective
    """
    if not task.measure_landed_date or not task.effect_metric:
        task.effect_verdict = "pending"
        return task.effect_verdict

    pid = await task_product_id(session, task)
    if not pid:
        task.effect_verdict = "observing"
        return task.effect_verdict

    tid = await task_topic_id(session, task)
    landed = task.measure_landed_date
    window_days = task.effect_window_days or 14
    metric = task.effect_metric

    ref = await data_reference_for(session, metric)
    if ref < landed:
        task.effect_verdict = "observing"
        return task.effect_verdict

    baseline = await metric_value_at(session, pid, metric, tid, at=landed)
    if not baseline or baseline["value"] is None:
        task.effect_verdict = "observing"
        return task.effect_verdict

    if (ref - landed).days < window_days:
        task.effect_verdict = "observing"
        return task.effect_verdict

    current = await current_metric_value(session, pid, metric, tid, at=ref)
    if not current or current["value"] is None:
        task.effect_verdict = "observing"
        return task.effect_verdict

    task.effect_verdict = evaluate_effect(baseline["value"], current["value"], metric)
    return task.effect_verdict
