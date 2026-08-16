/** 图表配色与数据归一化工具（原声洞察 · Commerce Copilot 品牌色） */

export const COLORS = {
  primary: "#2463EB", // 信号蓝 —— 主序列 / 系统
  pos: "#2A9D8F", // Hearth Teal —— 正向
  neg: "#E63946", // Ember Red —— 负向
  neutral: "#8F959E", // Muted Slate —— 中性
  amber: "#F39C3C", // 暖琥珀 —— 品牌/正向能量
  text: "#171F31", // Slate Ink
  text2: "#5A6270", // 次级前景
  text3: "#68707A", // 弱文字（图表轴标签，4.5:1 于白）
  grid: "#EEF1F4", // 网格线（发丝同族）
} as const;

/**
 * 分类色序：信号蓝起步，暖琥珀为第二，Hearth/Ember 作 3/4 档，
 * 之后以冷灰蓝延续，避免紫色系与彩虹化。
 * （超过 7 类折叠为「其他」）
 */
export const CATEGORY = [
  "#2463EB",
  "#F39C3C",
  "#2A9D8F",
  "#E63946",
  "#1D56D0",
  "#5A6270",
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
  // 分段线性插值：#E63946 → #F39C3C → #2A9D8F
  const lerp = (a: number[], b: number[], k: number) =>
    a.map((x, i) => Math.round(x + (b[i] - x) * k));
  const red = [0xe6, 0x39, 0x46];
  const amber = [0xf3, 0x9c, 0x3c];
  const teal = [0x2a, 0x9d, 0x8f];
  const c = t < 0.5 ? lerp(red, amber, t * 2) : lerp(amber, teal, (t - 0.5) * 2);
  return `rgb(${c[0]},${c[1]},${c[2]})`;
}
