"""店铺归并服务（V2-M1 F1）

导入/清洗时按「原始店铺名」精确归并 stores：
- 同一原始店名重复出现命中同一店铺（store_id = 原始店名），复用不再建店
- 不做近似/去修饰词匹配——名字相近也可能对应两家不同店铺，绝不自动合并
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import StoreORM


async def resolve_store(
    session: AsyncSession,
    shop_name: str | None,
    platform: str | None = None,
) -> StoreORM | None:
    """按原始店铺名精确归并到 stores：命中 store_id 则复用，否则自动建店。

    幂等：重复调用同一店铺名不会重复建店。
    """
    if not shop_name or not shop_name.strip():
        return None
    name = shop_name.strip()

    store = (await session.execute(
        select(StoreORM).where(StoreORM.store_id == name)
    )).scalar_one_or_none()
    if store is None:
        store = StoreORM(
            store_id=name,
            store_name=name,
            platform=platform or "other",
            status="active",
        )
        session.add(store)
        await session.flush()
    return store
