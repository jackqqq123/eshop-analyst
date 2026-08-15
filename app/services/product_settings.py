"""产品统计时间跨度配置服务（V2-M4 F2）

- resolve_product_window：产品配置 use_custom_window 时返回自定义统计窗口 [stats_start_date, stats_start_date+stats_window_days]
- GET /api/metrics/overview 与 GET /api/products/{pid} 未显式传 window 时调用，覆盖全局默认
"""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ProductSettingORM


async def get_product_setting(session: AsyncSession, product_id: str | None) -> ProductSettingORM | None:
    if not product_id:
        return None
    return (await session.execute(
        select(ProductSettingORM).where(ProductSettingORM.product_id == product_id)
    )).scalar_one_or_none()


async def resolve_product_window(session: AsyncSession, product_id: str | None) -> tuple[date, date] | None:
    """返回产品自定义统计窗口 (start, end)；未配置/未启用返回 None"""
    ps = await get_product_setting(session, product_id)
    if not ps or not ps.use_custom_window or not ps.stats_start_date:
        return None
    days = ps.stats_window_days or 30
    return ps.stats_start_date, ps.stats_start_date + timedelta(days=days)
