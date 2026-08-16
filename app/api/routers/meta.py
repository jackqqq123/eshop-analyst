"""meta 路由：健康检查 / LLM 设置读写"""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.clients.llm_client import (
    LLMConfig,
    load_runtime_llm,
    mask_key,
    save_env_llm_key,
    save_runtime_llm,
)
from app.clients.pg_client import eshop_pg_client_manager
from app.clients.qdrant_client import qdrant_client_manager
from app.conf.app_config import app_config

router = APIRouter(prefix="/api", tags=["meta"])


class LLMSettingsIn(BaseModel):
    provider: str | None = None
    model: str | None = None
    api_key: str | None = None
    base_url: str | None = None


class LLMSettingsOut(BaseModel):
    provider: str
    model: str
    api_key_masked: str
    base_url: str


@router.get("/health")
async def health():
    status = {"status": "ok", "version": "0.1.0"}
    # PG
    try:
        async with eshop_pg_client_manager.session_factory() as s:
            from sqlalchemy import text
            await s.execute(text("select 1"))
        status["db"] = "ok"
    except Exception as e:
        status["db"] = f"error: {e}"
    # Qdrant
    if app_config.qdrant.enabled:
        try:
            await qdrant_client_manager.client.collection_exists("eshop_voice")
            status["qdrant"] = "ok"
        except Exception as e:
            status["qdrant"] = f"error: {e}"
    return status


@router.get("/settings/llm", response_model=LLMSettingsOut)
async def get_llm_settings():
    cfg = load_runtime_llm()
    return LLMSettingsOut(
        provider=cfg.provider,
        model=cfg.model_name,
        api_key_masked=mask_key(cfg.api_key),
        base_url=cfg.base_url,
    )


@router.put("/settings/llm")
async def put_llm_settings(body: LLMSettingsIn):
    cfg = load_runtime_llm()
    if body.provider is not None:
        cfg.provider = body.provider
    if body.model is not None:
        cfg.model_name = body.model
    if body.api_key is not None and body.api_key:
        # Key 写入 .env（gitignored），不落盘到 llm_settings.json
        save_env_llm_key(body.api_key)
    if body.base_url is not None:
        cfg.base_url = body.base_url
    save_runtime_llm(cfg)
    return {"ok": True}
