"""V2-M5 增量迁移：voices 语义去重列 is_duplicate / dup_of_voice_id（幂等，可重复跑）

Qdrant 语义去重（真正技术选型替代 MD5 认知）：在 MD5 精确去重之上，用 Qdrant 向量近邻
识别「表述不同但意思相同」的重复原声，标记 is_duplicate、记录 dup_of_voice_id（代表句）。

幂等风格沿用 migrate_v2_m0~m4：
- 新列逐列 ALTER TABLE ADD COLUMN（方言工具幂等；BIGINT 在 SQLite 降级 INTEGER）
- 对既有历史行回填 is_duplicate=0（默认），不入新数据的默认值

用法：.venv/Scripts/python -m scripts.migrate_v2_m5
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.clients.pg_client import eshop_pg_client_manager
from app.db import dialect
from app.models import Base

# voices 新增列（语义去重标记）
VOICE_NEW_COLUMNS = [
    ("is_duplicate", "BOOLEAN DEFAULT FALSE"),
    ("dup_of_voice_id", "BIGINT"),
]


async def main():
    # 1) 建表（create_all 只会建不存在的表；既有 voices 表跳过）
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await eshop_pg_client_manager.close()

    conn = await dialect.connect()
    try:
        # 2) voices 新列
        added = 0
        for name, typ in VOICE_NEW_COLUMNS:
            if await dialect.add_column_if_not_exists(conn, "voices", name, typ):
                # SQLite 的 BOOLEAN 降级后按 INTEGER 处理，此处类型名由 dialect 统一
                print(f"[migrate_v2_m5] voices.{name} 已新增 {typ}")
                added += 1
        if added == 0:
            print("[migrate_v2_m5] voices 新列均已存在，跳过")

        # 3) 幂等回填：is_duplicate 历史行置 0（NULL → FALSE）
        from app.db.dialect import execute, fetch_val

        n = await fetch_val(conn, "SELECT COUNT(*) FROM voices WHERE is_duplicate IS NULL OR is_duplicate != 1")
        if n:
            await execute(conn, "UPDATE voices SET is_duplicate = 0 WHERE is_duplicate IS NULL")
            print(f"[migrate_v2_m5] 回填 is_duplicate=0 影响 {n} 行")
        else:
            print("[migrate_v2_m5] is_duplicate 已全部为 0/1，无需回填")
    finally:
        await dialect.close(conn)


if __name__ == "__main__":
    asyncio.run(main())