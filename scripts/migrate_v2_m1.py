"""V2-M1 增量迁移：新增 stores/store_members/store_aliases/orders/import_templates 表 + voices 加列（幂等，可重复跑）

无 alembic，沿用 migrate_v2_m0 的幂等风格：
- 新表：Base.metadata.create_all 只会建不存在的表
- voices 新列：逐列 ALTER TABLE ADD COLUMN IF NOT EXISTS

用法：.venv/Scripts/python -m scripts.migrate_v2_m1
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncpg
from sqlalchemy import text

from app.clients.pg_client import eshop_pg_client_manager
from app.conf.app_config import app_config
from app.models import Base

# voices 新增列：F1 店铺归属 + M2 订单号
VOICE_NEW_COLUMNS = [
    ("store_id", "VARCHAR(64)"),
    ("order_no", "VARCHAR(64)"),
]

# 本次迁移新增的表（create_all 幂等）
NEW_TABLES = ["stores", "store_members", "store_aliases", "orders", "import_templates"]


async def main():
    # 1) 新表
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await eshop_pg_client_manager.close()

    # 2) voices 新列
    cfg = app_config.db_eshop
    conn = await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database=cfg.database
    )
    try:
        existing = {
            r["column_name"]
            for r in await conn.fetch(
                "SELECT column_name FROM information_schema.columns WHERE table_name='voices'"
            )
        }
        for name, typ in VOICE_NEW_COLUMNS:
            if name in existing:
                print(f"[migrate_v2_m1] voices.{name} 已存在，跳过")
                continue
            await conn.execute(f'ALTER TABLE voices ADD COLUMN {name} {typ}')
            print(f"[migrate_v2_m1] 已新增 voices.{name} {typ}")

        rows = await conn.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
        )
        tables = [r["tablename"] for r in rows]
        missing = [t for t in NEW_TABLES if t not in tables]
        print(f"[migrate_v2_m1] 当前共 {len(tables)} 张表；本次新增表均存在={not missing}")
        if missing:
            print(f"[migrate_v2_m1] 警告：仍缺 {missing}")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
