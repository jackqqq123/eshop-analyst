"""应用生命周期：启动/关闭外部客户端"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.clients.pg_client import eshop_pg_client_manager
from app.clients.qdrant_client import qdrant_client_manager
from app.core.log import get_logger

log = get_logger("lifespan")


@asynccontextmanager
async def lifespan(app: FastAPI):
    eshop_pg_client_manager.init()
    qdrant_client_manager.init()
    log.info("外部客户端已初始化（PG / Qdrant）")
    yield
    await eshop_pg_client_manager.close()
    await qdrant_client_manager.close()
    log.info("外部客户端已关闭")
