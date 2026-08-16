"""应用生命周期：启动/关闭外部客户端"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.clients.pg_client import eshop_pg_client_manager
from app.clients.qdrant_client import qdrant_client_manager
from app.conf.app_config import app_config
from app.core.log import get_logger

log = get_logger("lifespan")


@asynccontextmanager
async def lifespan(app: FastAPI):
    eshop_pg_client_manager.init()
    if app_config.qdrant.enabled:
        qdrant_client_manager.init()
        log.info("外部客户端已初始化（PG / Qdrant）")
    else:
        log.info("Qdrant 已关闭（QDRANT_ENABLED=false），跳过初始化")
    yield
    await eshop_pg_client_manager.close()
    if app_config.qdrant.enabled and qdrant_client_manager.client:
        await qdrant_client_manager.close()
        log.info("外部客户端已关闭")
