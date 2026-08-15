"""products 路由：商品页自动生成与聚合（V2-M2 F5）

- GET /api/products：商品列表（store/product/搜索过滤），读取时自动聚合生成常规字段
- GET /api/products/{pid}：商品详情聚合（基本信息 + 指标卡 + 相关改进机会 + 相关建议）
- PATCH /api/products/{pid}：人工补充字段编辑（specs/owner/notes）
"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import OpportunityORM, OrderORM, ProductORM, SuggestionORM, TopicORM, VoiceORM
from app.services.product_auto import ensure_products
from app.services.product_settings import resolve_product_window
from app.services.window import dt_end, dt_start

router = APIRouter(prefix="/api", tags=["products"])


def _product_dict(p):
    return {
        "id": p.id,
        "product_id": p.product_id,
        "store_id": p.store_id,
        "product_title": p.product_title,
        "image_url": p.image_url,
        "product_url": p.product_url,
        "price_min": float(p.price_min) if p.price_min is not None else None,
        "price_max": float(p.price_max) if p.price_max is not None else None,
        "sales_count": p.sales_count,
        "good_review_rate": float(p.good_review_rate) if p.good_review_rate is not None else None,
        "return_rate": float(p.return_rate) if p.return_rate is not None else None,
        "stats_start": p.stats_start.isoformat() if p.stats_start else None,
        "stats_end": p.stats_end.isoformat() if p.stats_end else None,
        "specs": p.specs or {},
        "owner": p.owner,
        "notes": p.notes,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "updated_at": p.updated_at.isoformat() if p.updated_at else None,
    }


class ProductPatchIn(BaseModel):
    specs: dict | None = None
    owner: str | None = None
    notes: str | None = None


async def _get_product_or_404(session, pid: str) -> ProductORM:
    p = (await session.execute(select(ProductORM).where(ProductORM.product_id == pid))).scalar_one_or_none()
    if not p:
        raise HTTPException(404, f"product not found: {pid}")
    return p


@router.get("/products")
async def list_products(
    store_id: Optional[str] = None,
    product_id: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = Query(200, ge=1, le=500),
):
    """商品列表（自动生成），支持 店铺/商品/标题关键词 过滤"""
    async with eshop_pg_client_manager.session_factory() as session:
        await ensure_products(session)
        await session.commit()
        stmt = select(ProductORM).order_by(ProductORM.id)
        if store_id:
            stmt = stmt.where(ProductORM.store_id == store_id)
        if product_id:
            stmt = stmt.where(ProductORM.product_id == product_id)
        if q:
            stmt = stmt.where(ProductORM.product_title.ilike(f"%{q}%"))
        rows = (await session.execute(stmt.limit(limit))).scalars().all()
    return [_product_dict(p) for p in rows]


@router.get("/products/{pid}")
async def get_product(pid: str):
    """商品详情聚合：基本信息 + 指标卡 + 该商品相关改进机会 + 相关建议

    V2-M4 F2：未显式传 window 且该产品配置 use_custom_window 时，指标卡按
    stats_start_date + stats_window_days 计算窗口（好评率/退货率/声量窗口内重算）。
    """
    async with eshop_pg_client_manager.session_factory() as session:
        await ensure_products(session)
        await session.commit()
        p = await _get_product_or_404(session, pid)

        # V2-M4 F2：产品自定义统计窗口（覆盖全局默认）
        pw = await resolve_product_window(session, pid)
        vrange = []
        orange = []
        window_meta = None
        if pw:
            vrange = [VoiceORM.voice_date >= dt_start(pw[0]), VoiceORM.voice_date <= dt_end(pw[1])]
            orange = [OrderORM.order_date >= pw[0], OrderORM.order_date <= pw[1]]
            window_meta = {"key": "custom", "start": pw[0].isoformat(), "end": pw[1].isoformat()}

        # 指标卡：声量/投诉数（voices，窗口内）
        vwhere = [VoiceORM.product_id == pid, *vrange]
        vcount = (await session.execute(
            select(func.count()).select_from(VoiceORM).where(*vwhere)
        )).scalar() or 0
        ccount = (await session.execute(
            select(func.count()).select_from(VoiceORM).where(*vwhere, VoiceORM.is_complaint.is_(True))
        )).scalar() or 0
        rated = (await session.execute(
            select(func.count()).select_from(VoiceORM).where(*vwhere, VoiceORM.star_rating.isnot(None))
        )).scalar() or 0
        good = (await session.execute(
            select(func.count()).select_from(VoiceORM).where(*vwhere, VoiceORM.star_rating >= 4)
        )).scalar() or 0
        good_review_rate = round(good / rated * 100, 2) if rated else None

        # 退货率（orders，窗口内）
        owhere = [OrderORM.product_id == pid, *orange]
        ototal = (await session.execute(
            select(func.count()).select_from(OrderORM).where(*owhere)
        )).scalar() or 0
        refunded = (await session.execute(
            select(func.count()).select_from(OrderORM).where(*owhere, OrderORM.refund_status == "refunded")
        )).scalar() or 0
        return_rate = round(refunded / ototal * 100, 2) if ototal else None

        # 该商品相关改进机会（含机会分/主题）
        opp_rows = (await session.execute(
            select(OpportunityORM).where(OpportunityORM.product_id == pid)
            .order_by(OpportunityORM.opportunity_score.desc())
        )).scalars().all()
        topic_ids = {o.topic_id for o in opp_rows if o.topic_id}
        topics = {}
        if topic_ids:
            topics = {t.id: t for t in (await session.execute(
                select(TopicORM).where(TopicORM.id.in_(topic_ids))
            )).scalars().all()}
        opportunities = [
            {
                "id": o.id,
                "topic_id": o.topic_id,
                "topic_name": topics[o.topic_id].name if o.topic_id in topics else None,
                "topic_category": topics[o.topic_id].taxonomy_category if o.topic_id in topics else None,
                "product_id": o.product_id,
                "product_name": o.product_name,
                "voice_count": o.voice_count,
                "opportunity_score": float(o.opportunity_score or 0),
                "return_rate_score": float(o.return_rate_score) if o.return_rate_score is not None else None,
                "share_pct": float(o.share_pct or 0),
                "status": o.status,
            }
            for o in opp_rows
        ]

        # 相关建议
        sug_rows = (await session.execute(
            select(SuggestionORM).where(SuggestionORM.product_id == pid).order_by(SuggestionORM.id)
        )).scalars().all()
        suggestions = [
            {
                "id": s.id,
                "title": s.title,
                "problem_desc": s.problem_desc,
                "priority": s.priority,
                "status": s.status,
                "measures": s.measures or [],
                "expected_benefit": s.expected_benefit,
                "opportunity_id": s.opportunity_id,
            }
            for s in sug_rows
        ]

    return {
        **_product_dict(p),
        "metrics": {
            "voice_count": vcount,
            "complaint_count": ccount,
            "rated_count": rated,
            "good_review_rate": good_review_rate,
            "return_rate": return_rate,
            "review_source": "na" if rated == 0 else "real",
            "window": window_meta,
            "stats_window": {
                "full_start": p.stats_start.isoformat() if p.stats_start else None,
                "full_end": p.stats_end.isoformat() if p.stats_end else None,
            },
        },
        "opportunities": opportunities,
        "suggestions": suggestions,
    }


@router.patch("/products/{pid}")
async def patch_product(pid: str, body: ProductPatchIn):
    """人工补充字段编辑（规格/定位 specs、负责人 owner、备注 notes）"""
    async with eshop_pg_client_manager.session_factory() as session:
        await ensure_products(session)
        await session.commit()
        p = await _get_product_or_404(session, pid)
        if body.specs is not None:
            p.specs = body.specs
        if body.owner is not None:
            p.owner = body.owner
        if body.notes is not None:
            p.notes = body.notes
        await session.commit()
        await session.refresh(p)
    return _product_dict(p)
