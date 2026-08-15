"""SKU×主题 退货归因聚合（V2-M5 新报表）

两条独立 GROUP BY，在 Python 内存按 product_id 组装，不做跨表 join：
- orders 按 (product_id, sku_name) 聚合退货率（SKU 粒度，真实）
- topic_memberships ⋈ voices 按 (topic_id, product_id) 聚合主题声量（商品粒度，真实）

口径说明：原声（voices）无颜色字段，SKU 级主题声量不可观测；本接口刻意把
topic_voices 放在 product 层而非 sku 层，从数据结构上杜绝「颜色级声量」错觉。
"""

from collections import defaultdict
from datetime import date
from typing import Optional

from fastapi import APIRouter, Query
from sqlalchemy import case, func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import OrderORM, TopicMembershipORM, TopicORM, VoiceORM
from app.services.store_scope import product_topic_ids, store_topic_ids
from app.services.window import data_reference_date, dt_end, dt_start, resolve_window

router = APIRouter(prefix="/api", tags=["sku-topic"])


def _pct(num: int, den: int) -> float | None:
    return round(num / den * 100, 2) if den else None


@router.get("/sku-topic/attribution")
async def sku_topic_attribution(
    store_id: Optional[str] = None,
    product_id: Optional[str] = None,
    window: Optional[str] = Query(None, pattern="^(1m|7d|custom)$"),
    start: Optional[str] = None,
    end: Optional[str] = None,
):
    async with eshop_pg_client_manager.session_factory() as session:
        ref = await data_reference_date(session)
        w = resolve_window(window, start, end, ref)

        # ---- 主题 scope 收敛（与 /topics 一致：店铺×商品 交集）----
        topic_ids: set[int] | None = None
        if store_id:
            ids = await store_topic_ids(session, store_id)
            topic_ids = set(ids)
        if product_id:
            ids = await product_topic_ids(session, product_id)
            topic_ids = set(ids) if topic_ids is None else (topic_ids & set(ids))

        # ---- Query A：订单按 (product_id, sku_name) 聚合（退货率分子分母，全部真实）----
        astmt = select(
            OrderORM.product_id,
            OrderORM.sku_name,
            func.count(),
            func.sum(case((OrderORM.refund_status == "refunded", 1), else_=0)),
            func.sum(case((OrderORM.refund_status == "pending", 1), else_=0)),
        ).where(
            OrderORM.product_id.isnot(None),
            OrderORM.sku_name.isnot(None),
        )
        aconds = []
        if store_id:
            aconds.append(OrderORM.store_id == store_id)
        if product_id:
            aconds.append(OrderORM.product_id == product_id)
        if w:
            aconds += [OrderORM.order_date >= w[0], OrderORM.order_date <= w[1]]
        if aconds:
            astmt = astmt.where(*aconds)
        arows = (await session.execute(
            astmt.group_by(OrderORM.product_id, OrderORM.sku_name)
        )).all()

        # ---- Query B：主题声量按 (topic_id, product_id) 聚合（membership ⋈ voices）----
        bstmt = select(
            TopicMembershipORM.topic_id,
            VoiceORM.product_id,
            func.count(),
        ).join(VoiceORM, VoiceORM.id == TopicMembershipORM.voice_id)
        bconds = []
        if store_id:
            bconds.append(VoiceORM.store_id == store_id)
        if product_id:
            bconds.append(VoiceORM.product_id == product_id)
        if w:
            bconds += [VoiceORM.voice_date >= dt_start(w[0]), VoiceORM.voice_date <= dt_end(w[1])]
        if topic_ids is not None:
            bconds.append(TopicMembershipORM.topic_id.in_(topic_ids))
        if bconds:
            bstmt = bstmt.where(*bconds)
        brows = (await session.execute(
            bstmt.group_by(TopicMembershipORM.topic_id, VoiceORM.product_id)
        )).all()

        # ---- 商品清单：orders 商品 ∪ Query B 商品，保序 order_total desc ----
        order_stats: dict[str, dict] = {}   # product_id -> {orders, refunded, pending}
        sku_stats: dict[str, list] = {}     # product_id -> [{sku_name, ...}]
        for pid, sku, n, refunded, pending in arows:
            s = order_stats.setdefault(pid, {"orders": 0, "refunded": 0, "pending": 0})
            s["orders"] += n
            s["refunded"] += int(refunded or 0)
            s["pending"] += int(pending or 0)
            sku_stats.setdefault(pid, []).append({
                "sku_name": sku,
                "order_count": n,
                "refunded": int(refunded or 0),
                "pending": int(pending or 0),
            })

        topic_voice_by_prod: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
        membership_total = 0
        for tid, pid, n in brows:
            if pid:
                topic_voice_by_prod[pid][tid] += n
                membership_total += n

        # 主题列表：库中主题按声量排序，窗口/scope 内有 membership 才展示
        trows = (await session.execute(
            select(TopicORM).order_by(TopicORM.voice_count.desc())
        )).scalars().all()
        topics = []
        for t in trows:
            if topic_ids is not None and t.id not in topic_ids:
                continue
            # 窗口内该主题是否有任何 membership
            has = any(tid == t.id for per_prod in topic_voice_by_prod.values() for tid in per_prod)
            if w and not has:
                continue
            topics.append({
                "id": t.id,
                "name": t.name,
                "category": t.taxonomy_category,
                "voice_count": t.voice_count,
                "product_dist": t.product_dist or {},
            })

        # ---- 商品标题（orders 优先，补充 voices 仅有商品）----
        titles: dict[str, str] = {}
        pid_set = set(order_stats) | set(topic_voice_by_prod)
        if pid_set:
            tstmt = select(OrderORM.product_id, func.max(OrderORM.product_title)).where(
                OrderORM.product_id.in_(pid_set)
            ).group_by(OrderORM.product_id)
            for pid, title in (await session.execute(tstmt)).all():
                titles[pid] = title or ""
        if pid_set:
            vstmt = select(VoiceORM.product_id, func.max(VoiceORM.product_title)).where(
                VoiceORM.product_id.in_(pid_set)
            ).group_by(VoiceORM.product_id)
            for pid, title in (await session.execute(vstmt)).all():
                titles.setdefault(pid, title or "")

        products = []
        for pid in pid_set:
            os_ = order_stats.get(pid, {"orders": 0, "refunded": 0, "pending": 0})
            voice_count = sum(topic_voice_by_prod.get(pid, {}).values())
            skus = [
                {
                    "sku_name": s["sku_name"],
                    "order_count": s["order_count"],
                    "refunded": s["refunded"],
                    "pending": s["pending"],
                    "return_rate": _pct(s["refunded"], s["order_count"]),
                    "return_rate_with_pending": _pct(s["refunded"] + s["pending"], s["order_count"]),
                }
                for s in sku_stats.get(pid, [])
            ]
            products.append({
                "product_id": pid,
                "product_title": titles.get(pid, ""),
                "order_total": os_["orders"],
                "refunded": os_["refunded"],
                "pending": os_["pending"],
                "return_rate": _pct(os_["refunded"], os_["orders"]),
                "return_rate_with_pending": _pct(os_["refunded"] + os_["pending"], os_["orders"]),
                "voice_count": voice_count,
                "topic_voices": {str(tid): n for tid, n in topic_voice_by_prod.get(pid, {}).items()},
                "skus": skus,
            })
        products.sort(key=lambda p: -p["order_total"])

        # ---- 整体统计（同一窗口/scope）----
        order_total = sum(p["order_total"] for p in products)
        refunded_total = sum(p["refunded"] for p in products)
        pending_total = sum(p["pending"] for p in products)
        voice_total = 0
        complaint_count = 0
        vstmt = select(func.count(), func.sum(case((VoiceORM.is_complaint, 1), else_=0))).select_from(VoiceORM)
        vconds = []
        if store_id:
            vconds.append(VoiceORM.store_id == store_id)
        if product_id:
            vconds.append(VoiceORM.product_id == product_id)
        if w:
            vconds += [VoiceORM.voice_date >= dt_start(w[0]), VoiceORM.voice_date <= dt_end(w[1])]
        if vconds:
            vstmt = vstmt.where(*vconds)
        vrow = (await session.execute(vstmt)).one()
        voice_total = vrow[0] or 0
        complaint_count = int(vrow[1] or 0)

        overall = {
            "order_total": order_total,
            "refunded": refunded_total,
            "pending": pending_total,
            "return_rate": _pct(refunded_total, order_total),
            "return_rate_with_pending": _pct(refunded_total + pending_total, order_total),
            "voice_total": voice_total,
            "complaint_count": complaint_count,
            "membership_total": membership_total,
            "sku_with_orders": sum(len(p["skus"]) for p in products),
        }

    return {
        "window": {
            "key": window or "all",
            "start": w[0].isoformat() if w else None,
            "end": w[1].isoformat() if w else None,
        },
        "overall": overall,
        "topics": topics,
        "products": products,
    }
