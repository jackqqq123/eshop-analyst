"""建库建表（幂等，可重复跑）

用法：.venv/Scripts/python -m scripts.init_db

- sqlite（默认）：建 data/eshop.db + 全部表
- postgres：eshop 库不存在则创建，再建表（DB_TYPE=postgres）
"""

import asyncio
import sys
from pathlib import Path

# 允许从项目根直接运行
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.clients.pg_client import eshop_pg_client_manager
from app.db import dialect
from app.models import Base


async def create_tables_with_listing():
    """建表 + 列出表清单（双库通用）"""
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await eshop_pg_client_manager.close()

    conn = await dialect.connect()
    try:
        tables = await dialect.list_tables(conn)
        print(f"[init_db] 建表完成，共 {len(tables)} 张表: {', '.join(tables)}")
    finally:
        await dialect.close(conn)


async def main():
    if dialect.is_sqlite():
        # SQLite：确保目录，直接建表（文件不存在会自动创建）
        dialect.ensure_database_dir()
        await create_tables_with_listing()
    else:
        # PostgreSQL：建库（如不存在）+ 建表
        await dialect.pg_ensure_database()
        await create_tables_with_listing()


if __name__ == "__main__":
    asyncio.run(main())
