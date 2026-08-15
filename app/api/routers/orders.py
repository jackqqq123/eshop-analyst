"""orders 路由：订单统计（V2-M1 F3，退货率聚合）"""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Query
from sqlalchemy import case, func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import OrderORM

router = APIRouter(prefix="/api", tags=["orders"])


@router.get("/orders/stats")
async def order_stats(
    store_id: Optional[str] = None,
    product_id: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
    group_by: str = Query("store", pattern="^(store|product|day)$"),
):
    """订单量/退货量/退货率聚合：按 store / product / day 分组，可选时间窗"""
    async with eshop_pg_client_manager.session_factory() as session:
        where = []
        if store_id:
            where.append(OrderORM.store_id == store_id)
        if product_id:
            where.append(OrderORM.product_id == product_id)
        if start:
            where.append(OrderORM.order_date >= date.fromisoformat(start))
        if end:
            where.append(OrderORM.order_date <= date.fromisoformat(end))

        total = (await session.execute(
            select(func.count()).select_from(OrderORM).where(*where)
        )).scalar() or 0
        refunded = (await session.execute(
            select(func.count()).select_from(OrderORM).where(
                *where, OrderORM.refund_status == "refunded"
            )
        )).scalar() or 0
        pending = (await session.execute(
            select(func.count()).select_from(OrderORM).where(
                *where, OrderORM.refund_status == "pending"
            )
        )).scalar() or 0

        if group_by == "day":
            key_col = func.date(OrderORM.order_date)
            key_name = "order_date"
        elif group_by == "product":
            key_col = OrderORM.product_id
            key_name = "product_id"
        else:
            key_col = OrderORM.store_id
            key_name = "store_id"

        base = select(key_col, func.count(), func.sum(case((OrderORM.refund_status == "refunded", 1), else_=0)))
        if where:
            base = base.where(*where)
        rows = (await session.execute(
            base.group_by(key_col).order_by(func.count().desc())
        )).all()
        groups = [
            {
                key_name: r[0],
                "order_count": r[1],
                "refund_count": r[2] or 0,
                "return_rate": round((r[2] or 0) / r[1] * 100, 2) if r[1] else None,
            }
            for r in rows
        ]

    return {
        "total_orders": total,
        "refunded_orders": refunded,
        "pending_refunds": pending,
        "return_rate": round(refunded / total * 100, 2) if total else None,
        "return_rate_with_pending": round((refunded + pending) / total * 100, 2) if total else None,
        "group_by": group_by,
        "groups": groups,
    }
