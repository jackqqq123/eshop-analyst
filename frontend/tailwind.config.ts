import { defineConfig } from "tailwindcss";
import type { Config } from "tailwindcss";

/**
 * 原声洞察 — 方向C「舱 Copilot Cockpit」
 * 暖琥珀接管系统（加 oper 主色），蓝降级为冷色点缀；暖炭底（有作者意图的暖暗，非「均匀深蓝+霓虹」）。
 * 语义保留 Hearth Teal 好 / Ember Red 坏；tabular 数字；发丝 line。
 * 同一套 token 名保持不变，靠 remap 值让全部页面自动继承 C 世界。
 */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // 暖琥珀 = 系统操作主色（原 signal blue 的角色被琥珀接管）
        primary: {
          DEFAULT: "#F0A24A", // 琥珀系统 · 主按钮/链接/焦点/激活导航/主序列
          hover: "#E19037",
          active: "#C87A28",
          soft: "#2A2117", // 琥珀浅底（暗）—— 激活态 / 灵感填充
          ink: "#1A1512", // 琥珀上的深字（对比 ≥4.5:1）
        },
        // 品牌暖琥珀（限量，品牌时刻）
        brand: {
          DEFAULT: "#F0A24A",
          hover: "#E19037",
          active: "#C87A28",
          soft: "#2A2117",
          text: "#FFC57A", // 琥珀上的亮字（暗底）
        },
        // 冷蓝降级点缀（C 里蓝不再是系统色，是冷色数据/图表第二序列）
        blue: { DEFAULT: "#7C9BE8", soft: "#1E2333", text: "#A9C0F0" },
        // 中性：暖炭底表面系统
        bg: "#16130F", // 页面底（暖炭）
        card: "#1F1B15", // 卡面（暖面板）
        panel: "#262019", // 高亮面板 / 悬停
        border: "#312A20", // 发丝 line
        "border-soft": "#3F3627",
        ink: "#F5EEE1", // 前景文字（暖白）
        "ink-2": "#B4A897", // 次级前景
        "ink-3": "#7E7361", // 弱/占位文字
        // 语义（暗底亮档）
        neg: { DEFAULT: "#E06A54", soft: "#2C1915", text: "#F0A08C" },
        pos: { DEFAULT: "#37A083", soft: "#152B24", text: "#8FD6BE" },
        warn: "#F0A24A",
      },
      borderRadius: {
        DEFAULT: "8px",
        sm: "6px",
        md: "8px",
        lg: "10px",
        xl: "14px",
      },
      boxShadow: {
        // 暗底用发丝 + 极轻光晕；不与浅色 lift 冲突
        lift: "0 1px 0 rgba(255,255,255,.03), 0 8px 24px -12px rgba(0,0,0,.5)",
        "lift-sm": "0 1px 0 rgba(255,255,255,.03), 0 2px 10px -4px rgba(0,0,0,.4)",
        glow: "0 0 0 3px rgba(240,162,74,.14), 0 4px 20px -6px rgba(240,162,74,.22)",
      },
      fontFamily: {
        sans: [
          "LarkHackSafariFont",
          "LarkEmojiFont",
          "LarkChineseQuote",
          "-apple-system",
          "BlinkMacSystemFont",
          "Helvetica Neue",
          "Tahoma",
          "PingFang SC",
          "Microsoft Yahei",
          "Arial",
          "Hiragino Sans GB",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
} satisfies Config;
