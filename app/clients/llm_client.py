"""LLM 客户端（OpenAI 兼容 /v1/chat/completions，运行时配置可覆盖）"""

import json
import os
from pathlib import Path

import httpx

from app.conf.app_config import LLMConfig, app_config, project_root as app_project_root

# 运行时设置文件（gitignored，前端「设置」界面可读写；API Key 不落盘于此，只存于 .env）
SETTINGS_FILE = Path(app_project_root) / "conf" / "llm_settings.json"


def _env_llm_key() -> str:
    """API Key 唯一来源：根 .env 的 LLM_API_KEY（gitignored，不落盘到 llm_settings.json）"""
    return os.environ.get("LLM_API_KEY", app_config.llm.api_key)


def _read_settings_file() -> dict:
    """读取运行期设置文件（缺失/损坏返回 {}），供 load/mark 统一复用。"""
    if not SETTINGS_FILE.exists():
        return {}
    try:
        return json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def load_runtime_llm() -> LLMConfig:
    """读取运行时 LLM 设置（有文件则覆盖非敏感项），Key 只来自 .env，打码给前端"""
    cfg = LLMConfig(
        provider=app_config.llm.provider,
        model_name=app_config.llm.model_name,
        api_key=_env_llm_key(),
        base_url=app_config.llm.base_url,
    )
    data = _read_settings_file()
    cfg.provider = data.get("provider", cfg.provider)
    cfg.model_name = data.get("model", cfg.model_name)
    cfg.base_url = data.get("base_url", cfg.base_url)
    # 兼容历史文件：若 json 里残留 api_key 且 .env 未配置，迁移到 .env 后再忽略
    legacy_key = data.get("api_key")
    if legacy_key and not os.environ.get("LLM_API_KEY"):
        save_env_llm_key(legacy_key)
    return cfg


def save_runtime_llm(cfg: LLMConfig):
    """保存运行时设置。API Key 不写入 json（仅写 provider/model/base_url 三项，其余键如 onboarded 保留）。"""
    data = _read_settings_file()
    data["provider"] = cfg.provider
    data["model"] = cfg.model_name
    data["base_url"] = cfg.base_url
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def save_env_llm_key(api_key: str) -> bool:
    """把 API Key 写入根 .env 的 LLM_API_KEY（gitignored），并同步到当前进程环境变量。"""
    env_file = Path(app_project_root) / ".env"
    if not env_file.exists():
        return False
    lines = env_file.read_text(encoding="utf-8").splitlines()
    found = False
    for i, line in enumerate(lines):
        if line.strip().startswith("LLM_API_KEY="):
            lines[i] = f"LLM_API_KEY={api_key}"
            found = True
            break
    if not found:
        lines.append(f"LLM_API_KEY={api_key}")
    env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.environ["LLM_API_KEY"] = api_key  # 当前进程立即生效
    return True


# ---------- 首次运行引导标记（onboarded，Web 与 CLI 共用同一事实源） ----------


def is_onboarded() -> bool:
    """是否已引导过（无论填过 Key 还是选择跳过）。标记存 llm_settings.json，服务端/本机各一份。"""
    return bool(_read_settings_file().get("onboarded", False))


def mark_onboarded() -> None:
    """持久化"已引导过"标记（读改写，保留 provider/model/base_url）。幂等。"""
    data = _read_settings_file()
    data["onboarded"] = True
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def needs_llm_setup() -> bool:
    """首次运行判定：无 Key 且尚未引导过 → 该提示。已有 Key 的存量部署恒为 False，不会弹。"""
    return not _env_llm_key() and not is_onboarded()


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
