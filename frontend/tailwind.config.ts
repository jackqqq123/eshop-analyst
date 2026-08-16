import { defineConfig } from "tailwindcss";
import type { Config } from "tailwindcss";

/**
 * 原声洞察 — Commerce Copilot
 * 信号蓝为系统唯一操作色；暖琥珀是品牌心跳，限量用于品牌时刻与正向能量。
 * 详见 DESIGN.md（Colors / Elevation / Shapes）。
 */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // 系统蓝（唯一系统操作色）
        primary: {
          DEFAULT: "#2463EB",
          hover: "#1D56D0",
          active: "#1848AE",
          soft: "#E0EAFF", // Frost Pill —— 侧栏激活态 / 蓝调浅底
        },
        // 品牌暖琥珀（限量）
        brand: {
          DEFAULT: "#F39C3C",
          hover: "#E19037",
          active: "#C87A28",
          soft: "#FFF1D6",
          text: "#AD5510", // 品牌色上的深琥珀文字（4.6:1 于 amber-soft）
        },
        // 中性：Paper White 表面 / Cloud Gray 次级面 / Muted Slate 弱文字 / Hairline 发丝
        bg: "#F3F4F6", // Cloud Gray —— 页面底 / 次级面
        card: "#FFFFFF", // Paper White
        border: "#DFE2E7", // Hairline
        ink: "#171F31", // Slate Ink —— 前景文字
        "ink-2": "#5A6270", // 次级前景
        "ink-3": "#68707A", // Muted Slate —— 弱/占位文字（4.5:1 于白/云灰）
        // 语义：Hearth Teal 好 / Ember Red 坏（深档保证在浅底上的对比）
        neg: { DEFAULT: "#E63946", soft: "#FBE4E7", text: "#B81F2D" },
        pos: { DEFAULT: "#2A9D8F", soft: "#E2F2EF", text: "#1A665A" },
        warn: "#F59E0B",
      },
      borderRadius: {
        DEFAULT: "6px",
        sm: "4px",
        md: "6px",
        lg: "8px",
        xl: "12px",
      },
      boxShadow: {
        // 平放规则：静止卡面仅发丝边框 + ≤2% 轻投影
        lift: "0 2px 12px rgba(23, 31, 49, 0.04), 0 1px 2px -1px rgba(23, 31, 49, 0.04)",
        "lift-sm": "0 1px 2px rgba(23, 31, 49, 0.04)",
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
