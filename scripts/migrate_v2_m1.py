"""V2-M1 增量迁移：新增 stores/store_members/orders/import_templates 表 + voices 加列（幂等，可重复跑）

无 alembic，沿用 migrate_v2_m0 的幂等风格：
- 新表：Base.metadata.create_all 只会建不存在的表
- voices 新列：逐列 ALTER TABLE ADD COLUMN（方言工具幂等）

用法：.venv/Scripts/python -m scripts.migrate_v2_m1
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.clients.pg_client import eshop_pg_client_manager
from app.db import dialect
from app.models import Base

# voices 新增列：F1 店铺归属 + M2 订单号
VOICE_NEW_COLUMNS = [
    ("store_id", "VARCHAR(64)"),
    ("order_no", "VARCHAR(64)"),
]

# 本次迁移新增的表（create_all 幂等）
NEW_TABLES = ["stores", "store_members", "orders", "import_templates"]


async def main():
    # 1) 新表
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await eshop_pg_client_manager.close()

    # 2) voices 新列
    conn = await dialect.connect()
    try:
        added = 0
        for name, typ in VOICE_NEW_COLUMNS:
            if await dialect.add_column_if_not_exists(conn, "voices", name, typ):
                print(f"[migrate_v2_m1] 已新增 voices.{name} {typ}")
                added += 1
        if added == 0:
            print("[migrate_v2_m1] voices 新列均已存在，跳过")

        tables = await dialect.list_tables(conn)
        missing = [t for t in NEW_TABLES if t not in tables]
        print(f"[migrate_v2_m1] 当前共 {len(tables)} 张表；本次新增表均存在={not missing}")
        if missing:
            print(f"[migrate_v2_m1] 警告：仍缺 {missing}")
    finally:
        await dialect.close(conn)


if __name__ == "__main__":
    asyncio.run(main())
