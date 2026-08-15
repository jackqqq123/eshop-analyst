"""V2-M3 增量迁移：closed_loop_tasks 时效验证列 + metric_snapshots 新表（幂等，可重复跑）

沿用 migrate_v2_m0/m1/m2 的幂等风格：
- 新表 metric_snapshots：Base.metadata.create_all 只会建不存在的表
- closed_loop_tasks 新列：逐列 ALTER TABLE ADD COLUMN IF NOT EXISTS

用法：.venv/Scripts/python -m scripts.migrate_v2_m3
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
NEW_TABLES = ["metric_snapshots"]

# closed_loop_tasks 新增列（F9 时效验证）
TASK_NEW_COLUMNS = [
    ("measure_landed_date", "DATE"),
    ("effect_window_days", "INTEGER DEFAULT 14"),
    ("effect_metric", "VARCHAR(32)"),
    ("effect_verdict", "VARCHAR(16) DEFAULT 'pending'"),
]


async def main():
    # 1) 新表（metric_snapshots）
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await eshop_pg_client_manager.close()

    cfg = app_config.db_eshop
    conn = await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database=cfg.database
    )
    try:
        # 2) closed_loop_tasks 新列
        existing = {
            r["column_name"]
            for r in await conn.fetch(
                "SELECT column_name FROM information_schema.columns WHERE table_name='closed_loop_tasks'"
            )
        }
        for name, typ in TASK_NEW_COLUMNS:
            if name in existing:
                print(f"[migrate_v2_m3] closed_loop_tasks.{name} 已存在，跳过")
                continue
            await conn.execute(f"ALTER TABLE closed_loop_tasks ADD COLUMN {name} {typ}")
            print(f"[migrate_v2_m3] 已新增 closed_loop_tasks.{name} {typ}")

        # 3) 表清单核对
        rows = await conn.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
        )
        tables = [r["tablename"] for r in rows]
        missing = [t for t in NEW_TABLES if t not in tables]
        print(f"[migrate_v2_m3] 当前共 {len(tables)} 张表；本次新增表均存在={not missing}")
        if missing:
            print(f"[migrate_v2_m3] 警告：仍缺 {missing}")

        cols = await conn.fetch(
            "SELECT column_name FROM information_schema.columns WHERE table_name='closed_loop_tasks'"
        )
        names = sorted(r["column_name"] for r in cols)
        print(f"[migrate_v2_m3] closed_loop_tasks 列数={len(names)}: {names}")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
