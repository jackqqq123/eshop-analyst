/** 图表配色与数据归一化工具（原声洞察 · 方向C 暖琥珀系统） */

export const COLORS = {
  primary: "#F0A24A", // 暖琥珀 —— 主序列 / 系统
  pos: "#37A083", // Hearth Teal —— 正向
  neg: "#E06A54", // Ember Red —— 负向
  neutral: "#8A8172", // Muted —— 中性
  amber: "#F0A24A", // 暖琥珀 —— 品牌/正向能量
  blue: "#7C9BE8", // 冷蓝点缀 —— 第二序列/冷数据
  text: "#F5EEE1", // 暖白
  text2: "#B4A897", // 次级前景
  text3: "#7E7361", // 弱文字（图表轴标签）
  grid: "#2A241C", // 网格线（发丝同族 · 暗）
} as const;

/**
 * 分类色序：暖琥珀起步，冷蓝与青绿作 2/3 档，之后砖红与暖灰延续。
 * （超过 7 类折叠为「其他」）
 */
export const CATEGORY = [
  "#F0A24A",
  "#7C9BE8",
  "#37A083",
  "#E06A54",
  "#C87A28",
  "#8A8172",
  "#E19037",
];

/** 情感三档元信息（正 / 中 / 负） */
export const SENTIMENT = [
  { key: "positive", label: "正向", color: COLORS.pos },
  { key: "neutral", label: "中性", color: COLORS.neutral },
  { key: "negative", label: "负向", color: COLORS.neg },
];

/** 归一化情感分布：兼容中英文标签键 */
export function normalizeSentiment(
  dist: Record<string, number> | undefined
): { positive: number; neutral: number; negative: number } {
  const pick = (...keys: string[]) =>
    keys.reduce((acc, k) => acc + (Number(dist?.[k]) || 0), 0);
  return {
    positive: pick("positive", "正面", "正向", "好评"),
    neutral: pick("neutral", "中性", "中评"),
    negative: pick("negative", "负面", "负向", "差评"),
  };
}

/** 日期键转展示文本（去掉年份前缀） */
export function dayLabel(d: string): string {
  return d.length >= 10 ? d.slice(5) : d;
}

/** 0-5 分值 → 连续颜色（红→琥珀→青绿，可解决性越高越绿） */
export function solvColor(v: number): string {
  const t = Math.max(0, Math.min(1, (v - 1) / 4));
  // 分段线性插值：#E06A54 → #F0A24A → #37A083
  const lerp = (a: number[], b: number[], k: number) =>
    a.map((x, i) => Math.round(x + (b[i] - x) * k));
  const red = [0xe0, 0x6a, 0x54];
  const amber = [0xf0, 0xa2, 0x4a];
  const teal = [0x37, 0xa0, 0x83];
  const c = t < 0.5 ? lerp(red, amber, t * 2) : lerp(amber, teal, (t - 0.5) * 2);
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}
