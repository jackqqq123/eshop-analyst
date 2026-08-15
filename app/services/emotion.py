"""情感二次打标：规则预筛 → 仅不确定中性池走 LLM 补判

成本控制：规则已判负/正的不再调 LLM；纯功能咨询句式直接判中性跳过。
最终 emotion_final = 规则判负即负，否则 LLM 判定（无 LLM 时用规则）。
"""

import asyncio

from sqlalchemy import select

from app.clients.llm_client import LLMClient
from app.models import VoiceORM
from app.services.ingestion.cleaning import QA_KW, PRAISE_KW

# 纯咨询句式（明显是功能/规格咨询，LLM 无需判）
_QA_ONLY_HINTS = [
    "多长", "多少", "怎么用", "怎么装", "怎么接", "怎么清洗", "怎么拆", "怎么操作",
    "能煮", "能洗", "能加热", "能保温", "能不能", "可以吗", "可以么", "能用吗",
    "推荐", "有几种", "有几款", "哪个好", "哪种", "什么区别", "区别",
    "优惠", "价格", "多少钱", "有优惠", "赠送", "赠品", "发货", "快递", "物流",
    "保修", "售后", "几天", "多久", "材质", "容量", "几升", "功率", "尺寸",
    "有没有", "有配件", "配件", "电源", "线长", "多大", "哪里",
    "订单", "收货", "地址", "发票", "下单", "付款", "退款流程",
]


def _looks_qa_only(text: str) -> bool:
    return any(h in (text or "") for h in _QA_ONLY_HINTS)


def _batch_json(system: str, user: str) -> dict:
    return {"system": system, "user": user}


async def run_emotion_retag(session, llm: LLMClient | None = None, batch_size: int = 15) -> dict:
    """对不确定池（规则中性且非纯 QA）做 LLM 二次判定，回写 emotion_llm / emotion_final / is_complaint。

    返回统计 {checked, complaint_found, skipped_qa}。
    """
    llm = llm or LLMClient()
    # 候选：规则中性 且 非纯 QA
    rows = (await session.execute(
        select(VoiceORM).where(VoiceORM.emotion_rule == "neutral")
    )).scalars().all()

    need_llm = []
    skipped_qa = 0
    for v in rows:
        text = v.content_clean or v.content or ""
        if _looks_qa_only(text):
            skipped_qa += 1
            continue
        need_llm.append(v)

    # 分批 LLM 判定
    checked = 0
    complaint_found = 0
    for i in range(0, len(need_llm), batch_size):
        batch = need_llm[i : i + batch_size]
        texts = [v.content_clean or v.content or "" for v in batch]
        try:
            labels = await asyncio.to_thread(_llm_classify_batch, llm, texts)
        except Exception as e:
            # LLM 失败则保持规则（中性），不阻断
            from app.core.log import get_logger
            get_logger("emotion").warning("LLM 打标批次失败，跳过: %s", e)
            labels = [None] * len(batch)

        for v, lab in zip(batch, labels):
            if not lab:
                continue
            checked += 1
            emotion = lab.get("emotion")
            is_issue = bool(lab.get("is_issue"))
            v.emotion_llm = emotion
            if emotion == "negative" or is_issue:
                v.emotion_final = "negative"
                v.is_complaint = True
                complaint_found += 1
            elif emotion == "positive":
                v.emotion_final = "positive"
                v.is_complaint = False
            else:
                v.emotion_final = "neutral"

    await session.commit()
    return {"checked": checked, "complaint_found": complaint_found, "skipped_qa": skipped_qa, "llm_batches": (len(need_llm) + batch_size - 1) // batch_size}


def _llm_classify_batch(llm: LLMClient, texts: list[str]) -> list[dict | None]:
    """调用 LLM 判定一批文本情感。返回与输入等长列表（失败元素为 None）。"""
    prompt_lines = "\n".join(f"[{i}] {t[:200]}" for i, t in enumerate(texts))
    system = (
        "你是小家电行业客户之声分析师。判断每条客服对话片段是否含产品问题/负面反馈。\n"
        "判定规则：\n"
        "- 描述故障/损坏/漏水/异味/不满意/退货意向/使用困难 → negative, is_issue=true\n"
        "- 明确表扬(好用/不错/满意/放心/干净) → positive, is_issue=false\n"
        "- 中性咨询/信息确认/无明显态度 → neutral, is_issue=false\n"
        "注意：中性表述里隐晦的抱怨(如'感觉有点不对''好像有点问题')应判 negative。\n"
        "仅输出JSON数组，与输入索引一一对应，格式：[{\"index\":0,\"emotion\":\"negative|neutral|positive\",\"is_issue\":true,\"reason\":\"触发词\"}]"
    )
    user = f"待判定片段：\n{prompt_lines}"
    try:
        data = llm.chat_json(system, user, temperature=0.2, max_tokens=1200)
    except Exception:
        return [None] * len(texts)
    if not isinstance(data, list):
        return [None] * len(texts)
    out = [None] * len(texts)
    for item in data:
        if isinstance(item, dict) and "index" in item:
            idx = item["index"]
            if 0 <= idx < len(texts):
                out[idx] = item
    return out
