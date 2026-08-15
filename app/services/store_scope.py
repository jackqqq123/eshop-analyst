"""店铺数据边界（store scope）辅助（V2-M1 F1）

当前无账号体系：scope 校验先做「按传入 store_id 过滤」。
与 M4 鉴权衔接：届时由鉴权中间件注入「用户→店铺集映射」，把当前用户可访问的
店铺集作为 store_id 过滤条件强校验；本模块的函数保持签名兼容（store_id 可扩展为集合）。
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import TopicMembershipORM, VoiceORM


async def store_topic_ids(session: AsyncSession, store_id: str) -> set[int]:
    """该店铺下有原声的主题 id 集合（经 topic_memberships 关联 voices.store_id）"""
    if not store_id:
        return set()
    rows = await session.execute(
        select(TopicMembershipORM.topic_id)
        .join(VoiceORM, VoiceORM.id == TopicMembershipORM.voice_id)
        .where(VoiceORM.store_id == store_id)
        .distinct()
    )
    return {r[0] for r in rows}


async def store_product_ids(session: AsyncSession, store_id: str) -> set[str]:
    """该店铺下的商品 id 集合"""
    if not store_id:
        return set()
    rows = await session.execute(
        select(VoiceORM.product_id).where(VoiceORM.store_id == store_id).distinct()
    )
    return {r[0] for r in rows if r[0]}


async def product_topic_ids(session: AsyncSession, product_id: str) -> set[int]:
    """该商品下的主题 id 集合（V2-M2 F7，经 topic_memberships 关联 voices.product_id）"""
    if not product_id:
        return set()
    rows = await session.execute(
        select(TopicMembershipORM.topic_id)
        .join(VoiceORM, VoiceORM.id == TopicMembershipORM.voice_id)
        .where(VoiceORM.product_id == product_id)
        .distinct()
    )
    return {r[0] for r in rows}
