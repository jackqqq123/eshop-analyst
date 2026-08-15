"""LLM 客户端（OpenAI 兼容 /v1/chat/completions，运行时配置可覆盖）"""

import json
from pathlib import Path

import httpx

from app.conf.app_config import LLMConfig, app_config

# 运行时设置文件（gitignored，前端「设置」界面可读写）
SETTINGS_FILE = Path(app_config.project_root if hasattr(app_config, "project_root")
                     else Path(__file__).parents[2]) / "conf" / "llm_settings.json"


def load_runtime_llm() -> LLMConfig:
    """读取运行时 LLM 设置（有文件则覆盖启动配置），Key 打码给前端"""
    cfg = LLMConfig(
        provider=app_config.llm.provider,
        model_name=app_config.llm.model_name,
        api_key=app_config.llm.api_key,
        base_url=app_config.llm.base_url,
    )
    if SETTINGS_FILE.exists():
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            cfg = LLMConfig(
                provider=data.get("provider", cfg.provider),
                model_name=data.get("model", cfg.model_name),
                api_key=data.get("api_key", cfg.api_key),
                base_url=data.get("base_url", cfg.base_url),
            )
        except Exception:
            pass
    return cfg


def save_runtime_llm(cfg: LLMConfig):
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(
        json.dumps(
            {
                "provider": cfg.provider,
                "model": cfg.model_name,
                "api_key": cfg.api_key,
                "base_url": cfg.base_url,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def mask_key(key: str) -> str:
    if not key:
        return ""
    return key[:3] + "••••" + key[-3:]


class LLMClient:
    """DeepSeek（OpenAI 兼容）同步调用 + JSON 输出解析"""

    def __init__(self, config: LLMConfig | None = None):
        self.config = config or load_runtime_llm()

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json",
        }

    def chat(self, messages: list[dict], temperature: float = 0.3,
             max_tokens: int = 1200, response_format: str | None = None) -> str:
        """返回 content 文本。未配 Key / 调用失败抛异常。"""
        if not self.config.api_key:
            raise RuntimeError("未配置 LLM API Key，请在「设置」界面填写")
        body: dict = {
            "model": self.config.model_name,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            body["response_format"] = {"type": response_format}
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        resp = httpx.post(url, headers=self._headers(), json=body, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def chat_json(self, system: str, user: str, temperature: float = 0.3,
                  max_tokens: int = 1200, retries: int = 2) -> dict:
        """要求模型输出 JSON，返回解析后的 dict。空响应/解析失败时加大 max_tokens 重试。"""
        last_err = None
        for attempt in range(retries + 1):
            # reasoning 模型思考会占 token，重试时逐级加大预算
            mt = max_tokens * (attempt + 1)
            try:
                text = self.chat(
                    [
                        {"role": "system", "content": system},
                        {"role": "user", "content": user},
                    ],
                    temperature=temperature,
                    max_tokens=mt,
                    response_format="json_object",
                )
                text = text.strip()
                if not text:
                    raise ValueError("empty response")
                if text.startswith("```"):
                    text = text.strip("`").lstrip("json\n")
                return json.loads(text)
            except Exception as e:
                last_err = e
                continue
        raise RuntimeError(f"JSON 解析失败（重试 {retries} 次）: {last_err}")


llm_client = LLMClient()
