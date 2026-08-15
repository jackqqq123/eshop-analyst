import { defineConfig } from "tailwindcss";
import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        primary: { DEFAULT: "#2563EB", hover: "#1D4ED8", soft: "#EFF6FF" },
        bg: "#F8FAFC",
        card: "#FFFFFF",
        border: "#E2E8F0",
        ink: "#0F172A",
        "ink-2": "#64748B",
        "ink-3": "#94A3B8",
        neg: { DEFAULT: "#EF4444", soft: "#FEF2F2" },
        pos: { DEFAULT: "#22C55E", soft: "#F0FDF4" },
        warn: "#F59E0B",
      },
      borderRadius: { DEFAULT: "4px" },
    },
  },
  plugins: [],
} satisfies Config;
