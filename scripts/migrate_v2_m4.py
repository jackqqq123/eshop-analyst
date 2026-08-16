"""V2-M4 增量迁移：suggestions 优先级/OA 列 + integrations_logs / product_settings 新表（幂等，可重复跑）

沿用 migrate_v2_m0/m1/m2/m3 的幂等风格：
- 新表 integrations_logs / product_settings：Base.metadata.create_all 只会建不存在的表
- suggestions 新列：逐列 ALTER TABLE ADD COLUMN（方言工具幂等；JSONB 在 SQLite 降级 TEXT）

用法：.venv/Scripts/python -m scripts.migrate_v2_m4
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.clients.pg_client import eshop_pg_client_manager
from app.db import dialect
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

    conn = await dialect.connect()
    try:
        # 2) suggestions 新列
        added = 0
        for name, typ in SUGGESTION_NEW_COLUMNS:
            if await dialect.add_column_if_not_exists(conn, "suggestions", name, typ):
                print(f"[migrate_v2_m4] suggestions.{name} 已新增 {typ}")
                added += 1
        if added == 0:
            print("[migrate_v2_m4] suggestions 新列均已存在，跳过")

        # 3) 表清单核对
        tables = await dialect.list_tables(conn)
        missing = [t for t in NEW_TABLES if t not in tables]
        print(f"[migrate_v2_m4] 当前共 {len(tables)} 张表；本次新增表均存在={not missing}")
        if missing:
            print(f"[migrate_v2_m4] 警告：仍缺 {missing}")

        for t in NEW_TABLES:
            tnames = await dialect.table_columns(conn, t)
            print(f"[migrate_v2_m4] {t} 列数={len(tnames)}: {sorted(tnames)}")
    finally:
        await dialect.close(conn)


if __name__ == "__main__":
    asyncio.run(main())
