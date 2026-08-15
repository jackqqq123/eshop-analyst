"""LLM 改进建议生成：基于机会分项 + 主题信息 + 代表原声，输出结构化 JSON

防幻觉：JSON schema 校验、根因【假设】标注、只引用 DB 聚合值、ai_raw 存档。
"""

from app.clients.llm_client import LLMClient
from app.core.log import get_logger

log = get_logger("suggestion_gen")

PRIORITY_BY_SCORE = [(70, "P0"), (40, "P1")]


def priority_from_score(score: float) -> str:
    for thr, p in PRIORITY_BY_SCORE:
        if score >= thr:
            return p
    return "P2"


def build_prompt(opp: dict, topic: dict, representatives: list[str]) -> str:
    share = topic.get("share_pct")
    share_line = f"主题声量占比：{share}%（引用该占比做量化收益目标）\n" if share is not None else ""
    return (
        "你是小家电行业产品经理。基于客户原声聚类发现的改进机会，产出可落地的改进建议。\n"
        f"产品：{opp.get('product_name')}\n"
        f"问题主题：{topic.get('name')}（分类：{topic.get('category')}）\n"
        f"主题关键词：{'、'.join(k.get('word','') for k in (topic.get('keywords') or []))}\n"
        + share_line
        + f"机会分项：freq={opp.get('frequency_score')} impact={opp.get('impact_score')} "
        f"severity={opp.get('severity_score')} trend={opp.get('trend_score')} "
        f"solvable={opp.get('solvability_score')}（机会分 {opp.get('opportunity_score')}）\n"
        f"代表原声（{len(representatives)}条）：\n" + "\n".join(f"- {r[:160]}" for r in representatives) + "\n\n"
        "输出 JSON：\n"
        "{\"title\":\"≤20字改进建议标题\",\"problem_desc\":\"问题描述(基于代表原声，不得编造数字)\","
        "\"root_cause_hypothesis\":\"根因假设(若为推测需以【假设】开头)\","
        "\"measures\":[\"具体改进措施1\",\"措施2\",\"措施3\"],"
        "\"expected_benefit\":\"预期收益(必须量化：引用主题声量占比给出从 X% 降到 Y%)\","
        "\"involved_departments\":[\"研发\",\"品控\"],\"priority\":\"P0|P1|P2\"}\n"
        "硬性要求：\n"
        "- measures 必须具体、针对小家电（结构/材料/软件/客服话术 四层面之一），不得空泛\n"
        "- expected_benefit 必须量化：引用主题声量占比（如 XX%），给出改进后目标（从 X% 降到 Y%），不得只写定性描述\n"
        "- 根因若代表原声不支持，前置【假设】标注\n"
        "- 只使用给定事实，禁止编造声量、比例、日期等数字\n"
        "- priority 结合 severity 与声量给出，并附一句话理由到 title 后"
    )


def generate_suggestion(llm: LLMClient, opp: dict, topic: dict, representatives: list[str]) -> dict:
    """返回建议 dict（含 ai_raw），失败给默认 draft 值"""
    fallback = {
        "title": f"{topic.get('name')}改进建议",
        "problem_desc": "（AI 生成失败，待人工补充）",
        "root_cause_hypothesis": "",
        "measures": [],
        "expected_benefit": "",
        "involved_departments": [],
        "priority": priority_from_score(opp.get("opportunity_score") or 0),
    }
    if not representatives and not topic.get("keywords"):
        return {**fallback, "ai_raw": None}
    prompt = build_prompt(opp, topic, representatives)
    try:
        data = llm.chat_json(
            "仅输出指定 JSON，不要输出其他内容。",
            prompt,
            temperature=0.3,
            max_tokens=1200,
        )
        # 校验/兜底
        out = {
            "title": (data.get("title") or fallback["title"])[:40],
            "problem_desc": data.get("problem_desc") or fallback["problem_desc"],
            "root_cause_hypothesis": data.get("root_cause_hypothesis") or "",
            "measures": [str(m) for m in (data.get("measures") or [])[:6]],
            "expected_benefit": data.get("expected_benefit") or "",
            "involved_departments": [str(d) for d in (data.get("involved_departments") or [])[:6]],
            "priority": data.get("priority") if data.get("priority") in ("P0", "P1", "P2") else fallback["priority"],
            "ai_raw": data,
        }
        return out
    except Exception as e:
        log.warning("建议生成失败，用默认: %s", e)
        return {**fallback, "ai_raw": None}
