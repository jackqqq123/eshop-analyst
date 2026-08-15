"""product_settings 路由：每产品统计时间跨度配置（V2-M4 F2）

- GET /api/product-settings：全部配置（含商品标题）
- PUT /api/product-settings：按 product_id upsert 一条
- GET /api/product-settings/{product_id}：单条
- PUT /api/product-settings/{product_id}：按路径 product_id upsert
生效：GET /api/metrics/overview 与 GET /api/products/{pid} 未显式传 window 时，
若该产品 use_custom_window 则按 stats_start_date + stats_window_days 计算窗口。
"""

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import ProductORM, ProductSettingORM
from app.services.product_settings import get_product_setting

router = APIRouter(prefix="/api", tags=["product_settings"])


class ProductSettingIn(BaseModel):
    product_id: str | None = None
    store_id: str | None = None
    stats_start_date: str | None = None
    stats_window_days: int | None = None
    use_custom_window: bool | None = None
    notes: str | None = None


def _to_dict(s, product_title=None):
    return {
        "id": s.id,
        "product_id": s.product_id,
        "product_title": product_title,
        "store_id": s.store_id,
        "stats_start_date": s.stats_start_date.isoformat() if s.stats_start_date else None,
        "stats_window_days": s.stats_window_days,
        "use_custom_window": bool(s.use_custom_window),
        "notes": s.notes,
        "updated_at": s.updated_at.isoformat() if s.updated_at else None,
    }


async def _apply_body(session, s: ProductSettingORM, body: ProductSettingIn, product_id_override: str | None = None):
    """字段覆盖（部分更新），日期格式校验"""
    data = body.model_dump(exclude_none=True)
    pid = product_id_override or data.pop("product_id", None)
    if pid:
        s.product_id = pid
    if "stats_start_date" in data:
        from datetime import date
        v = data["stats_start_date"]
        s.stats_start_date = date.fromisoformat(v) if v else None
    if "store_id" in data:
        s.store_id = data["store_id"]
    if "stats_window_days" in data:
        s.stats_window_days = int(data["stats_window_days"])
    if "use_custom_window" in data:
        s.use_custom_window = bool(data["use_custom_window"])
    if "notes" in data:
        s.notes = data["notes"]


@router.get("/product-settings")
async def list_product_settings(store_id: Optional[str] = None):
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(ProductSettingORM).order_by(ProductSettingORM.id)
        if store_id:
            stmt = stmt.where(ProductSettingORM.store_id == store_id)
        rows = (await session.execute(stmt)).scalars().all()
        pids = {r.product_id for r in rows}
        titles = {}
        if pids:
            titles = {p.product_id: p.product_title for p in (await session.execute(
                select(ProductORM).where(ProductORM.product_id.in_(pids))
            )).scalars().all()}
    return [_to_dict(r, titles.get(r.product_id)) for r in rows]


@router.put("/product-settings")
async def upsert_product_setting(body: ProductSettingIn):
    """按 body.product_id upsert（product_id 必填）"""
    if not body.product_id:
        raise HTTPException(400, "product_id 必填")
    async with eshop_pg_client_manager.session_factory() as session:
        s = await get_product_setting(session, body.product_id)
        if not s:
            s = ProductSettingORM(
                product_id=body.product_id,
                store_id=body.store_id,
                stats_window_days=body.stats_window_days or 30,
                use_custom_window=bool(body.use_custom_window),
                notes=body.notes,
            )
            if body.stats_start_date:
                from datetime import date
                s.stats_start_date = date.fromisoformat(body.stats_start_date)
            session.add(s)
        else:
            await _apply_body(session, s, body)
        await session.commit()
        await session.refresh(s)
    return _to_dict(s)


@router.get("/product-settings/{product_id}")
async def get_product_setting_route(product_id: str):
    async with eshop_pg_client_manager.session_factory() as session:
        s = await get_product_setting(session, product_id)
        if not s:
            raise HTTPException(404, f"product {product_id} 未配置统计跨度")
        title = (await session.execute(
            select(ProductORM.product_title).where(ProductORM.product_id == product_id)
        )).scalar_one_or_none()
    return _to_dict(s, title)


@router.put("/product-settings/{product_id}")
async def put_product_setting_route(product_id: str, body: ProductSettingIn):
    async with eshop_pg_client_manager.session_factory() as session:
        s = await get_product_setting(session, product_id)
        if not s:
            from datetime import date
            s = ProductSettingORM(
                product_id=product_id,
                store_id=body.store_id,
                stats_window_days=body.stats_window_days or 30,
                use_custom_window=bool(body.use_custom_window),
                notes=body.notes,
            )
            if body.stats_start_date:
                s.stats_start_date = date.fromisoformat(body.stats_start_date)
            session.add(s)
        else:
            await _apply_body(session, s, body)
        await session.commit()
        await session.refresh(s)
    return _to_dict(s)
