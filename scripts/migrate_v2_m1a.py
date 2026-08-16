"""V2-M1a 增量迁移：orders.sub_order_no 改为可空（允许缺失子订单编号时正常入库，幂等可重复跑）

背景：行级校验 A 决定——订单缺「子订单编号」时允许入库（软校验）。
- PostgreSQL：ALTER TABLE ... DROP NOT NULL
- SQLite：模型里该列本就允许 NULL，无需操作（仅提示）

用法：.venv/Scripts/python -m scripts.migrate_v2_m1a
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import dialect


async def main():
    if dialect.is_sqlite():
        print("[migrate_v2_m1a] SQLite：orders.sub_order_no 模型即允许 NULL，无需 DROP NOT NULL，跳过")
        return

    import asyncpg

    cfg = dialect.db_config()
    conn = await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database=cfg.database
    )
    try:
        row = await conn.fetchrow(
            """SELECT is_nullable FROM information_schema.columns
               WHERE table_name='orders' AND column_name='sub_order_no'"""
        )
        if row is None:
            print("[migrate_v2_m1a] orders.sub_order_no 不存在，跳过")
        elif row["is_nullable"] == "YES":
            print("[migrate_v2_m1a] orders.sub_order_no 已是可空，跳过")
        else:
            await conn.execute("ALTER TABLE orders ALTER COLUMN sub_order_no DROP NOT NULL")
            print("[migrate_v2_m1a] 已把 orders.sub_order_no 改为可空（DROP NOT NULL）")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
