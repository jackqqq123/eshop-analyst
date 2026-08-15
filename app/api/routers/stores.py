"""stores 路由：店铺 CRUD / 成员管理 / 别名归并确认 / current（V2-M1 F1）

store scope 说明：当前无账号体系，`GET /api/stores/current` 返回全部 active 店铺，
预留「用户→店铺集映射」接口（M4 鉴权时替换为按当前用户可访问店铺集过滤）。
"""

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import (
    OpportunityORM,
    OrderORM,
    ProductORM,
    StoreAliasORM,
    StoreMemberORM,
    StoreORM,
    TopicORM,
    VoiceORM,
)
from app.services.product_auto import ensure_products
from app.services.store_scope import store_topic_ids

router = APIRouter(prefix="/api", tags=["stores"])

STORE_ROLES = ["product_manager", "department_manager", "store_manager", "operator"]


def _store_dict(s):
    return {
        "id": s.id,
        "store_id": s.store_id,
        "store_name": s.store_name,
        "platform": s.platform,
        "owner": s.owner,
        "status": s.status,
    }


# ---------- 入参模型 ----------

class StoreIn(BaseModel):
    store_id: str
    store_name: str | None = None
    platform: str | None = "other"
    owner: str | None = None
    status: str | None = "active"


class StorePatchIn(BaseModel):
    store_name: str | None = None
    platform: str | None = None
    owner: str | None = None
    status: str | None = None


class MemberIn(BaseModel):
    user_id: str
    display_name: str | None = None
    role: str | None = "operator"
    is_admin: bool | None = False


class AliasConfirmIn(BaseModel):
    confirmed: bool = True


# ---------- 店铺列表（含统计） ----------

@router.get("/stores")
async def list_stores():
    """店铺列表，含 店内商品/声量/好评率/退货率 统计"""
    async with eshop_pg_client_manager.session_factory() as session:
        stores = (await session.execute(
            select(StoreORM).order_by(StoreORM.id)
        )).scalars().all()
        items = []
        for s in stores:
            voice_count = (await session.execute(
                select(func.count()).select_from(VoiceORM).where(VoiceORM.store_id == s.store_id)
            )).scalar() or 0
            positive = (await session.execute(
                select(func.count()).select_from(VoiceORM).where(
                    VoiceORM.store_id == s.store_id, VoiceORM.emotion_final == "positive"
                )
            )).scalar() or 0
            product_ids = set((await session.execute(
                select(VoiceORM.product_id).where(VoiceORM.store_id == s.store_id).distinct()
            )).scalars().all())
            order_total = (await session.execute(
                select(func.count()).select_from(OrderORM).where(OrderORM.store_id == s.store_id)
            )).scalar() or 0
            refunded = (await session.execute(
                select(func.count()).select_from(OrderORM).where(
                    OrderORM.store_id == s.store_id, OrderORM.refund_status == "refunded"
                )
            )).scalar() or 0
            member_count = (await session.execute(
                select(func.count()).select_from(StoreMemberORM).where(StoreMemberORM.store_id == s.id)
            )).scalar() or 0
            pending_aliases = (await session.execute(
                select(func.count()).select_from(StoreAliasORM).where(
                    StoreAliasORM.store_id == s.id, StoreAliasORM.confirmed.is_(False)
                )
            )).scalar() or 0
            items.append({
                **_store_dict(s),
                "voice_count": voice_count,
                "product_count": len(product_ids),
                "good_review_rate": round(positive / voice_count * 100, 2) if voice_count else None,
                "order_count": order_total,
                "return_rate": round(refunded / order_total * 100, 2) if order_total else None,
                "member_count": member_count,
                "pending_aliases": pending_aliases,
            })
    return items


@router.get("/stores/current")
async def current_stores():
    """当前用户可访问店铺集（无账号体系：返回全部 active；M4 鉴权替换为用户→店铺集映射）"""
    async with eshop_pg_client_manager.session_factory() as session:
        stores = (await session.execute(
            select(StoreORM).where(StoreORM.status == "active").order_by(StoreORM.id)
        )).scalars().all()
    return {
        "store_ids": [s.store_id for s in stores],
        "stores": [_store_dict(s) for s in stores],
        "scope_note": "当前无账号体系，返回全部 active 店铺；M4 鉴权后按用户店铺集强校验",
    }


# ---------- 店铺 CRUD ----------

@router.post("/stores")
async def create_store(body: StoreIn):
    async with eshop_pg_client_manager.session_factory() as session:
        exists = (await session.execute(
            select(StoreORM).where(StoreORM.store_id == body.store_id)
        )).scalar_one_or_none()
        if exists:
            raise HTTPException(409, f"store_id 已存在: {body.store_id}")
        s = StoreORM(
            store_id=body.store_id,
            store_name=body.store_name or body.store_id,
            platform=body.platform or "other",
            owner=body.owner,
            status=body.status or "active",
        )
        session.add(s)
        await session.commit()
        await session.refresh(s)
    return _store_dict(s)


@router.patch("/stores/{sid}")
async def update_store(sid: int, body: StorePatchIn):
    async with eshop_pg_client_manager.session_factory() as session:
        s = (await session.execute(select(StoreORM).where(StoreORM.id == sid))).scalar_one_or_none()
        if not s:
            raise HTTPException(404, "store not found")
        for k, v in body.model_dump().items():
            if v is not None:
                setattr(s, k, v)
        await session.commit()
    return _store_dict(s)


@router.delete("/stores/{sid}")
async def delete_store(sid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        s = (await session.execute(select(StoreORM).where(StoreORM.id == sid))).scalar_one_or_none()
        if not s:
            raise HTTPException(404, "store not found")
        await session.execute(delete(StoreMemberORM).where(StoreMemberORM.store_id == s.id))
        await session.execute(delete(StoreAliasORM).where(StoreAliasORM.store_id == s.id))
        await session.delete(s)
        await session.commit()
    return {"ok": True}


@router.get("/stores/{sid}")
async def get_store(sid: int):
    """店铺详情：基本信息 + 店内商品列表 + 该店改进机会聚合（V2-M2 F5 扩展）+ 别名 + 成员"""
    async with eshop_pg_client_manager.session_factory() as session:
        s = (await session.execute(select(StoreORM).where(StoreORM.id == sid))).scalar_one_or_none()
        if not s:
            raise HTTPException(404, "store not found")
        aliases = (await session.execute(
            select(StoreAliasORM).where(StoreAliasORM.store_id == s.id).order_by(StoreAliasORM.id)
        )).scalars().all()
        members = (await session.execute(
            select(StoreMemberORM).where(StoreMemberORM.store_id == s.id)
        )).scalars().all()

        # V2-M2 F5：店内商品列表（自动生成）+ 该店改进机会聚合
        await ensure_products(session)
        await session.commit()
        products = (await session.execute(
            select(ProductORM).where(ProductORM.store_id == s.store_id).order_by(ProductORM.id)
        )).scalars().all()
        topic_ids = await store_topic_ids(session, s.store_id)
        opp_stmt = select(OpportunityORM)
        if topic_ids:
            opp_stmt = opp_stmt.where(OpportunityORM.topic_id.in_(topic_ids))
        else:
            opp_stmt = opp_stmt.where(False)
        opp_rows = (await session.execute(
            opp_stmt.order_by(OpportunityORM.opportunity_score.desc())
        )).scalars().all()
        opp_topic_ids = {o.topic_id for o in opp_rows if o.topic_id}
        opp_topics = {}
        if opp_topic_ids:
            opp_topics = {t.id: t for t in (await session.execute(
                select(TopicORM).where(TopicORM.id.in_(opp_topic_ids))
            )).scalars().all()}
        opportunities = [
            {
                "id": o.id,
                "topic_id": o.topic_id,
                "topic_name": opp_topics[o.topic_id].name if o.topic_id in opp_topics else None,
                "topic_category": opp_topics[o.topic_id].taxonomy_category if o.topic_id in opp_topics else None,
                "product_id": o.product_id,
                "product_name": o.product_name,
                "voice_count": o.voice_count,
                "opportunity_score": float(o.opportunity_score or 0),
                "share_pct": float(o.share_pct or 0),
                "status": o.status,
            }
            for o in opp_rows
        ]
    return {
        **_store_dict(s),
        "products": [
            {
                "product_id": p.product_id,
                "product_title": p.product_title,
                "image_url": p.image_url,
                "sales_count": p.sales_count,
                "good_review_rate": float(p.good_review_rate) if p.good_review_rate is not None else None,
                "return_rate": float(p.return_rate) if p.return_rate is not None else None,
                "price_min": float(p.price_min) if p.price_min is not None else None,
                "price_max": float(p.price_max) if p.price_max is not None else None,
            }
            for p in products
        ],
        "opportunities": opportunities,
        "aliases": [
            {"id": a.id, "alias": a.alias, "source": a.source, "confirmed": a.confirmed}
            for a in aliases
        ],
        "members": [
            {"id": m.id, "user_id": m.user_id, "display_name": m.display_name,
             "role": m.role, "is_admin": bool(m.is_admin)}
            for m in members
        ],
    }


# ---------- 别名归并确认 ----------

@router.get("/stores/{sid}/aliases")
async def list_aliases(sid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        aliases = (await session.execute(
            select(StoreAliasORM).where(StoreAliasORM.store_id == sid).order_by(StoreAliasORM.id)
        )).scalars().all()
    return [
        {"id": a.id, "alias": a.alias, "source": a.source, "confirmed": a.confirmed}
        for a in aliases
    ]


@router.patch("/stores/{sid}/aliases/{aid}")
async def confirm_alias(sid: int, aid: int, body: AliasConfirmIn):
    async with eshop_pg_client_manager.session_factory() as session:
        a = (await session.execute(
            select(StoreAliasORM).where(StoreAliasORM.id == aid, StoreAliasORM.store_id == sid)
        )).scalar_one_or_none()
        if not a:
            raise HTTPException(404, "alias not found")
        a.confirmed = body.confirmed
        await session.commit()
    return {"id": a.id, "alias": a.alias, "confirmed": a.confirmed}


@router.delete("/stores/{sid}/aliases/{aid}")
async def delete_alias(sid: int, aid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        a = (await session.execute(
            select(StoreAliasORM).where(StoreAliasORM.id == aid, StoreAliasORM.store_id == sid)
        )).scalar_one_or_none()
        if not a:
            raise HTTPException(404, "alias not found")
        await session.delete(a)
        await session.commit()
    return {"ok": True}


# ---------- 店铺成员 ----------

@router.get("/stores/{sid}/members")
async def list_members(sid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        members = (await session.execute(
            select(StoreMemberORM).where(StoreMemberORM.store_id == sid)
        )).scalars().all()
    return [
        {"id": m.id, "user_id": m.user_id, "display_name": m.display_name,
         "role": m.role, "is_admin": bool(m.is_admin)}
        for m in members
    ]


@router.post("/stores/{sid}/members")
async def add_member(sid: int, body: MemberIn):
    if body.role not in STORE_ROLES:
        raise HTTPException(400, f"role 必须是 {STORE_ROLES} 之一")
    async with eshop_pg_client_manager.session_factory() as session:
        exists = (await session.execute(
            select(StoreMemberORM).where(
                StoreMemberORM.store_id == sid, StoreMemberORM.user_id == body.user_id
            )
        )).scalar_one_or_none()
        if exists:
            raise HTTPException(409, "成员已存在")
        m = StoreMemberORM(
            store_id=sid,
            user_id=body.user_id,
            display_name=body.display_name,
            role=body.role,
            is_admin=body.is_admin or False,
        )
        session.add(m)
        await session.commit()
        await session.refresh(m)
    return {"id": m.id, "user_id": m.user_id, "display_name": m.display_name,
            "role": m.role, "is_admin": bool(m.is_admin)}


@router.patch("/stores/{sid}/members/{mid}")
async def update_member(sid: int, mid: int, body: MemberIn):
    async with eshop_pg_client_manager.session_factory() as session:
        m = (await session.execute(
            select(StoreMemberORM).where(StoreMemberORM.id == mid, StoreMemberORM.store_id == sid)
        )).scalar_one_or_none()
        if not m:
            raise HTTPException(404, "member not found")
        if body.display_name is not None:
            m.display_name = body.display_name
        if body.role is not None:
            if body.role not in STORE_ROLES:
                raise HTTPException(400, f"role 必须是 {STORE_ROLES} 之一")
            m.role = body.role
        if body.is_admin is not None:
            m.is_admin = body.is_admin
        await session.commit()
    return {"id": m.id, "user_id": m.user_id, "display_name": m.display_name,
            "role": m.role, "is_admin": bool(m.is_admin)}


@router.delete("/stores/{sid}/members/{mid}")
async def remove_member(sid: int, mid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        m = (await session.execute(
            select(StoreMemberORM).where(StoreMemberORM.id == mid, StoreMemberORM.store_id == sid)
        )).scalar_one_or_none()
        if not m:
            raise HTTPException(404, "member not found")
        await session.delete(m)
        await session.commit()
    return {"ok": True}
