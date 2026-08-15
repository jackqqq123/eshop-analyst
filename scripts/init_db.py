"""建 eshop 库 + 建表（幂等，可重复跑）

用法：.venv/Scripts/python -m scripts.init_db
"""

import asyncio
import sys
from pathlib import Path

# 允许从项目根直接运行
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import asyncpg
from sqlalchemy import text

from app.conf.app_config import app_config
from app.models import Base
from app.clients.pg_client import eshop_pg_client_manager


async def ensure_database():
    """eshop 库不存在则创建（连 postgres 库建库）"""
    cfg = app_config.db_eshop
    conn = await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database="postgres"
    )
    try:
        exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", cfg.database)
        if not exists:
            # 库名不能参数化，需校验安全
            db = cfg.database
            assert db.replace("_", "").isalnum(), "非法库名"
            await conn.execute(f'CREATE DATABASE "{db}"')
            print(f"[init_db] 已创建数据库 {db}")
        else:
            print(f"[init_db] 数据库 {cfg.database} 已存在")
    finally:
        await conn.close()


async def create_tables():
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    tables = await _list_tables()
    print(f"[init_db] 建表完成，共 {len(tables)} 张表: {', '.join(tables)}")
    await eshop_pg_client_manager.close()


async def _list_tables():
    cfg = app_config.db_eshop
    conn = await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database=cfg.database
    )
    try:
        rows = await conn.fetch(
            "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
        )
        return [r["tablename"] for r in rows]
    finally:
        await conn.close()


async def main():
    await ensure_database()
    await create_tables()


if __name__ == "__main__":
    asyncio.run(main())
