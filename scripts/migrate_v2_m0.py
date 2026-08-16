"""V2-M0 增量迁移：为现有 suggestions 表补充 B1/B2 新字段（幂等，可重复跑）

无 alembic，沿用 init_db 的幂等风格；create_all 不会给已存在的表加列，
故对 suggestions 做逐列 ALTER TABLE ADD COLUMN（方言工具确保幂等）。

用法：.venv/Scripts/python -m scripts.migrate_v2_m0
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import dialect

# 新增列清单：B1 evidence_voice_ids / evidence_texts，B2 quantified_target
NEW_COLUMNS = [
    ("evidence_voice_ids", "JSON"),
    ("evidence_texts", "JSON"),
    ("quantified_target", "JSON"),
]


async def main():
    conn = await dialect.connect()
    try:
        added = 0
        for name, typ in NEW_COLUMNS:
            if await dialect.add_column_if_not_exists(conn, "suggestions", name, typ):
                print(f"[migrate_v2_m0] 已新增 suggestions.{name} {typ}")
                added += 1
        if added == 0:
            print("[migrate_v2_m0] suggestions 新列均已存在，跳过")
        cols = await dialect.table_columns(conn, "suggestions")
        print(f"[migrate_v2_m0] suggestions 当前共 {len(cols)} 列")
    finally:
        await dialect.close(conn)


if __name__ == "__main__":
    asyncio.run(main())
