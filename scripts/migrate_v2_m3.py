"""V2-M3 增量迁移：closed_loop_tasks 时效验证列 + metric_snapshots 新表（幂等，可重复跑）

沿用 migrate_v2_m0/m1/m2 的幂等风格：
- 新表 metric_snapshots：Base.metadata.create_all 只会建不存在的表
- closed_loop_tasks 新列：逐列 ALTER TABLE ADD COLUMN（方言工具幂等）

用法：.venv/Scripts/python -m scripts.migrate_v2_m3
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.clients.pg_client import eshop_pg_client_manager
from app.db import dialect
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

    conn = await dialect.connect()
    try:
        # 2) closed_loop_tasks 新列
        added = 0
        for name, typ in TASK_NEW_COLUMNS:
            if await dialect.add_column_if_not_exists(conn, "closed_loop_tasks", name, typ):
                print(f"[migrate_v2_m3] closed_loop_tasks.{name} 已新增 {typ}")
                added += 1
        if added == 0:
            print("[migrate_v2_m3] closed_loop_tasks 新列均已存在，跳过")

        # 3) 表清单核对
        tables = await dialect.list_tables(conn)
        missing = [t for t in NEW_TABLES if t not in tables]
        print(f"[migrate_v2_m3] 当前共 {len(tables)} 张表；本次新增表均存在={not missing}")
        if missing:
            print(f"[migrate_v2_m3] 警告：仍缺 {missing}")

        names = await dialect.table_columns(conn, "closed_loop_tasks")
        print(f"[migrate_v2_m3] closed_loop_tasks 列数={len(names)}: {sorted(names)}")
    finally:
        await dialect.close(conn)


if __name__ == "__main__":
    asyncio.run(main())
