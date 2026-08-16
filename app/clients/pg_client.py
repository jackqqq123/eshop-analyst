"""PostgreSQL 客户端管理器（兼容别名）

历史模块名：实际实现已迁至 app.clients.db_client（支持 sqlite/postgres 双驱动）。
保留本文件仅为了让既有 35 处 `from app.clients.pg_client import eshop_pg_client_manager`
无需改动。
"""

from app.clients.db_client import DBSessionManager, db_manager, eshop_pg_client_manager

__all__ = ["DBSessionManager", "db_manager", "eshop_pg_client_manager"]
