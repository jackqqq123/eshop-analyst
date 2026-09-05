---
name: 原声洞察 — 舱 Copilot Cockpit
description: 小熊电器客户体验分析平台（AI 驱动的电商运营看板）· 方向C「舱」世界
colors:
  primary: "#F0A24A"            # 暖琥珀 —— 系统唯一操作色（接管原信号蓝角色）
  primary-hover: "#E19037"
  primary-active: "#C87A28"
  primary-soft: "#2A2117"
  primary-ink: "#1A1512"         # 琥珀上的深字（≥4.5:1）
  brand: "#F0A24A"               # 品牌暖琥珀（限量）
  brand-text: "#FFC57A"          # 琥珀上的亮字（暗底）
  blue: "#7C9BE8"                # 冷蓝降级点缀（图表第二序列/冷数据）
  background: "#16130F"          # 暖炭底
  card: "#1F1B15"
  panel: "#262019"
  border: "#312A20"
  foreground: "#F5EEE1"
  muted-foreground: "#B4A897"
  faint-foreground: "#7E7361"    # 弱/占位文字
  good: "#37A083"                # Hearth Teal (token: pos)
  good-soft: "#152B24"           # token: pos-soft
  good-text: "#8FD6BE"           # token: pos-text
  bad: "#E06A54"                 # Ember Red (token: neg)
  bad-soft: "#2C1915"            # token: neg-soft
  bad-text: "#F0A08C"            # token: neg-text
typography:
  display:
    fontSize: "64px"
    fontWeight: 700
    lineHeight: 0.98
    letterSpacing: "-0.03em"
  headline:
    fontSize: "15px"
    fontWeight: 600
    lineHeight: 1.3
  title:
    fontSize: "12.5px"
    fontWeight: 600
    lineHeight: 1.4
  body:
    fontFamily: "LarkHackSafariFont, LarkEmojiFont, LarkChineseQuote, -apple-system, BlinkMacSystemFont, Helvetica Neue, Tahoma, PingFang SC, Microsoft Yahei, Arial, Hiragino Sans GB, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontSize: "11px"
    fontWeight: 500
    lineHeight: 1.4
rounded:
  sm: "6px"
  md: "8px"
  lg: "10px"
  xl: "14px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.primary-ink}"
    rounded: "{rounded.md}"
    padding: "8px 16px"
    height: "36px"
  button-secondary:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.md}"
    padding: "8px 16px"
    height: "36px"
  button-brand:
    backgroundColor: "linear-gradient(90deg,#f7902f,#f5b04a)"
    textColor: "{colors.primary-ink}"
    rounded: "{rounded.md}"
    padding: "8px 16px"
    height: "36px"
  input-field:
    backgroundColor: "{colors.card}"
    textColor: "{colors.foreground}"
    borderColor: "{colors.border}"
    rounded: "{rounded.md}"
    height: "36px"
    padding: "4px 12px"
  card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.foreground}"
    borderColor: "{colors.border}"
    rounded: "{rounded.xl}"
    padding: "16px"
  badge-default:
    backgroundColor: "{colors.primary-soft}"
    textColor: "{colors.primary}"
    rounded: "{rounded.md}"
    padding: "2px 10px"
  status-good:
    backgroundColor: "{colors.good-soft}"
    textColor: "{colors.good-text}"
  status-bad:
    backgroundColor: "{colors.bad-soft}"
    textColor: "{colors.bad-text}"
  nav-active:
    backgroundColor: "{colors.primary-soft}"
    textColor: "{colors.primary}"
    rounded: "{rounded.md}"
    height: "40px"
---

# Design System: 原声洞察 — 舱 Copilot Cockpit (方向C)

## Overview

**Creative North Star: "The Cockpit"**

原声洞察 is a customer-experience analysis platform for Bear Electric (小熊电器). In this world the product is read as a **single flying cockpit**: one continuous dark canvas where the copilot (AI) is not a side panel but a **bottom helm bar threaded through the whole interface**, and the screen centers on a **signal monolith** — one big, breathing number that tells the PM what to fix first. Warm amber is no longer merely a brand heartbeat; it has **taken over the operating language**. Blue is demoted to a cold accent for secondary data. The canvas is a warm charcoal, not a generic dark-blue — a deliberate, authored warm-dark.

The product is a Chinese-language dashboard. Every label, description, tooltip is simplified Chinese. The design must stay legible in CJK at small sizes and keep numerals tabular so 12,860 and 1,286 don't jitter.

**Key Characteristics:**
- Amber is the system. Blue is the accent. One controls, one informs — never competing.
- Warm charcoal canvas — authored, not "uniform dark blue + neon glow."
- A single central signal monolith (big tabular number + amber ring) is the signature.
- The AI copilot lives in a bottom helm bar, always present, on every screen.
- Icons collapse to a 56px dock; the header is a slim topmini; content is one continuous surface.

## Colors

An **amber-operated system on a warm charcoal canvas**. Amber carries all action; blue is a cold counterpoint for data; Hearth Teal / Ember Red carry the good/bad read.

### Primary (the system)
- **Warm Amber** (#F0A24A): THE operating color. Primary buttons, links, focus rings, active nav, chart primary series, the signal-ring fill. Its readable text tier is **Amber Ink** (#1A1512) — dark ink on amber, ≥4.5:1. Never put white text on amber (white on amber is ~2.1:1 — fail).
- **Amber Soft** (#2A2117): the dark tinted fill (active nav, inspiration fills, badges).
- **Amber Text** (#FFC57A): the bright amber tier for small text on the dark canvas / amber-soft fill.

### Secondary (cold accent)
- **Cold Blue** (#7C9BE8): the second chart series, "cold" or secondary data, quiet counterpoint. Its soft fill is #1E2333, text #A9C0F0. Used sparingly — it is demoted, not equal.

### Semantic (dark-canvas bright tiers)
- **Hearth Teal** (#37A083): "good" — 好评率, positive sentiment, success. Soft #152B24, text #8FD6BE.
- **Ember Red** (#E06A54): "bad" — 差评, 退货率, destructive. Soft #2C1915, text #F0A08C.
- **Muted** (#8A8172): neutral sentiment / muted series.

### Neutral (the warm charcoal surface system)
- **Warm Charcoal** (#16130F): page background (`bg`). The authored warm-dark base.
- **Card** (#1F1B15): card / panel surface.
- **Panel** (#262019): elevated surface, hover, secondary buttons.
- **Hairline** (#312A20): all borders and dividers (1px). `border-soft` #3F3627 for hover-stronger.
- **Warm White** (#F5EEE1): foreground text. Full-contrast primary text.
- **Muted Foreground** (#B4A897): secondary text.
- **Faint Foreground** (#7E7361): weak / placeholder text.

### Named Rules
**The Amber Is The System Rule.** Amber is the only default. Primary buttons, links, focus rings, active nav, the primary chart series. Never let it drift toward gold-brown sludge; keep it a warm, saturated amber.

**The Blue Is Demoted Rule.** Blue is a cold accent — second series, cold data, quiet counterpoint. It never outshines amber. The old "signal blue system" is gone.

**The Ink-On-Amber Rule.** Any text on an amber fill uses **Amber Ink** (#1A1512), never white. White on amber fails contrast (~2.1:1). This applies to the brand AI button, every primary button, and every amber badge.

**The Authored Dark Rule.** The canvas is a **warm charcoal**, not "uniform dark blue + neon glow" (the AI-slop tell). It gets intention from amber radial glows and blue counter-radials — not a flat dark-blue with generic neon.

## Typography

**Font:** Lark system sans (single family, no decorative faces — a data dashboard where scan speed beats expression).

### Hierarchy
- **Display** (700, 64px, 0.98, -0.03em): the signal monolith number only (e.g. 「466」). Always `tabular-nums`, always the hero.
- **Headline** (600, 15px, 1.3): page titles.
- **Title** (600, 12.5px, 1.4): card titles.
- **Body** (400, 13px, 1.5): card text, list rows, table cells. Muted variant for secondary.
- **Label** (500, 11px, 1.4): field labels, timestamps, micro-copy. Often faint.

### Named Rules
**The Numerals Line Up Rule.** Every numeric readout uses `tabular-nums`. Numbers are the product; alignment is respect.
**The Muted Means Secondary Rule.** If it's not the point, it's muted/faint foreground. Full warm-white contrast is rationed to primary content.

## Layout

A **cockpit shell**: icon dock (left) + topmini (top) + helm bar (bottom), with a continuous central surface.

- **App shell:** left **Icon Dock `64px`** (icon-only, amber active state + dock indicator), a **topmini `52px`** header (slim, amber blur), and a **bottom helm bar `52px`** (the AI navy bar, amber voice, present on every screen). The central `<main>` is one continuous flex surface.
- **Signature screen (Overview):** centered **signal monolith** (260px amber ring + big tabular number) with a right column of mini KPI cards, and three **upward sheets** below (高频主题 / 情感分布 / 品类声量).
- **Responsive:** below `md` the dock collapses to a hamburger + drawer; the helm bar's text truncates; sheets stack full-width.

## Elevation & Depth

**Flat warmth with a whisper of light.** On a dark canvas, depth comes from **light** not shadow: surfaces use a hairline border + a faint 1px top light edge (`0 1px 0 rgba(255,255,255,.03)`) + a soft dark drop shadow. The signal monolith earns a **glow** (`glow`) — a soft amber halo — at brand moments.

### Named Rules
**The Flat At Rest Rule.** Resting surfaces are a hairline border + whisper shadow. Hover = a 5–9% white overlay (`bg-white/[0.05]`, `bg-white/[0.09]`), focus = an amber ring (`ring-[3px] ring-primary/20`). No big resting shadows.

## Shapes

Softly rounded, single-family. Radius scale runs **6 / 8 / 10 / 14**.

- **Cards** `rounded-xl` (14px). **Buttons / badges / inputs / nav** `rounded-md` (8px). **Signal ring** is a circle. **Brand marks** `rounded-xl` (14px).
- Borders are 1px Hairline everywhere. Brand marks use the amber gradient with a glow.

## Components

Components are remapped to the tokens above. Character: warm, tactile, dark — rounded, cleanly hairline-bordered, amber for action.

### Buttons
- **Primary:** Amber fill, **Amber Ink** text, rounded-md, height 36px. Standard action.
- **Secondary:** Panel fill, Warm White text, hairline border. Paired with primary on multi-action rows.
- **Brand (AI helm / AI entry):** Amber gradient (`#f7902f → #f5b04a`), **Amber Ink** text, rounded-md, `glow`. The copilot's primary CTA.
- **Ghost:** transparent, hairline; hover = 5% white overlay.
- **Hover / Focus:** hover = white overlay; press = stronger overlay; focus = amber ring.

### Badges
- **Style:** rounded-md, text-11px, `whitespace-nowrap`.
- **Tones:** blue→amber soft / amber primary, red→bad soft, green→good soft, gray→panel.

### Cards / Containers
- **Corner:** rounded-xl (14px). **Surface:** Card (#1F1B15). **Shadow:** hairline + 1px top light + soft dark drop.
- Compact KPI cards use 16px padding; section cards 16–20px.

### Inputs / Fields
- **Style:** **Card background** (never white — dark canvas), hairline stroke, rounded-md, height 36px, text 13px.
- **Focus:** border → Amber + `ring-[3px] ring-primary/20`; hover pre-views amber border.
- **Error / Disabled:** destructive border on `aria-invalid`; disabled 50% opacity.

### Navigation (Icon Dock)
- **Style:** left `64px` dock, icon-only `40px` hit areas. Active item: **Amber Soft** fill + Amber text + a `<2.5px` Indicator bar on the left edge. Inactive: faint, hover→card. Tooltip on hover.

### AI Helm Bar (signature)
A persistent **bottom bar** that is the platform's signature: an amber AI core (logo + "AI 副驾"), a live **judgement voice line** (e.g. "本周判读：玻璃壶破裂集中在单一单品…"), a free-text input, and a view-segment. It lives in the app shell, on every screen — the copilot driving. Its chat expands upward as a sheet.

### Signal Monolith (signature)
The centerpiece: a **260px amber ring** (arc length ∝ the hero metric's share) around a large tabular number (e.g. 466) with a small caption + delta. A soft amber radial glow sits behind it. This is the "what to fix first" read.

## Do's and Don'ts

### Do:
- **Do** use Warm Amber (#F0A24A) for primary buttons, links, focus rings, active nav, and the primary chart series.
- **Do** put **Amber Ink** (#1A1512) text on any amber fill — never white.
- **Do** use the warm charcoal canvas (#16130F) and keep depth via hairline borders + whisper light, not big shadows.
- **Do** use `tabular-nums` on every numeric readout.
- **Do** reserve Cold Blue for the secondary chart series and cold data — it is demoted, not a peer of amber.
- **Do** give every form control a dark `Card`/`Panel` background — a white input on the dark canvas is a bug.
- **Do** use the semantic bright tiers (#8FD6BE / #F0A08C) for small text on tinted dark fills; keep saturated DEFAULTs for fills and large numerals.
- **Do** keep all copy in simplified Chinese and the text in the Lark system sans stack.

### Don't:
- **Don't** put white text on amber (fails ~2.1:1) — use Amber Ink.
- **Don't** leave a form control with no dark background (renders as a white box on the warm charcoal).
- **Don't** fall back to "uniform deep-blue + neon glow" — this world is warm, authored charcoal.
- **Don't** let blue compete with amber; blue is a quiet accent.
- **Don't** use bounce/elastic easing; decelerate smoothly.
- **Don't** push resting shadows up — use the whisper-light + hairline recipe.
