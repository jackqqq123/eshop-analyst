"""数据导入服务（V2-M1 F3）：评论/订单两类数据的读取、字段校验、去重入库

- 评论数据：走现有清洗/去重管线（clean_content/dedup_key）写 voices + sources
- 订单数据：行级字段校验（必填/格式/枚举/日期）→ 写 orders + sources
- 店铺归并：两类数据都按原始 shop_name 精确归并写 store_id（见 app/services/store_merge.py）
"""

import io
import math
import re
from datetime import datetime

import pandas as pd
from sqlalchemy.dialects.postgresql import insert as _pg_insert
from sqlalchemy.dialects.sqlite import insert as _sqlite_insert

from app.conf.app_config import app_config
from app.models import OrderORM, SourceORM, VoiceORM
from app.services.ingestion.base import parse_date
from app.services.ingestion.cleaning import clean_content, dedup_key
from app.services.store_merge import resolve_store

# 导入 upsert 按数据库方言选择：
# - PostgreSQL：原生 INSERT ... ON CONFLICT DO NOTHING/UPDATE
# - SQLite：等价的 INSERT OR IGNORE / ON CONFLICT DO UPDATE（依赖 unique 约束，见模型）
_insert = (
    _pg_insert
    if (app_config.db_eshop.type or "sqlite").lower() != "sqlite"
    else _sqlite_insert
)


def _json_safe(v):
    """pandas 的 NaN/NaT/Inf 无法写入 JSON 列，统一转 None"""
    if v is None:
        return None
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if isinstance(v, pd.Timestamp):
        return None if pd.isna(v) else v.isoformat()
    if v is pd.NaT:
        return None
    if isinstance(v, dict):
        return {k: _json_safe(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_json_safe(x) for x in v]
    return v

# ---------- 退款状态枚举映射（淘宝导出原文 → 标准枚举） ----------
REFUND_MAP = {
    "未退款": "none",
    "退款中": "pending",
    "退款成功": "refunded",
}

# ---------- 模板定义 ----------
# 订单淘宝模板（真实 19 列导出）
ORDER_TAOBAO_TEMPLATE = {
    "template_key": "order_taobao",
    "platform": "淘宝",
    "content_type": "order",
    "name": "淘宝订单导出（19 列）",
    "column_map": {
        "下单日期": "order_date",
        "下单日期时间": "order_datetime",
        "订单编号": "order_no",
        "子订单编号": "sub_order_no",
        "店铺名称": "shop_name",
        "商品名称": "product_title",
        "快照商品名称": "product_title_snap",
        "商品颜色分类名称": "sku_name",
        "商品主图链接": "image_url",
        "商品链接": "product_url",
        "商品交易快照链接": "trade_snap_url",
        "单价": "unit_price",
        "数量": "quantity",
        "商品退款状态": "refund_status",
        "订单实付款": "total_amount",
        "订单交易状态": "order_status",
        "订单详情链接": "order_detail_url",
        "快递物流公司": "logistics_company",
        "快递物流单号": "logistics_no",
    },
}

# 评论模板（沿用 M2 import_templates / 现有 csv_reader 映射）
COMMENT_TEMPLATES = {
    "comment_taobao": {
        "template_key": "comment_taobao",
        "platform": "淘宝",
        "content_type": "review",
        "name": "淘宝/天猫评论与咨询原声",
        "channel_default": "天猫",
        "voice_type_default": "评价",
        "column_map": {
            "渠道": "channel",
            "原声情感": "emotion_raw",
            "原声类型": "voice_type",
            "原声日期": "voice_date",
            "原声内容": "content",
            "店铺名称": "shop_name",
            "商品id": "product_id",
            "商品标题": "product_title",
            "商品链接": "product_url",
            "原声id": "external_id",
            "评分": "star_rating",
        },
    },
    "comment_qianniu": {
        "template_key": "comment_qianniu",
        "platform": "千牛",
        "content_type": "review",
        "name": "千牛评价导出",
        "channel_default": "千牛",
        "voice_type_default": "评价",
        "column_map": {
            "评价内容": "content",
            "评价时间": "voice_date",
            "商品信息": "product_title",
            "评价id": "external_id",
            "订单号": "order_no",
            "店铺名称": "shop_name",
            "评分": "star_rating",
        },
    },
    "comment_jd": {
        "template_key": "comment_jd",
        "platform": "京东",
        "content_type": "review",
        "name": "京东评价导出",
        "channel_default": "京东",
        "voice_type_default": "评价",
        "column_map": {
            "评价内容": "content",
            "评价时间": "voice_date",
            "商品名称": "product_title",
            "评价id": "external_id",
            "订单号": "order_no",
            "店铺名称": "shop_name",
            "评分": "star_rating",
        },
    },
}

PRESET_TEMPLATES = [ORDER_TAOBAO_TEMPLATE, *COMMENT_TEMPLATES.values()]


def parse_product_id(url: str | None) -> str | None:
    """从 商品链接 item.htm?id=<id> 解析 product_id"""
    if not url:
        return None
    m = re.search(r"id=(\d+)", url)
    return m.group(1) if m else None


def parse_order_date(s: str | None):
    """解析 下单日期，返回 date 或 None（无法解析返回 None）"""
    if not s:
        return None
    s = str(s).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def parse_star_rating(s: str | None) -> int | None:
    """解析评价星级 1-5（V2-M2 F6）；无法解析/越界返回 None（咨询/问大家等非评价类保持 NULL）"""
    if s is None:
        return None
    try:
        v = int(float(str(s).strip()))
    except (ValueError, TypeError):
        return None
    return v if 1 <= v <= 5 else None


def read_table(file_bytes: bytes, filename: str) -> pd.DataFrame:
    """读取 CSV/Excel 到 DataFrame（处理 BOM/多余尾列）"""
    name = (filename or "").lower()
    if name.endswith((".xlsx", ".xls")):
        df = pd.read_excel(io.BytesIO(file_bytes))
    else:
        df = pd.read_csv(io.BytesIO(file_bytes), encoding="utf-8-sig")
    df = df.loc[:, ~df.columns.astype(str).str.startswith("Unnamed")]
    return df


def _col(df: pd.DataFrame, key: str, column_map: dict):
    """按 column_map 取标准字段对应的源列值，找不到返回 None"""
    for src, std in column_map.items():
        if std == key:
            if src in df.columns:
                v = df[src].iloc[0]
                if pd.isna(v):
                    return None
                return str(v).strip() or None
            return None
    return None


# ---------- 订单导入 ----------

def validate_order_row(row: dict, line_no: int) -> tuple[dict | None, list[dict]]:
    """校验一行订单，返回 (清洗后的记录 or None, 行级错误清单)

    标志性字段硬校验（任一不过整行拒收）：
    - 商品链接：必须能解析出 product_id（item.htm?id=）
    - 下单日期：必填 + 格式 YYYY-MM-DD
    - 商品退款状态：枚举 未退款/退款中/退款成功
    - 数量 / 单价 / 订单实付款：有值则必须是合法数值，否则整行拒收
    （用户决定 B：数量/单价/实付款解析失败 → 「订单第N行异常，不做入库处理」）

    软校验（缺失不拒收，按空值入库）：
    - 订单编号 / 子订单编号：可缺失（子订单编号 NULL 时不去重冲突）
    """
    errors: list[dict] = []

    def err(field, reason):
        errors.append({"row": line_no, "field": field, "reason": reason})

    def sget(key):
        v = row.get(key)
        if pd.isna(v):
            return ""
        return str(v).strip()

    order_no = sget("订单编号")
    sub_no = sget("子订单编号")
    product_url = sget("商品链接")
    date_raw = sget("下单日期")
    refund_raw = sget("商品退款状态")
    qty_raw = sget("数量")
    price_raw = sget("单价")
    amount_raw = sget("订单实付款")

    product_id = parse_product_id(product_url)
    if not product_id:
        err("商品链接", "无法解析 product_id（需含 item.htm?id=）")

    order_date = None
    if not date_raw:
        err("下单日期", "必填")
    else:
        order_date = parse_order_date(date_raw)
        if order_date is None:
            err("下单日期", f"日期格式应为 YYYY-MM-DD，收到: {date_raw}")

    refund_status = None
    if refund_raw:
        refund_status = REFUND_MAP.get(refund_raw)
        if refund_status is None:
            err("商品退款状态", f"枚举应为 未退款/退款中/退款成功，收到: {refund_raw}")

    quantity = None
    if qty_raw:
        try:
            quantity = int(float(qty_raw))
        except ValueError:
            err("数量", "应为整数")

    unit_price = None
    if price_raw:
        try:
            unit_price = float(price_raw)
        except ValueError:
            err("单价", "应为数值")

    total_amount = None
    if amount_raw:
        try:
            total_amount = float(amount_raw)
        except ValueError:
            err("订单实付款", "应为数值")

    if errors:
        # 数值/枚举类格式错误属于「订单异常」：整行拒收并给出统一提示（用户决定 B）
        fmt_errors = [e for e in errors if e["field"] in ("数量", "单价", "订单实付款", "商品退款状态")]
        if fmt_errors:
            errors = [
                {"row": line_no, "field": "整行",
                 "reason": "订单异常，不做入库处理：" + "；".join(f"{e['field']}{e['reason']}" for e in errors)}
            ]
        return None, errors

    return {
        "order_no": order_no or None,
        "sub_order_no": sub_no or None,
        "channel": "淘宝",
        "shop_name": sget("店铺名称") or None,
        "product_id": product_id,
        "product_title": sget("商品名称") or None,
        "sku_name": sget("商品颜色分类名称") or None,
        "order_date": order_date,
        "quantity": quantity if quantity is not None else 1,
        "unit_price": unit_price,
        "total_amount": total_amount,
        "refund_status": refund_status or "none",
        "order_status": sget("订单交易状态") or None,
        "raw_json": _json_safe({k: v for k, v in row.items()}),
    }, errors


async def import_orders(session, df: pd.DataFrame, batch_id: str, source_key: str, source_name: str) -> dict:
    """订单导入：行级校验 → 写 orders + sources，返回批次统计（sub_order_no 冲突自动跳过）"""
    stats = {"raw": 0, "valid": 0, "error": 0, "errors": [], "inserted": 0, "duplicates": 0}
    records = []
    for i, row in df.iterrows():
        line_no = int(i) + 2  # 1-based，含表头
        stats["raw"] += 1
        rec, errs = validate_order_row(row, line_no)
        if errs:
            stats["error"] += 1
            stats["errors"].extend(errs)
            continue
        stats["valid"] += 1
        records.append(rec)

    order_dicts = []
    for rec in records:
        store = await resolve_store(session, rec.pop("shop_name", None), platform="tmall")
        order_dicts.append({
            "order_no": rec["order_no"],
            "sub_order_no": rec["sub_order_no"],
            "channel": rec["channel"],
            "store_id": store.store_id if store else None,
            "product_id": rec["product_id"],
            "product_title": rec["product_title"],
            "sku_name": rec["sku_name"],
            "order_date": rec["order_date"],
            "quantity": rec["quantity"],
            "unit_price": rec["unit_price"],
            "total_amount": rec["total_amount"],
            "refund_status": rec["refund_status"],
            "order_status": rec["order_status"],
            "batch_id": batch_id,
            "source_key": source_key,
            "raw_json": rec["raw_json"],
        })

    if order_dicts:
        result = await session.execute(
            _insert(OrderORM).values(order_dicts).on_conflict_do_nothing(index_elements=["sub_order_no"])
        )
        stats["inserted"] = int(result.rowcount or 0)
        stats["duplicates"] = len(order_dicts) - stats["inserted"]

    # sources 批次记录（同 source_key 幂等更新）
    await session.execute(
        _insert(SourceORM)
        .values(
            source_key=source_key,
            source_type="order",
            display_name=source_name,
            batch_id=batch_id,
            row_count=stats["raw"],
            status="imported",
        )
        .on_conflict_do_update(
            index_elements=["source_key"],
            set_={
                "batch_id": batch_id,
                "display_name": source_name,
                "row_count": stats["raw"],
                "status": "imported",
            },
        )
    )
    return stats


# ---------- 评论导入 ----------

async def import_comments(session, df: pd.DataFrame, batch_id: str, source_key: str, source_name: str,
                          column_map: dict, channel_default: str | None = None,
                          voice_type_default: str | None = None) -> dict:
    """评论导入：column_map 映射 → 清洗去重 → 写 voices + sources

    口径对照 load_voice_data：raw 原始行 / dedup 去重行（文件内+跨文件已存在）/ kept 入库行
    """
    stats = {"raw": 0, "dedup": 0, "kept": 0, "errors": []}
    seen: dict[str, dict] = {}
    for i, row in df.iterrows():
        line_no = int(i) + 2
        stats["raw"] += 1
        rec = {}
        for src, std in column_map.items():
            if src in row.index:
                v = row[src]
                if pd.isna(v):
                    rec[std] = None
                else:
                    rec[std] = str(v).strip() or None
        content = rec.get("content") or ""
        if not content:
            stats["errors"].append({"row": line_no, "field": "原声内容", "reason": "必填"})
            continue
        if not rec.get("voice_date"):
            stats["errors"].append({"row": line_no, "field": "原声日期", "reason": "必填"})
            continue
        voice_date = parse_date(rec.get("voice_date"))
        if voice_date is None:
            stats["errors"].append({"row": line_no, "field": "原声日期",
                                    "reason": f"日期格式应为 YYYY-MM-DD [HH:MM:SS]，收到: {rec.get('voice_date')}"})
            continue

        cl = clean_content(content)
        key = dedup_key(content)
        emotion_final = cl.emotion_rule
        record = {
            "external_id": rec.get("external_id"),
            "source_key": source_key,
            "batch_id": batch_id,
            "channel": rec.get("channel") or channel_default,
            "emotion_raw": rec.get("emotion_raw"),
            "emotion_rule": cl.emotion_rule,
            "emotion_llm": None,
            "emotion_final": emotion_final,
            "is_complaint": emotion_final == "negative",
            "voice_type": rec.get("voice_type") or voice_type_default,
            "voice_date": voice_date,
            "star_rating": parse_star_rating(rec.get("star_rating")),
            "content": content,
            "content_clean": cl.content_clean,
            "sentences": cl.sentences,
            "shop_name": rec.get("shop_name"),
            "order_no": rec.get("order_no"),
            "product_id": rec.get("product_id"),
            "product_title": rec.get("product_title"),
            "product_url": rec.get("product_url"),
            "dedup_key": key,
            "raw_json": _json_safe({k: v for k, v in row.items()}),
        }
        # 去重：同 key 保留更严重情感
        severity = {"negative": 0, "neutral": 1, "positive": 2}.get(emotion_final, 1)
        best = seen.get(key)
        if best is None or severity < best[0]:
            seen[key] = (severity, record)

    kept_records = [r for _, r in seen.values()]
    voice_dicts = []
    for rec in kept_records:
        shop = rec.pop("shop_name", None)
        store = await resolve_store(session, shop, platform="tmall")
        rec["store_id"] = store.store_id if store else None
        voice_dicts.append(rec)

    kept = 0
    if voice_dicts:
        result = await session.execute(
            _insert(VoiceORM).values(voice_dicts).on_conflict_do_nothing(index_elements=["dedup_key"])
        )
        kept = int(result.rowcount or 0)

    stats["kept"] = kept
    stats["dedup"] = stats["raw"] - kept

    # sources 批次记录（同 source_key 幂等更新）
    await session.execute(
        _insert(SourceORM)
        .values(
            source_key=source_key,
            source_type="comment",
            display_name=source_name,
            batch_id=batch_id,
            row_count=stats["raw"],
            status="imported",
        )
        .on_conflict_do_update(
            index_elements=["source_key"],
            set_={
                "batch_id": batch_id,
                "display_name": source_name,
                "row_count": stats["raw"],
                "status": "imported",
            },
        )
    )
    return stats
