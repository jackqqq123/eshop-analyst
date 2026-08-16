---
name: 原声洞察 — Commerce Copilot
description: 小熊电器客户体验分析平台（AI 驱动的电商运营看板）
colors:
  primary: "#2463EB"
  sidebar-accent: "#E0EAFF"
  brand-warm: "#F39C3C"
  good: "#2A9D8F"
  bad: "#E63946"
  background: "#FFFFFF"
  foreground: "#171F31"
  muted-surface: "#F3F4F6"
  muted-foreground: "#68707A"
  border: "#DFE2E7"
typography:
  display:
    fontSize: "24px"
    fontWeight: 700
    lineHeight: 1.2
  headline:
    fontSize: "20px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  title:
    fontSize: "16px"
    fontWeight: 600
    lineHeight: 1.4
  body:
    fontFamily: "LarkHackSafariFont, LarkEmojiFont, LarkChineseQuote, -apple-system, BlinkMacSystemFont, Helvetica Neue, Tahoma, PingFang SC, Microsoft Yahei, Arial, Hiragino Sans GB, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontSize: "12px"
    fontWeight: 500
    lineHeight: 1.4
rounded:
  sm: "4px"
  md: "6px"
  lg: "8px"
  xl: "12px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "16px"
  lg: "24px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "#FFFFFF"
    rounded: "{rounded.md}"
    padding: "8px 16px"
    height: "36px"
  button-secondary:
    backgroundColor: "{colors.muted-surface}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.md}"
    padding: "8px 16px"
    height: "36px"
  button-brand:
    backgroundColor: "#F59E0B"
    textColor: "#171F31"
    rounded: "{rounded.md}"
    padding: "8px 16px"
    height: "36px"
  input-field:
    backgroundColor: "transparent"
    textColor: "{colors.foreground}"
    borderColor: "{colors.border}"
    rounded: "{rounded.md}"
    height: "36px"
    padding: "4px 12px"
  card:
    backgroundColor: "{colors.background}"
    textColor: "{colors.foreground}"
    borderColor: "{colors.border}"
    rounded: "{rounded.xl}"
    padding: "24px"
  badge-default:
    backgroundColor: "{colors.primary}"
    textColor: "#FFFFFF"
    rounded: "{rounded.md}"
    padding: "2px 10px"
  nav-active:
    backgroundColor: "{colors.sidebar-accent}"
    textColor: "{colors.primary}"
    rounded: "{rounded.md}"
    height: "32px"
---

# Design System: 原声洞察 — Commerce Copilot

## Overview

**Creative North Star: "The Commerce Copilot"**

原声洞察 is a customer-experience analysis platform for Bear Electric (小熊电器) — a warm commercial dashboard with an AI assistant riding alongside the product manager. The interface reads as a **copilot's control surface**: calm, structured, trustworthy data on the left; a warm orange AI companion always within reach on the right. Blue is the system's operating language; orange is the brand's heartbeat. They never compete — blue carries structure and action, orange carries emotion and brand memory.

The aesthetic is **warm and tactile but disciplined**. Surfaces stay flat and quiet at rest — a hairline border and a whisper of shadow only — and come alive through subtle tonal overlays on hover and press rather than elevation or glow. Typography is a Lark-native system sans, sized for dense scanning: crisp page titles, tabular numerals that line up in every KPI, and muted secondary text that lets the numbers lead. Brand warmth (the 小熊电器 orange) is rationed to brand moments — the logo mark, the AI entry, KPI highlights, and positive chart energy — so it stays an emotional signal rather than turning the whole product orange.

The product is a Chinese-language dashboard: every label, description, and tooltip is simplified Chinese. The design must stay legible in CJK at small sizes and keep numerals tabular so 12,860 and 1,286 don't jitter.

**Key Characteristics:**
- Blue system, orange brand — two colors that never blend into one identity
- Flat at rest, tonal on interaction (3% / 8% dark overlays, never big shadows)
- Card-grid dashboard with 12px radius cards, hairline borders, whisper shadows
- Tabular numerals for every number; muted text for every non-number
- AI assistant as a persistent right-hand sheet, not a floating gimmick
- Full-width sidebar, icon-collapsible, with a soft blue active-state pill

## Colors

A **blue system with a warm amber brand accent**: Signal Blue carries all system action; the warm family (amber/orange) is rationed to brand and emotion. Neutrals are cool-tinted, letting both accents read crisply.

### Primary
- **Signal Blue** (#2463EB): The only system color. Primary buttons, links, focus rings, active nav text, info/badge fills, chart line for the primary series. Derived `--primary-border` runs ~8% darker for a computed 1px button border.

### Secondary (the warm brand accent)
- **Warm Amber** (#F39C3C): The 小熊电器 brand voice. Sidebar logo mark (as an orange→amber gradient), AI assistant entry & welcome card, KPI icon chips, TOP-problem highlight, and the positive-energy chart palette. Used on ≤15% of any screen.
- **Hearth Teal** (#2A9D8F): The "good" signal — 好评率, positive sentiment series, success states.
- **Ember Red** (#E63946): The "bad" signal — 差评, 退货率, destructive states.

### Neutral
- **Paper White** (#FFFFFF): Page background and card surface.
- **Slate Ink** (#171F31): Foreground text. Always the full-contrast choice for primary text.
- **Cloud Gray** (#F3F4F6): Muted/secondary surface — sidebar background, secondary buttons, hover accents, chart grid.
- **Muted Slate** (#68707A): Secondary and placeholder text. Never used for primary content. Tuned to 4.5:1 contrast on both Paper White and Cloud Gray.
- **Hairline** (#DFE2E7): All borders and dividers.
- **Frost Pill** (#E0EAFF): Active sidebar nav background (`--sidebar-accent`), paired with Signal Blue text.

### Contrast Text Tiers (accessibility adaptation)
The world carries a small set of `-text` tiers used wherever a semantic color sits on a tinted soft surface — small text (≤13px) must clear 4.5:1 on its own fill:
- **`--brand-text`** (#AD5510): Warm Amber's readable text tier on `--brand-soft` / bright amber. Also the KPI brand numeral tier.
- **`--pos-text`** (#1A665A): Hearth Teal's readable text tier on `--pos-soft`.
- **`--neg-text`** (#B81F2D): Ember Red's readable text tier on `--neg-soft`.
The saturated DEFAULTs (#F39C3C / #2A9D8F / #E63946) stay the chart/badge fill and large-numeral voices; the `-text` tiers carry small text on tinted fills. The brand AI button uses Slate Ink text over its amber gradient (≥4.6:1 on both gradient stops) rather than white.

### Named Rules
**The Blue Is The System Rule.** Signal Blue is the only system default — primary buttons, links, focus rings, active nav. Never tint it with brand warmth; the moment it drifts toward violet or purple, it breaks both systems at once.

**The Orange Is The Heartbeat Rule.** Warm amber is reserved for brand moments and emotional signals — logo, AI entry, KPI highlights, positive chart energy. Used on ≤15% of any screen. Its rarity is the point.

## Typography

**Display Font:** Lark system sans (`LarkHackSafariFont`, `LarkEmojiFont`, `LarkChineseQuote`, `-apple-system`, `BlinkMacSystemFont`, `PingFang SC`, `Microsoft Yahei`, …)
**Body Font:** Same stack — a single-family system, sized and weighted for hierarchy, not decorative.

**Character:** A clean, neutral Lark-native sans. No decorative faces — this is a data dashboard where scan speed beats expression. Hierarchy comes from size, weight, and color (muted vs. foreground), not from font switching.

### Hierarchy
- **Display** (700, 24px, 1.2): KPI numerals only (总声量 12,860 条, 好评率 95.2%). Always `tabular-nums`.
- **Headline** (600, 20px, 1.3): Page titles (数据概览, 主题挖掘). Letter-spacing `-0.01em`.
- **Title** (600, 16px, 1.4): Card titles (声量趋势, 商品概览).
- **Body** (400, 14px, 1.5): Card descriptions, list rows, table cells. Muted variant (`--muted-foreground`) for anything secondary.
- **Label** (500, 12px, 1.4): Field labels, timestamps, micro-copy. Often muted. An 11px micro tier exists for header shop meta (官方店 / 产品部).

### Named Rules
**The Numerals Line Up Rule.** Every numeric readout uses `tabular-nums` — 12,860 and 1,286 must stack without jitter. Numbers are the product; alignment is respect.

**The Muted Means Secondary Rule.** If it's not the point of the screen, it's `--muted-foreground`. Full `--foreground` contrast is rationed to primary content, so the eye finds the numbers first.

## Layout

A **fixed sidebar + sticky header + scrollable content** app shell.

- **App shell:** left sidebar `16rem` wide (icon-collapsible to `3rem`, keyboard `⌘/Ctrl+B`), sticky header `56px` (`h-14`) with `backdrop-blur` + `bg-background/80`, and a flex-1 scrollable `<main>` hosting the routed page.
- **Content rhythm:** every page uses `p-4 lg:p-6` outer padding and `space-y-6` (24px) vertical rhythm between blocks.
- **Card grids:** KPI row `grid-cols-2 lg:grid-cols-4`, charts `lg:grid-cols-3` (a 2:1 span ratio), paired panels `lg:grid-cols-2`, footer stats `grid-cols-2 md:grid-cols-4`. Consistent `gap-4` (16px).
- **Responsive:** 1-col → 2-col at `lg`. Sidebar collapses to a mobile drawer below `md`; header hamburger appears at `md:hidden`. Chart cards stack full-width on small screens.
- **Sidebar nav:** one group, eight flat items, each `h-8`, icon `16px` + label; active item gets the Frost Pill background with Signal Blue text.

## Elevation & Depth

**Flat with tonal lift.** This system does not float on shadows. At rest, cards are flat Paper White with a 1px Hairline border and a whisper shadow (`0 2px 12px` black at **2%** opacity — barely perceptible). Depth is a *response to state*, not a resting property: hover overlays the surface with a 3% dark layer, press with 8% (`--elevate-1` / `--elevate-2`). The header is the one exception, earning its float with `backdrop-blur` over scrolling content.

### Named Rules
**The Flat At Rest Rule.** Surfaces are flat at rest — 1px hairline + ≤2% shadow. Elevation appears only as a response to state (hover 3%, press 8%, focus ring). If a resting surface needs a 5%-plus shadow, something else is wrong.

## Shapes

A **softly rounded, single-radius-family** language rooted at `--radius: 0.5rem`.

- Base radius `8px`; scale runs `4 / 6 / 8 / 12px`.
- **Cards** `rounded-xl` (12px). **Buttons / badges / inputs / nav items** `rounded-md` (6px). **KPI icon chips** `rounded-lg` (8px). **Brand marks** `rounded-md`. **Avatars** full-round.
- Borders are 1px Hairline everywhere except brand: buttons compute a border ~8% darker than their fill (`--primary-border`, etc.) so the edge reads on any surface.
- Form language is straightforward — no pill-shaped controls, no skewed/clipped silhouettes. Warmth comes from color and overlay, not geometry.

## Components

Components are shadcn/ui primitives restyled to the tokens above. Character: **warm and tactile** — rounded, cleanly bordered, with responsive dark overlays that make every clickable thing feel pressable.

### Buttons
- **Shape:** rounded-md (6px), min-height 36px (`min-h-9`), text-sm (14px) medium.
- **Primary:** Signal Blue fill, white text, 1px computed border (~8% darker). Standard action.
- **Secondary:** Cloud Gray fill, Slate Ink text, 1px computed border. Paired with primary on multi-action rows.
- **Ghost / Outline:** transparent fill; outline carries a 10%-black hairline. Ghost has a transparent border so toggling on a border never shifts layout.
- **Brand (AI primary):** `bg-gradient-to-r` orange-400 → amber-500, **Slate Ink text** (contrast ≥4.6:1 on both stops; white fails on amber), borderless, tiny shadow. Reserved for the AI assistant's primary call-to-action.
- **Hover / Focus:** hover = 3% dark overlay; press = 8%; focus-visible = 1px `ring-ring` ring. All via the shared `hover-elevate` / `active-elevate-2` system.

### Badges
- **Style:** rounded-md (6px), text-xs (12px) semibold, `whitespace-nowrap`.
- **Variants:** default (Signal Blue fill), secondary (Cloud Gray fill), destructive (Ember Red fill), outline (10%-black hairline). Status badges like 数据实时同步 combine an outline badge with a pulsing emerald dot.

### Cards / Containers
- **Corner Style:** rounded-xl (12px).
- **Background:** Paper White.
- **Shadow Strategy:** hairline border + 2% whisper shadow (see Elevation).
- **Internal Padding:** `p-6` (24px) header/content; compact KPI cards use `p-4` (16px).

### Inputs / Fields
- **Style:** transparent fill, 1px Hairline stroke, rounded-md (6px), height 36px (`h-9`), text-sm.
- **Focus:** border shifts to Signal Blue + a 3px `ring-ring/20` halo; hover pre-views the same blue border.
- **Error / Disabled:** destructive border/ring on `aria-invalid`; disabled at 50% opacity.

### Navigation
- **Style:** flat sidebar, icon `16px` + label, `h-8` items, rounded-md (6px). Active item: Frost Pill background, Signal Blue text, medium weight. Hover: Cloud Gray (`sidebar-accent` is the same warm-neutral family on hover). Collapses to icon rail with tooltips.

### AI Assistant Panel (signature)
A persistent right-hand sheet (Flyover panel) that is the platform's signature: quick-question chips (本周数据概览 / TOP3改进机会 / 退货率分析 / 生成周报), a markdown-rendered chat stream, and the orange-→-amber brand button as its entry. It lives in the app shell, not per-page — always reachable, warm against the blue system.

## Do's and Don'ts

### Do:
- **Do** use Signal Blue (#2463EB) for primary buttons, links, focus rings, and active nav.
- **Do** keep cards flat at rest — 1px Hairline border, ≤2% shadow — and respond to hover with a subtle dark overlay.
- **Do** use `tabular-nums` on every numeric readout.
- **Do** ration warm orange to brand moments (logo, AI entry, KPI highlights) and positive chart energy.
- **Do** render secondary text in Muted Slate, not full contrast.
- **Do** use the `-text` tiers (#AD5510 / #1A665A / #B81F2D) for small text sitting on tinted soft fills; keep saturated DEFAULTs for fills and large numerals.
- **Do** keep all copy in simplified Chinese and the text in the Lark system sans stack.

### Don't:
- **Don't** use purple/violet gradients or violet accents (the AI-tell palette) — use the warm family instead.
- **Don't** use bounce/elastic easing; decelerate smoothly.
- **Don't** push resting shadows above ~2% opacity.
- **Don't** set page or card titles above the dashboard scale (Display 24px / Headline 20px / Title 16px).
- **Don't** blend blue and orange into a single gradient — they are two distinct voices.
