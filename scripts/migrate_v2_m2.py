"""V2-M2 增量迁移：products 新表 + voices.star_rating + opportunities 退货率/曝光/类型列（幂等，可重复跑）

沿用 migrate_v2_m0/m1 的幂等风格：
- 新表 products：Base.metadata.create_all 只会建不存在的表
- voices/opportunities 新列：逐列 ALTER TABLE ADD COLUMN（方言工具幂等）
- opportunities.return_rate_score / opportunity_type 回填（UPDATE ... FROM / FILTER）
  —— PostgreSQL 专用；SQLite 跳过并提示（可在应用层重算）

用法：.venv/Scripts/python -m scripts.migrate_v2_m2
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.clients.pg_client import eshop_pg_client_manager
from app.db import dialect
from app.models import Base

# 本次迁移新增的表（create_all 幂等）
NEW_TABLES = ["products"]

# voices 新增列
VOICE_NEW_COLUMNS = [
    ("star_rating", "INTEGER"),
]

# opportunities 新增列（F7：退货率因子 / 曝光度 / 机会类型）
OPP_NEW_COLUMNS = [
    ("return_rate_score", "NUMERIC(4,3)"),
    ("exposure_score", "NUMERIC(4,3)"),
    ("opportunity_type", "VARCHAR(32)"),
]


async def _add_columns(conn, table: str, columns: list[tuple[str, str]], tag: str):
    added = 0
    for name, typ in columns:
        if await dialect.add_column_if_not_exists(conn, table, name, typ):
            print(f"[migrate_v2_m2] {table}.{name} 已新增 {typ}")
            added += 1
    if added == 0:
        print(f"[migrate_v2_m2] {table} 新列均已存在，跳过")


async def _pg_backfill(conn):
    """PostgreSQL：opportunities 退货率/机会类型回填"""
    await conn.execute(
        """
        UPDATE opportunities o
        SET return_rate_score = sub.rate
        FROM (
            SELECT product_id,
                   round(count(*) FILTER (WHERE refund_status='refunded')::numeric
                         / NULLIF(count(*), 0), 3) AS rate
            FROM orders
            WHERE product_id IS NOT NULL
            GROUP BY product_id
        ) sub
        WHERE o.product_id = sub.product_id
        """
    )
    backfilled = await conn.fetchval(
        "SELECT count(*) FROM opportunities WHERE return_rate_score IS NOT NULL"
    )
    print(f"[migrate_v2_m2] opportunities.return_rate_score 已回填 {backfilled} 条")

    await conn.execute(
        """
        UPDATE opportunities o
        SET opportunity_type = t.taxonomy_category
        FROM topics t
        WHERE o.topic_id = t.id AND o.opportunity_type IS NULL
        """
    )
    typed = await conn.fetchval(
        "SELECT count(*) FROM opportunities WHERE opportunity_type IS NOT NULL"
    )
    print(f"[migrate_v2_m2] opportunities.opportunity_type 已回填 {typed} 条")


async def main():
    # 1) 新表（products）
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await eshop_pg_client_manager.close()

    conn = await dialect.connect()
    try:
        # 2) voices 新列
        await _add_columns(conn, "voices", VOICE_NEW_COLUMNS, "voices")
        # 3) opportunities 新列
        await _add_columns(conn, "opportunities", OPP_NEW_COLUMNS, "opportunities")

        # 4) 回填（仅 PG；SQLite 依赖 unique/应用层重算）
        if dialect.is_sqlite():
            print("[migrate_v2_m2] SQLite：退货率/机会类型回填依赖 PG UPDATE...FROM，跳过（应用层/接口重算）")
        else:
            await _pg_backfill(conn)

        # 5) 表清单核对
        tables = await dialect.list_tables(conn)
        missing = [t for t in NEW_TABLES if t not in tables]
        print(f"[migrate_v2_m2] 当前共 {len(tables)} 张表；本次新增表均存在={not missing}")
        if missing:
            print(f"[migrate_v2_m2] 警告：仍缺 {missing}")
    finally:
        await dialect.close(conn)


if __name__ == "__main__":
    asyncio.run(main())
