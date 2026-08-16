"""商品页自动生成服务（V2-M2 F5）

数据导入后每商品自动出页：从 voices（原声/评价星级）与 orders（订单/退货/价格区间）
聚合常规字段 upsert 到 products 表。人工补充字段（specs/owner/notes）在冲突更新时保留。

image_url 防覆盖：订单 CSV 的「商品主图链接」可能是失效格式（img.alicdn.com/imgextra/
i<id>_<hash>.jpg 现返回 404 + 1x1 占位 GIF）。当聚合出的主图 URL 与 DB 现值不同时，
先做一次轻量 HEAD 探活：仅当新 URL 有效（200）才覆盖；失效则保留 DB 已有值。
探活结果按 URL 进程内缓存，避免每次请求重复探测。
"""

import asyncio
import ssl
import urllib.request

from sqlalchemy import case, cast, func, select, String
from sqlalchemy.dialects.postgresql import insert as _pg_insert
from sqlalchemy.dialects.sqlite import insert as _sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.conf.app_config import app_config
from app.models import OrderORM, ProductORM, VoiceORM

# 按方言选 upsert：PG 用 postgresql.insert，SQLite 用 sqlite.insert（接口一致）
_insert = (
    _pg_insert
    if (app_config.db_eshop.type or "sqlite").lower() != "sqlite"
    else _sqlite_insert
)

# 主图 URL 探活缓存：url -> bool（是否 200），避免每次 API 请求重复探测
_IMG_LIVE_CACHE: dict[str, bool] = {}
_IMG_UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/151.0 Safari/537.36",
}
_IMG_SSL_CTX = ssl.create_default_context()
_IMG_SSL_CTX.check_hostname = False
_IMG_SSL_CTX.verify_mode = ssl.CERT_NONE


def _image_url_is_live(url: str) -> bool:
    """轻量探活：HEAD 请求主图，200 视为有效，404/其它视为失效"""
    if url in _IMG_LIVE_CACHE:
        return _IMG_LIVE_CACHE[url]
    try:
        req = urllib.request.Request(url, headers=_IMG_UA, method="HEAD")
        with urllib.request.urlopen(req, timeout=8, context=_IMG_SSL_CTX) as r:
            live = r.status == 200
    except Exception:  # noqa: BLE001
        live = False
    _IMG_LIVE_CACHE[url] = live
    return live


async def _probe_image_urls(records: list[dict], existing: dict[str, str | None]) -> None:
    """探活并修正 records 里的 image_url：
    仅当订单侧 URL 与 DB 现值不同时探活；新 URL 失效则保留 DB 现值。
    """
    changed = [(rec, rec.get("image_url"), existing.get(rec["product_id"]))
               for rec in records
               if rec.get("image_url") and rec["image_url"] != existing.get(rec["product_id"])]
    if not changed:
        return
    await asyncio.gather(*[
        asyncio.to_thread(_image_url_is_live, new)
        for _, new, _ in changed
        if new not in _IMG_LIVE_CACHE
    ])
    for rec, new, old in changed:
        if not _image_url_is_live(new):
            rec["image_url"] = old  # 新 URL 失效，保留 DB 现值（可为 None）


def _json_safe(v):
    return v


async def ensure_products(session: AsyncSession) -> int:
    """聚合生成/更新 products 常规字段，返回本次 upsert 条数"""
    # voices 侧：商品基础信息 + 声量 + 原声日期跨度
    vrows = (await session.execute(
        select(
            VoiceORM.product_id,
            VoiceORM.store_id,
            func.max(VoiceORM.product_title).label("title"),
            func.max(VoiceORM.product_url).label("url"),
            func.count().label("voice_count"),
            func.min(VoiceORM.voice_date).label("v_min"),
            func.max(VoiceORM.voice_date).label("v_max"),
        )
        .where(VoiceORM.product_id.isnot(None))
        .group_by(VoiceORM.product_id, VoiceORM.store_id)
    )).all()
    vinfo: dict[str, dict] = {}
    for r in vrows:
        d = vinfo.setdefault(r[0], {})
        d["store_id"] = r[1] or d.get("store_id")
        d["title"] = r[2] or d.get("title")
        d["url"] = r[3] or d.get("url")
        d["voice_count"] = r[4]
        d["v_min"] = r[5]
        d["v_max"] = r[6]

    # 评价星级 → 好评率（只统计有 star_rating 的评价类原声）
    # 用条件聚合替代 PG 的 FILTER 子句（SQLite 不支持 func.count().filter）
    srows = (await session.execute(
        select(
            VoiceORM.product_id,
            func.count(case((VoiceORM.star_rating.isnot(None), 1))).label("rated"),
            func.count(case((VoiceORM.star_rating >= 4, 1))).label("good"),
        )
        .where(VoiceORM.product_id.isnot(None))
        .group_by(VoiceORM.product_id)
    )).all()
    star_info = {r[0]: (r[1], r[2]) for r in srows}

    # orders 侧：销量/价格区间/退货率/订单日期跨度/主图链接
    orows = (await session.execute(
        select(
            OrderORM.product_id,
            OrderORM.store_id,
            func.min(OrderORM.unit_price).label("p_min"),
            func.max(OrderORM.unit_price).label("p_max"),
            func.count().label("order_count"),
            func.count(case((OrderORM.refund_status == "refunded", 1))).label("refunded"),
            func.min(OrderORM.order_date).label("o_min"),
            func.max(OrderORM.order_date).label("o_max"),
            func.max(
                # 主图链接：PG 用 raw_json->>'商品主图链接'；SQLite 用 json_extract
                # 注意 cast(String)：raw_json 是 JSON 列，json_extract/->> 结果继承 JSON 类型，
                # 会让 SQLAlchemy 对普通字符串做 json.loads 而失败。
                cast(case(
                    ((app_config.db_eshop.type or "sqlite").lower() == "sqlite",
                     func.json_extract(OrderORM.raw_json, "$.商品主图链接")),
                    else_=OrderORM.raw_json.op("->>")("商品主图链接"),
                ), String)
            ).label("image_url"),
        )
        .where(OrderORM.product_id.isnot(None))
        .group_by(OrderORM.product_id, OrderORM.store_id)
    )).all()
    oinfo: dict[str, dict] = {}
    for r in orows:
        d = oinfo.setdefault(r[0], {})
        d["store_id"] = r[1] or d.get("store_id")
        d["p_min"] = r[2]
        d["p_max"] = r[3]
        d["order_count"] = r[4]
        d["refunded"] = r[5]
        d["o_min"] = r[6]
        d["o_max"] = r[7]
        d["image_url"] = r[8] or d.get("image_url")

    pids = set(vinfo) | set(oinfo)
    records = []
    for pid in pids:
        v = vinfo.get(pid, {})
        o = oinfo.get(pid, {})
        rated, good = star_info.get(pid, (0, 0))
        return_rate = round((o.get("refunded") or 0) / o.get("order_count") * 100, 2) if o.get("order_count") else None
        good_rate = round(good / rated * 100, 2) if rated else None
        order_count = o.get("order_count") or 0
        # 统计跨度：voices.voice_date(datetime) 与 orders.order_date(date) 统一到 date 再取 min/max
        _dates = [d for d in (o.get("o_min"), o.get("o_max"), v.get("v_min"), v.get("v_max")) if d]
        _days = [d.date() if hasattr(d, "date") else d for d in _dates]
        stats_start = min(_days) if _days else None
        stats_end = max(_days) if _days else None
        records.append({
            "product_id": pid,
            "store_id": v.get("store_id") or o.get("store_id"),
            "product_title": v.get("title"),
            "product_url": v.get("url"),
            "image_url": o.get("image_url"),
            "price_min": o.get("p_min"),
            "price_max": o.get("p_max"),
            "sales_count": order_count,
            "good_review_rate": good_rate,
            "return_rate": return_rate,
            "stats_start": stats_start,
            "stats_end": stats_end,
        })

    if not records:
        return 0
    # 探活防覆盖：orders 侧主图失效时保留 DB 现值
    existing_rows = (await session.execute(
        select(ProductORM.product_id, ProductORM.image_url)
        .where(ProductORM.product_id.in_([r["product_id"] for r in records]))
    )).all()
    existing = {r[0]: r[1] for r in existing_rows}
    await _probe_image_urls(records, existing)

    stmt = _insert(ProductORM).values(records)
    stmt = stmt.on_conflict_do_update(
        index_elements=["product_id"],
        set_={
            "store_id": stmt.excluded.store_id,
            "product_title": stmt.excluded.product_title,
            "product_url": stmt.excluded.product_url,
            "image_url": stmt.excluded.image_url,
            "price_min": stmt.excluded.price_min,
            "price_max": stmt.excluded.price_max,
            "sales_count": stmt.excluded.sales_count,
            "good_review_rate": stmt.excluded.good_review_rate,
            "return_rate": stmt.excluded.return_rate,
            "stats_start": stmt.excluded.stats_start,
            "stats_end": stmt.excluded.stats_end,
        },
    )
    result = await session.execute(stmt)
    return int(result.rowcount or 0)
