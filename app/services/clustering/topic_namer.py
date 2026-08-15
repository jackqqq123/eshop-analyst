"""LLM 主题命名/分类/严重度打分"""

from app.clients.llm_client import LLMClient
from app.core.log import get_logger

log = get_logger("topic_namer")

# 预置分类（与清洗 COMPLAINT_TOPIC_KW 对齐）
CATEGORIES = ["故障", "充电", "退货", "漏水", "壶盖", "噪音", "异味", "涂层", "口感", "清洁", "物流", "其他"]

# 每簇代表原声上限（送 LLM 控制 token）
_MAX_REPRESENTATIVE = 5


def build_prompt(product_titles: list[str], keywords: list[str], representatives: list[str]) -> str:
    return (
        "你是小家电行业客户之声分析师。下面是从小熊电器客服原声聚类出的一个主题，请给出概括性命名。\n"
        f"涉及产品：{'、'.join(product_titles) or '未知'}\n"
        f"主题关键词：{'、'.join(keywords) or '无'}\n"
        f"代表原声（最多{_MAX_REPRESENTATIVE}条）：\n" + "\n".join(f"- {r[:160]}" for r in representatives) + "\n\n"
        "仅输出 JSON：\n"
        "{\"name\":\"≤10字概括性短语\",\"description\":\"≤40字一句话描述\","
        "\"category\":\"从分类中选一\",\"severity\":1-5整数(安全/退换成本/核心功能受损考虑),"
        "\"solvability\":1-5整数(说明/软件/小改件/模具大改 难度由低到高)}\n"
        f"category 候选：{CATEGORIES}"
    )


def name_topic(llm: LLMClient | None, product_titles: list[str], keywords: list[str],
               representatives: list[str]) -> dict:
    """返回 {name, description, category, severity, solvability}，失败给默认值"""
    llm = llm or LLMClient()
    fallback = {
        "name": keywords[0] if keywords else "未命名主题",
        "description": "",
        "category": "其他",
        "severity": 3,
        "solvability": 3,
    }
    if not representatives and not keywords:
        return fallback
    prompt = build_prompt(product_titles, keywords, representatives)
    try:
        data = llm.chat_json(
            "仅输出指定 JSON，不要输出其他内容。",
            prompt,
            temperature=0.3,
            max_tokens=400,
        )
        data["name"] = (data.get("name") or fallback["name"])[:20]
        data["description"] = (data.get("description") or "")[:60]
        cat = data.get("category")
        data["category"] = cat if cat in CATEGORIES else "其他"
        data["severity"] = int(_clamp(data.get("severity"), 1, 5, 3))
        data["solvability"] = int(_clamp(data.get("solvability"), 1, 5, 3))
        return data
    except Exception as e:
        log.warning("主题命名失败，用默认: %s", e)
        return fallback


def _clamp(v, lo, hi, default):
    try:
        v = int(v)
        return max(lo, min(hi, v))
    except (TypeError, ValueError):
        return default
