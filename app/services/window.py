"""时间窗解析与数据参考点（V2-M2 F6/F7 共用）

- 数据参考点：以库中最新原声日期（max voices.voice_date）为「现在」。
  演示数据窗以数据末端为 now，避免 7d/1m 因真实当前日期超出数据范围而全空。
- resolve_window 返回 (start_date, end_date)，无 window 参数时返回 None（不筛选）。
"""

from datetime import date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import VoiceORM


async def data_reference_date(session: AsyncSession) -> date:
    """库中最新原声日期（无数据回退今天）"""
    d = (await session.execute(select(func.max(VoiceORM.voice_date)))).scalar()
    return d.date() if d else date.today()


def resolve_window(window: str | None, start: str | None, end: str | None, ref: date):
    """返回 (start_date, end_date) 或 None（不筛选）。

    window=1m|7d|custom；custom 需要 start/end（YYYY-MM-DD，闭区间含 end）。
    """
    if not window:
        return None
    if window == "7d":
        return ref - timedelta(days=7), ref
    if window == "1m":
        return ref - timedelta(days=30), ref
    if window == "custom":
        if not start or not end:
            return None
        try:
            s = date.fromisoformat(start)
            e = date.fromisoformat(end)
        except ValueError:
            return None
        if e < s:
            s, e = e, s
        return s, e
    return None


def dt_start(d: date) -> datetime:
    return datetime.combine(d, time.min)


def dt_end(d: date) -> datetime:
    return datetime.combine(d, time.max)
