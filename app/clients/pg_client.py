"""PostgreSQL 客户端管理器（SQLAlchemy async + asyncpg）"""

import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    async_sessionmaker,
    create_async_engine,
)

from app.conf.app_config import DBConfig, app_config


class PGClientManager:
    """管理 PostgreSQL Engine 和 Session 工厂"""

    def __init__(self, config: DBConfig):
        self.engine: AsyncEngine | None = None
        self.session_factory: async_sessionmaker | None = None
        self.config = config

    def _get_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.config.user}:{self.config.password}"
            f"@{self.config.host}:{self.config.port}/{self.config.database}"
        )

    def init(self):
        self.engine = create_async_engine(
            self._get_url(), pool_size=10, pool_pre_ping=True
        )
        self.session_factory = async_sessionmaker(
            self.engine, autoflush=True, expire_on_commit=False
        )

    async def close(self):
        if self.engine:
            await self.engine.dispose()


eshop_pg_client_manager = PGClientManager(app_config.db_eshop)

if __name__ == "__main__":
    eshop_pg_client_manager.init()

    async def test():
        async with eshop_pg_client_manager.session_factory() as session:
            result = await session.execute(text("select current_database()"))
            print("db:", result.scalar())

    asyncio.run(test())
