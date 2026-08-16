"""数据库方言工具（sqlite / postgres 双支持）

供 init_db / migrate_v2_m* 脚本复用：统一的建表、加列、表/列清单查询。
SQLite 分支用 aiosqlite；PostgreSQL 分支沿用 asyncpg（与既有迁移一致）。
"""

import asyncio
import sys
from pathlib import Path

from app.conf.app_config import app_config


def db_config():
    return app_config.db_eshop


def is_sqlite() -> bool:
    return (db_config().type or "sqlite").lower() == "sqlite"


async def _sqlite_conn():
    """SQLite 连接（aiofiles 风格，直接 sqlite3 同步包装在事件循环外也安全——脚本场景足够）"""
    import sqlite3

    cfg = db_config()
    path = Path(cfg.path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


async def _pg_conn():
    import asyncpg

    cfg = db_config()
    return await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database=cfg.database
    )


async def connect():
    """返回当前方言的连接（asyncpg 连接 或 sqlite3.Connection）"""
    if is_sqlite():
        return await _sqlite_conn()
    return await _pg_conn()


async def close(conn):
    if is_sqlite():
        conn.close()
    else:
        await conn.close()


async def fetch_all(conn, query: str, *args) -> list[dict]:
    """执行 SELECT 返回 dict 列表"""
    if is_sqlite():
        return [dict(r) for r in conn.execute(query, args).fetchall()]
    return [dict(r) for r in await conn.fetch(query, *args)]


async def fetch_val(conn, query: str, *args):
    """执行标量查询"""
    if is_sqlite():
        r = conn.execute(query, args).fetchone()
        return r[0] if r else None
    return await conn.fetchval(query, *args)


async def execute(conn, query: str, *args):
    """执行写语句"""
    if is_sqlite():
        return conn.execute(query, args).rowcount
    return await conn.execute(query, *args)


async def list_tables(conn) -> list[str]:
    """当前库全部用户表（按名排序）"""
    if is_sqlite():
        rows = await fetch_all(
            conn,
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name",
        )
        return [r["name"] for r in rows]
    rows = await fetch_all(
        conn, "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename"
    )
    return [r["tablename"] for r in rows]


async def table_columns(conn, table: str) -> list[str]:
    """表的列名（按顺序）"""
    if is_sqlite():
        rows = await fetch_all(conn, f"PRAGMA table_info({table})")
        return [r["name"] for r in rows]
    rows = await fetch_all(
        conn,
        "SELECT column_name FROM information_schema.columns WHERE table_name=$1 ORDER BY ordinal_position",
        table,
    )
    return [r["column_name"] for r in rows]


async def add_column_if_not_exists(conn, table: str, name: str, typ: str) -> bool:
    """加列（幂等）。typ 为方言通用类型名，如 VARCHAR(64)/INTEGER/JSONB/DATE。返回是否新增。"""
    existing = await table_columns(conn, table)
    if name in existing:
        return False
    # JSONB 在 SQLite 无对应类型，降级 TEXT（SQLAlchemy JSON 读回时自动转 dict）
    typ_sql = typ if not (is_sqlite() and typ.upper().startswith("JSON")) else "TEXT"
    await execute(conn, f'ALTER TABLE "{table}" ADD COLUMN "{name}" {typ_sql}')
    return True


def ensure_database_dir():
    """SQLite：确保数据目录存在；PG：无操作（建库逻辑见 init_db）"""
    if is_sqlite():
        Path(db_config().path).parent.mkdir(parents=True, exist_ok=True)


# ---- PG 专用（历史脚本直接调用） ----

async def pg_ensure_database():
    """PostgreSQL：eshop 库不存在则创建（连 postgres 库建库）"""
    import asyncpg

    cfg = db_config()
    conn = await asyncpg.connect(
        host=cfg.host, port=cfg.port, user=cfg.user, password=cfg.password, database="postgres"
    )
    try:
        exists = await conn.fetchval("SELECT 1 FROM pg_database WHERE datname = $1", cfg.database)
        if not exists:
            db = cfg.database
            assert db.replace("_", "").isalnum(), "非法库名"
            await conn.execute(f'CREATE DATABASE "{db}"')
            print(f"[init_db] 已创建数据库 {db}")
        else:
            print(f"[init_db] 数据库 {cfg.database} 已存在")
    finally:
        await conn.close()


def main():
    """脚本入口：按方言分发（供 init_db / 迁移复用，仅演示表清单）"""
    asyncio.run(_demo())


async def _demo():
    conn = await connect()
    try:
        tables = await list_tables(conn)
        print(f"方言: {'sqlite' if is_sqlite() else 'postgres'} | 表({len(tables)}): {', '.join(tables)}")
    finally:
        await close(conn)


if __name__ == "__main__":
    sys.exit(main())
