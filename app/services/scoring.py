"""M2 改进机会评分：5 因子机会分数 = 频次权重 × 影响面 × 严重度 × 趋势因子 × 可解决性

只对投诉原声（is_complaint）参与的主题×品类组合计算。
所有因子 0-1，综合 0-100。
"""

import math
from dataclasses import dataclass, field


@dataclass
class OpportunityFactors:
    frequency: float
    impact: float
    severity: float
    trend: float
    solvability: float

    @property
    def score(self) -> float:
        return round(100 * self.frequency * self.impact * self.severity * self.trend * self.solvability, 1)


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def compute_frequency(topic_complaint_count: int, total_complaint: int, saturate: float = 8.0) -> float:
    """频次权重：主题×品类投诉声量占比，saturate 倍饱和抑制长尾"""
    if total_complaint <= 0:
        return 0.0
    share = topic_complaint_count / total_complaint
    return _clamp01(share * saturate)


def compute_impact(criticality: float, product_spread: float,
                   criticality_w: float = 0.6, spread_w: float = 0.4) -> float:
    """影响面：criticality(LLM 严重度归一 0-1) × 权重 + 波及产品数占比 × 权重"""
    return _clamp01(criticality_w * criticality + spread_w * product_spread)


def compute_severity(neg_share: float, llm_severity: int | None,
                     critical_word: bool,
                     neg_w: float = 0.5, llm_w: float = 0.3, crit_w: float = 0.2) -> float:
    """严重度：负向占比 + LLM 严重度(1-5 归一) + 安全词命中"""
    llm_norm = (llm_severity - 1) / 4.0 if llm_severity else 0.5
    return _clamp01(neg_w * neg_share + llm_w * llm_norm + crit_w * (1.0 if critical_word else 0.0))


def compute_trend(daily_counts: dict[str, int], neutral: float = 0.5) -> float:
    """趋势因子：3 点线性回归斜率/均值，tanh 压缩到 (0,1)，上升>0.5 持平=0.5 下降<0.5"""
    try:
        days = sorted(daily_counts.keys())
        if len(days) < 2:
            return neutral
        ys = [float(daily_counts[d]) for d in days]
        xs = list(range(len(ys)))
        n = len(xs)
        mean_x = sum(xs) / n
        mean_y = sum(ys) / n
        num = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
        den = sum((x - mean_x) ** 2 for x in xs)
        slope = num / den if den else 0.0
        mean = mean_y if mean_y > 0 else 1.0
        return _clamp01(neutral + 0.5 * math.tanh(slope / mean))
    except Exception:
        return neutral


# 可解决性规则基线（主题分类 → 难度，1 表示易改进）
SOLVABILITY_RULE_BASE = {
    "故障": 0.7,    # 固件/硬件，中等
    "充电": 0.7,    # 固件/电池，中等
    "漏水": 0.8,    # 结构密封件，较易
    "壶盖": 0.8,    # 结构加强，较易
    "涂层": 0.6,    # 工艺升级，中等偏难
    "口感": 0.7,    # 软件/温控，中等
    "异味": 0.5,    # 材质，较难
    "噪音": 0.5,    # 结构/电机，较难
    "退货": 0.9,    # 流程/售后，易
    "物流": 0.9,    # 流程/供应链，易
    "清洁": 0.7,    # 设计/说明书，中等
    "其他": 0.5,
}


def compute_solvability(category: str | None, llm_solvability: int | None,
                        llm_w: float = 0.5) -> float:
    """可解决性：规则基线 × 0.5 + LLM 可解决性(1-5 归一) × 0.5"""
    rule = SOLVABILITY_RULE_BASE.get(category or "其他", 0.5)
    llm_norm = (llm_solvability - 1) / 4.0 if llm_solvability else 0.5
    # LLM 的 solvability 是"难度"（1 易 5 难），可解决性 = 1 - 难度归一
    llm_solv = 1.0 - llm_norm
    return _clamp01(llm_w * llm_solv + (1 - llm_w) * rule)


# 安全/高风险词（严重度 critical_word）
CRITICAL_WORDS = ["爆炸", "起火", "漏电", "烫伤", "异味", "烧焦", "冒烟", "糊味", "高温", "烧了"]
