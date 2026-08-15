"""数据清洗：切句 / 话术降噪 / 问题关键词检测 / 情感规则 / 去重

关键背景（赛题数据分析）：
- 原声内容是多轮客服对话 <br> 拼接，需先切句，识别「用户问题句 vs 客服应答」
- 原始情感标签偏保守：中性池里藏 ~191 条投诉，不能只信情感标签
- ~28% 完全重复行需去重
"""

import hashlib
import re
from dataclasses import dataclass, field

# ---------- 问题（投诉）关键词库，按主题分类 ----------
COMPLAINT_TOPIC_KW: dict[str, list[str]] = {
    "故障": ["坏", "用不了", "不工作", "失灵", "不过电", "报错", "没反应", "不开机",
             "维修", "返修", "进水", "爆炸", "起火", "漏电", "E1", "E2", "e1", "e2",
             "烧了", "冒烟", "不通电", "不加热", "不转了"],
    "充电": ["充电", "充不进", "充不进去", "充一宿", "一直闪", "指示灯", "电池",
             "没电", "充不上", "充了一早晨", "充不进电", "充不满"],
    "退货": ["退货", "退款", "退掉", "退钱", "换货", "要退", "退了吧", "能退"],
    "漏水": ["漏水", "渗水", "密封", "卡桶", "拧不紧", "到处是水", "漏"],
    "壶盖": ["壶盖", "解体", "螺丝", "盖子", "碎了", "裂", "配件", "脱"],
    "噪音": ["噪音", "太响", "声音大", "异响", "响声", "吵"],
    "异味": ["异味", "塑胶味", "塑料味", "烧焦味", "糊味", "焦味", "烧焦", "臭"],
    "涂层": ["涂层", "掉漆", "内胆", "不粘", "粘锅", "脱漆"],
    "口感": ["锅巴", "偏硬", "柴火饭", "夹生", "不熟", "硬", "糊"],
    "物流": ["发货", "物流", "没收到", "补发", "缺件", "快递", "迟迟", "收到"],
}
_COMPLAINT_FLAT = set(w for kws in COMPLAINT_TOPIC_KW.values() for w in kws)

# 夸赞词
PRAISE_KW = ["好用", "不错", "挺好", "满意", "很干净", "放心", "靠谱", "喜欢",
             "方便", "好洗", "不粘锅很好洗", "很满意", "推荐", "好用不"]

# 纯功能/规格咨询句式（规则即可判中性，无需 LLM）
QA_KW = ["多长", "多少", "能煮", "能洗", "怎么用", "怎么装", "推荐", "有几种",
         "支持", "优惠", "有没有", "线多长", "材质", "容量", "几升", "预约",
         "保修", "说明书", "能不能", "可以吗", "如何", "区别", "哪些", "哪种",
         "几款", "多大", "能不能用", "怎么清洗", "怎么拆"]

# 客服话术/机器人噪声（切句后剔除）
NOISE_PATTERNS = [
    r"消费者点踩机器人消息",
    r"已停止辅助接待",
    r"机器人.*为您服务",
    r"请问.*需要帮您",
    r"亲，?(您好|你好)?$",
    r"^您好$",
    r"^亲$",
    r"客服.*为您服务",
]


# ---------- 切句 ----------

def split_sentences(content: str) -> list[str]:
    """按 <br> 与中文标点切句，去空、去短句"""
    parts = re.split(r"<br\s*/?>|[\n。！？!?；;，,]", content)
    out = []
    for p in parts:
        s = p.strip()
        if len(s) < 2:
            continue
        out.append(s)
    return out


def is_noise(sentence: str) -> bool:
    for pat in NOISE_PATTERNS:
        if re.search(pat, sentence):
            return True
    return False


def detect_issue(sentence: str) -> bool:
    return any(kw in sentence for kw in _COMPLAINT_FLAT)


def detect_topic_kw(sentence: str) -> list[str]:
    hit = []
    for topic, kws in COMPLAINT_TOPIC_KW.items():
        if any(kw in sentence for kw in kws):
            hit.append(topic)
    return hit


# ---------- 情感规则 ----------

def rule_emotion(sentence: str) -> str:
    """规则判定单句情感：negative / positive / neutral"""
    if any(kw in sentence for kw in _COMPLAINT_FLAT):
        return "negative"
    if any(kw in sentence for kw in PRAISE_KW):
        return "positive"
    if any(kw in sentence for kw in QA_KW):
        return "neutral"
    return "neutral"


def is_qa_only(sentence: str) -> bool:
    return any(kw in sentence for kw in QA_KW)


# ---------- 文本规范化 ----------

def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def dedup_key(text: str) -> str:
    return hashlib.md5(normalize(text).encode("utf-8")).hexdigest()


# ---------- 整条原声清洗 ----------

@dataclass
class CleanedVoice:
    content_clean: str
    sentences: list[dict] = field(default_factory=list)
    emotion_rule: str = "neutral"
    has_complaint: bool = False
    issue_sentences: list[str] = field(default_factory=list)
    is_qa_only: bool = False


def clean_content(content: str) -> CleanedVoice:
    """清洗一条原声：切句→降噪→标记问题句→拼 content_clean"""
    sents = split_sentences(content)
    cleaned_sents: list[dict] = []
    issue_sents: list[str] = []
    has_complaint = False
    is_qa = True  # 默认 Q&A；出现问题句或非咨询句则置 False

    for i, s in enumerate(sents):
        if is_noise(s):
            continue
        is_issue = detect_issue(s)
        emotion = rule_emotion(s)
        is_qa_sentence = is_qa_only(s)
        cleaned_sents.append({
            "i": len(cleaned_sents),
            "text": s,
            "is_issue": is_issue,
            "emotion": emotion,
        })
        if is_issue:
            has_complaint = True
            issue_sents.append(s)
            is_qa = False
        elif not is_qa_sentence:
            is_qa = False

    # content_clean：优先拼问题句，否则拼非纯 Q&A 的关键句，最后兜底全文
    if issue_sents:
        content_clean = "；".join(issue_sents)
    else:
        key_sents = [c["text"] for c in cleaned_sents if not is_qa_only(c["text"])]
        content_clean = "；".join(key_sents) if key_sents else content

    # 整条情感：任一问题句→negative；有夸赞且无问题→positive
    if has_complaint:
        emotion_rule = "negative"
    elif any(c["emotion"] == "positive" for c in cleaned_sents):
        emotion_rule = "positive"
    else:
        emotion_rule = "neutral"

    return CleanedVoice(
        content_clean=content_clean,
        sentences=cleaned_sents,
        emotion_rule=emotion_rule,
        has_complaint=has_complaint,
        issue_sentences=issue_sents,
        is_qa_only=is_qa,
    )
