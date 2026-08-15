"""V2-M2 增量迁移：products 新表 + voices.star_rating + opportunities 退货率/曝光/类型列（幂等，可重复跑）

沿用 migrate_v2_m0/m1 的幂等风格：
- 新表 products：Base.metadata.create_all 只会建不存在的表
- voices/opportunities 新列：逐列 ALTER TABLE ADD COLUMN IF NOT EXISTS
- opportunities.return_rate_score 用 orders 真实数据回填（refunded/total 每商品）

用法：.venv/Scripts/python -m scripts.migrate_v2_m2
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncpg

from app.clients.pg_client import eshop_pg_client_manager
from app.conf.app_config import app_config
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


async def main():
    # 1) 新表（products）
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await eshop_pg_client_manager.close()

    cfg = app_config.db_eshop
    conn = await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database=cfg.database
    )
    try:
        # 2) voices 新列
        existing = {
            r["column_name"]
            for r in await conn.fetch(
                "SELECT column_name FROM information_schema.columns WHERE table_name='voices'"
            )
        }
        for name, typ in VOICE_NEW_COLUMNS:
            if name in existing:
                print(f"[migrate_v2_m2] voices.{name} 已存在，跳过")
                continue
            await conn.execute(f'ALTER TABLE voices ADD COLUMN {name} {typ}')
            print(f"[migrate_v2_m2] 已新增 voices.{name} {typ}")

        # 3) opportunities 新列
        existing_opp = {
            r["column_name"]
            for r in await conn.fetch(
                "SELECT column_name FROM information_schema.columns WHERE table_name='opportunities'"
            )
        }
        for name, typ in OPP_NEW_COLUMNS:
            if name in existing_opp:
                print(f"[migrate_v2_m2] opportunities.{name} 已存在，跳过")
                continue
            await conn.execute(f'ALTER TABLE opportunities ADD COLUMN {name} {typ}')
            print(f"[migrate_v2_m2] 已新增 opportunities.{name} {typ}")

        # 4) opportunities.return_rate_score 回填（orders 每商品退货率 0-1）
        if "return_rate_score" in existing_opp:
            print("[migrate_v2_m2] opportunities.return_rate_score 已有列，回填后校验")
        else:
            print("[migrate_v2_m2] opportunities.return_rate_score 新增，回填")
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

        # 4.1) opportunities.opportunity_type 回填（沿用主题分类：品质/售后/物流/体验/功能）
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

        # 5) 表清单核对
        rows = await conn.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
        )
        tables = [r["tablename"] for r in rows]
        missing = [t for t in NEW_TABLES if t not in tables]
        print(f"[migrate_v2_m2] 当前共 {len(tables)} 张表；本次新增表均存在={not missing}")
        if missing:
            print(f"[migrate_v2_m2] 警告：仍缺 {missing}")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
