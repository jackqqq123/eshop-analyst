"""数据库客户端管理器（SQLAlchemy async，支持 sqlite / postgres 双驱动）

- type=sqlite（默认）：aiosqlite 驱动，文件见 config.path（默认 data/eshop.db）
- type=postgres：asyncpg 驱动，host/port/user/password/database 连接 PostgreSQL

所有路由/服务/脚本仅依赖本模块暴露的 session_factory / engine，与底层驱动解耦。
"""

import asyncio
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    async_sessionmaker,
    create_async_engine,
)

from app.conf.app_config import DBConfig, app_config


class DBSessionManager:
    """管理 SQLAlchemy Engine 和 Session 工厂（sqlite/postgres 通用）"""

    def __init__(self, config: DBConfig):
        self.engine: AsyncEngine | None = None
        self.session_factory: async_sessionmaker | None = None
        self.config = config

    @property
    def is_sqlite(self) -> bool:
        return (self.config.type or "sqlite").lower() == "sqlite"

    def _get_url(self) -> str:
        if self.is_sqlite:
            path = Path(self.config.path)
            path.parent.mkdir(parents=True, exist_ok=True)
            # aiosqlite URL：Windows 绝对路径需把 \ 转成 /
            return f"sqlite+aiosqlite:///{path.as_posix()}"
        return (
            f"postgresql+asyncpg://{self.config.user}:{self.config.password}"
            f"@{self.config.host}:{self.config.port}/{self.config.database}"
        )

    def init(self):
        url = self._get_url()
        if self.is_sqlite:
            self.engine = create_async_engine(
                url,
                connect_args={"check_same_thread": False},
            )
        else:
            self.engine = create_async_engine(
                url, pool_size=10, pool_pre_ping=True
            )
        self.session_factory = async_sessionmaker(
            self.engine, autoflush=True, expire_on_commit=False
        )

    async def close(self):
        if self.engine:
            await self.engine.dispose()


# 模块级单例（随 app_config 加载时确定驱动，会话期间不变）
db_manager = DBSessionManager(app_config.db_eshop)

# 兼容别名：历史代码从 app.clients.pg_client 导入的符号保持不变
eshop_pg_client_manager = db_manager

if __name__ == "__main__":
    db_manager.init()

    async def test():
        async with db_manager.session_factory() as session:
            result = await session.execute(text("select 1"))
            print("db ok:", result.scalar(), "| type:", db_manager.config.type)

    asyncio.run(test())
