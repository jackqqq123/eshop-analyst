"""V2-M4 增量迁移：suggestions 优先级/OA 列 + integrations_logs / product_settings 新表（幂等，可重复跑）

沿用 migrate_v2_m0/m1/m2/m3 的幂等风格：
- 新表 integrations_logs / product_settings：Base.metadata.create_all 只会建不存在的表
- suggestions 新列：逐列 ALTER TABLE ADD COLUMN IF NOT EXISTS

用法：.venv/Scripts/python -m scripts.migrate_v2_m4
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
NEW_TABLES = ["integrations_logs", "product_settings"]

# suggestions 新增列（F11 优先级 + F12 OA）
SUGGESTION_NEW_COLUMNS = [
    ("priority_score", "NUMERIC(6,2)"),
    ("priority_basis", "JSONB"),
    ("oa_ticket_no", "VARCHAR(64)"),
    ("pushed_at", "TIMESTAMPTZ"),
]


async def main():
    # 1) 新表（integrations_logs / product_settings）
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await eshop_pg_client_manager.close()

    cfg = app_config.db_eshop
    conn = await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database=cfg.database
    )
    try:
        # 2) suggestions 新列
        existing = {
            r["column_name"]
            for r in await conn.fetch(
                "SELECT column_name FROM information_schema.columns WHERE table_name='suggestions'"
            )
        }
        for name, typ in SUGGESTION_NEW_COLUMNS:
            if name in existing:
                print(f"[migrate_v2_m4] suggestions.{name} 已存在，跳过")
                continue
            await conn.execute(f"ALTER TABLE suggestions ADD COLUMN {name} {typ}")
            print(f"[migrate_v2_m4] 已新增 suggestions.{name} {typ}")

        # 3) 表清单核对
        rows = await conn.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
        )
        tables = [r["tablename"] for r in rows]
        missing = [t for t in NEW_TABLES if t not in tables]
        print(f"[migrate_v2_m4] 当前共 {len(tables)} 张表；本次新增表均存在={not missing}")
        if missing:
            print(f"[migrate_v2_m4] 警告：仍缺 {missing}")

        cols = await conn.fetch(
            "SELECT column_name FROM information_schema.columns WHERE table_name='suggestions'"
        )
        names = sorted(r["column_name"] for r in cols)
        print(f"[migrate_v2_m4] suggestions 列数={len(names)}: {names}")

        for t in NEW_TABLES:
            tcols = await conn.fetch(
                "SELECT column_name FROM information_schema.columns WHERE table_name=$1", t
            )
            tnames = sorted(r["column_name"] for r in tcols)
            print(f"[migrate_v2_m4] {t} 列数={len(tnames)}: {tnames}")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
