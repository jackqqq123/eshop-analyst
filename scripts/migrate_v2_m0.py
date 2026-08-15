"""V2-M0 增量迁移：为现有 suggestions 表补充 B1/B2 新字段（幂等，可重复跑）

无 alembic，沿用 init_db 的幂等风格；create_all 不会给已存在的表加列，
故对 suggestions 做逐列 ALTER TABLE ADD COLUMN IF NOT EXISTS。

用法：.venv/Scripts/python -m scripts.migrate_v2_m0
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncpg

from app.conf.app_config import app_config

# 新增列清单：B1 evidence_voice_ids / evidence_texts，B2 quantified_target
NEW_COLUMNS = [
    ("evidence_voice_ids", "JSON"),
    ("evidence_texts", "JSON"),
    ("quantified_target", "JSON"),
]


async def main():
    cfg = app_config.db_eshop
    conn = await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database=cfg.database
    )
    try:
        existing = {
            r["column_name"]
            for r in await conn.fetch(
                "SELECT column_name FROM information_schema.columns WHERE table_name='suggestions'"
            )
        }
        for name, typ in NEW_COLUMNS:
            if name in existing:
                print(f"[migrate_v2_m0] suggestions.{name} 已存在，跳过")
                continue
            await conn.execute(f'ALTER TABLE suggestions ADD COLUMN {name} {typ}')
            print(f"[migrate_v2_m0] 已新增 suggestions.{name} {typ}")
        cols = await conn.fetch(
            "SELECT column_name, data_type FROM information_schema.columns WHERE table_name='suggestions' ORDER BY ordinal_position"
        )
        print(f"[migrate_v2_m0] suggestions 当前共 {len(cols)} 列")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
