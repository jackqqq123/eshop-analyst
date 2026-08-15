"""OA 对接配置（V2-M4 F12）：conf/oa_settings.json（gitignored）

- webhook_url：OA 推送目标 webhook（未配置时 push 返回 mock 回执，演示不阻断）
- token：对外 webhook 回调鉴权 token（GET 返回打码，不落明文）
- push_template：推送模板（default / 自定义，预留）
"""

import json
from pathlib import Path

OA_SETTINGS_FILE = Path(__file__).resolve().parents[2] / "conf" / "oa_settings.json"

DEFAULT_OA_CONFIG = {
    "webhook_url": "",
    "token": "",
    "push_template": "default",
}


def load_oa_config() -> dict:
    cfg = dict(DEFAULT_OA_CONFIG)
    if OA_SETTINGS_FILE.exists():
        try:
            data = json.loads(OA_SETTINGS_FILE.read_text(encoding="utf-8"))
            for k in DEFAULT_OA_CONFIG:
                if data.get(k):
                    cfg[k] = data[k]
        except Exception:
            pass
    return cfg


def save_oa_config(cfg: dict):
    OA_SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    OA_SETTINGS_FILE.write_text(
        json.dumps(cfg, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def mask_token(token: str) -> str:
    if not token:
        return ""
    return token[:2] + "••••" + token[-2:] if len(token) > 4 else "••••"
