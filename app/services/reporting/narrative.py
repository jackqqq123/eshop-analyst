"""报告 LLM 执行摘要生成"""

from app.clients.llm_client import LLMClient
from app.core.log import get_logger

log = get_logger("narrative")

FALLBACK_TEXT = "本期已生成客户原声洞察报告，请查看下方图表与建议清单了解详情。"


def _build_prompt(report_data: dict, report_type: str) -> str:
    top = report_data.get("top_topics") or []
    prod = report_data.get("per_product") or []
    sug = report_data.get("suggestions") or []
    cl = report_data.get("closed_loop") or {}
    nl = "\n"
    prod_str = "；".join(f"{p['product_title'][:15]}({p['count']})" for p in prod[:5])
    top_str = "；".join(f"{t['name']}({t['share_pct']}%)" for t in top[:5])
    p0 = sum(1 for s in sug if s["priority"] == "P0")
    effects = [e for e in (cl.get("task_effects") or [])[:5]]
    eff_str = "；".join(f"{e['task_title']}: delta={e['delta']}" for e in effects)
    data_summary = (
        "周期：" + str(report_data.get("period")) + "；类型：" + ("周报" if report_type == "weekly" else "月报") + nl
        + "总原声：" + str(report_data.get("total_voices")) + nl
        + "品类声量：" + prod_str + nl
        + "Top主题：" + top_str + nl
        + "改进建议：" + str(len(sug)) + " 条（" + str(p0) + " 条 P0）" + nl
        + "闭环状态：" + str(cl.get("status_counts")) + nl
        + "闭环效果：" + eff_str
    )
    return (
        "你是小熊电器客户之声分析报告撰写人。基于以下真实聚合数据，写一段 150-250 字的执行摘要（中文），"
        "面向产品/品控管理层。要点：①最突出的客户问题；②Top 改进机会；③闭环进展。\n"
        "硬性要求：只引用给定数据，禁止编造任何数字或结论；用自然通顺的管理语言。\n\n"
        f"数据：\n{data_summary}"
    )


def _call_llm(llm: LLMClient, prompt: str) -> str:
    text = llm.chat(
        [{"role": "system", "content": "你是专业的小家电客户之声分析师，输出简洁有洞察力的中文摘要。"},
         {"role": "user", "content": prompt}],
        temperature=0.3, max_tokens=600,
    )
    return (text or "").strip()


def generate_narrative(llm: LLMClient | None, report_data: dict, report_type: str = "weekly") -> str:
    """基于聚合数据生成执行摘要。约束：只引用传入数据，禁止编造数字。

    B5/B8：LLM 返回空串（text.strip()==""）同样走降级文案，并先 1 次重试（与异常分支一致）。
    """
    llm = llm or LLMClient()
    try:
        prompt = _build_prompt(report_data, report_type)
        text = _call_llm(llm, prompt)
        if text == "":
            log.warning("报告摘要返回空串，重试 1 次")
            text = _call_llm(llm, prompt)
        if text == "":
            log.warning("报告摘要重试后仍为空串，用降级文案")
            return FALLBACK_TEXT
        return text
    except Exception as e:
        log.warning("报告摘要生成失败，用降级文案: %s", e)
        return FALLBACK_TEXT
