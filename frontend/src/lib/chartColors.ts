/** 图表配色与数据归一化工具（BI 风品牌色） */

export const COLORS = {
  primary: "#2563EB",
  pos: "#22C55E",
  neg: "#EF4444",
  neutral: "#94A3B8",
  amber: "#F59E0B",
  text: "#0F172A",
  text2: "#64748B",
  text3: "#94A3B8",
  grid: "#EEF2F7",
} as const;

/** 分类色序（固定顺序，超过 7 类折叠为「其他」） */
export const CATEGORY = [
  "#2563EB",
  "#F59E0B",
  "#10B981",
  "#8B5CF6",
  "#EC4899",
  "#06B6D4",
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

/** 0-5 分值 → 连续颜色（红→琥珀→绿，可解决性越高越绿） */
export function solvColor(v: number): string {
  const t = Math.max(0, Math.min(1, (v - 1) / 4));
  // 分段线性插值：#EF4444 → #F59E0B → #22C55E
  const lerp = (a: number[], b: number[], k: number) =>
    a.map((x, i) => Math.round(x + (b[i] - x) * k));
  const red = [0xef, 0x44, 0x44];
  const amber = [0xf5, 0x9e, 0x0b];
  const green = [0x22, 0xc5, 0x5e];
  const c = t < 0.5 ? lerp(red, amber, t * 2) : lerp(amber, green, (t - 0.5) * 2);
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}
