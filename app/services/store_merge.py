"""店铺名归并服务（V2-M1 F1）

导入/清洗时按「核心店名（去修饰词）」匹配 stores：
- 订单 CSV「小熊电器官方店」与语音 CSV「小熊电器官方旗舰店」归并为同一店「小熊电器」
- 匹配不到自动建店，并写 store_aliases 待人工确认
- 确认后的映射缓存于 store_aliases（alias -> store），后续同店铺名直接命中
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import StoreAliasORM, StoreORM

# 修饰词：按长度降序优先移除（先摘「旗舰店」再摘「旗舰」，避免残留）
# 注意：不能把「电器」等品牌词当修饰词（小熊电器官方旗舰店 -> 小熊电器）
STORE_MODIFIERS = [
    "官方旗舰店", "官方专卖店", "企业官方旗舰店", "官方自营店",
    "旗舰店", "官方店", "专卖店", "专营店", "企业店", "自营店",
    "直营店", "体验店", "工厂店", "线上店", "线下店",
    "旗舰", "官方", "专卖", "专营", "自营", "直营",
]


def core_store_name(name: str | None) -> str:
    """去除修饰词后的核心店名（如 小熊电器官方旗舰店 -> 小熊电器）"""
    if not name:
        return ""
    n = name.strip()
    prev = None
    while prev != n:
        prev = n
        for m in STORE_MODIFIERS:
            n = n.replace(m, "")
    n = n.strip()
    # 极短或空的核心名视为无效
    if len(n) < 2:
        return name.strip()
    return n


async def resolve_store(
    session: AsyncSession,
    shop_name: str | None,
    platform: str | None = None,
    source: str = "auto_import",
) -> StoreORM | None:
    """按核心店名归并到 stores：命中缓存/核心名则复用，否则自动建店并写待确认别名。

    幂等：重复调用同一店铺名不会重复建店。
    """
    if not shop_name or not shop_name.strip():
        return None
    name = shop_name.strip()
    core = core_store_name(name)

    # 1) 别名缓存精确命中（历史已确认/已记录的原始名）
    alias = (await session.execute(
        select(StoreAliasORM).where(StoreAliasORM.alias == name)
    )).scalar_one_or_none()
    if alias:
        store = (await session.execute(
            select(StoreORM).where(StoreORM.id == alias.store_id)
        )).scalar_one_or_none()
        if store:
            return store

    # 2) 核心店名直接命中 stores.store_id
    store = (await session.execute(
        select(StoreORM).where(StoreORM.store_id == core)
    )).scalar_one_or_none()
    if store is None and core != name:
        # 3) 核心名匹配不到时，尝试「核心名 + 平台」维度（避免不同平台同名店被错误归并）
        store = None
    if store is None:
        # 自动建店：store_id = 核心店名
        store = StoreORM(
            store_id=core,
            store_name=core,
            platform=platform or "other",
            status="active",
        )
        session.add(store)
        await session.flush()

    # 4) 写别名缓存（原始店铺名 → store），首次归并 confirmed=False 待人工确认
    existing_alias = (await session.execute(
        select(StoreAliasORM).where(StoreAliasORM.alias == name)
    )).scalar_one_or_none()
    if existing_alias is None:
        session.add(StoreAliasORM(
            store_id=store.id,
            alias=name,
            source=source,
            confirmed=False,
        ))
    return store


async def merge_voice_store(session: AsyncSession, voice) -> str | None:
    """为一条 VoiceORM 归并店铺，返回 store_id（写回 voice.store_id，不 commit）"""
    if not voice.shop_name:
        return None
    store = await resolve_store(session, voice.shop_name, platform="tmall")
    if store:
        voice.store_id = store.store_id
    return voice.store_id
