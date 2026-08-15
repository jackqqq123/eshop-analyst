---
name: 小熊电器 · 客户原声洞察平台
description: 仓库吊牌语法的电商客户原声分析工具 —— 白棉黑尼龙，安全橙唯一强调
colors:
  primary: "#FF5A1F"
  primary-dark: "#C2410C"
  primary-hover: "#E14B14"
  primary-soft: "#FFE4D6"
  ink: "#141416"
  ink-2: "#5C5A55"
  ink-3: "#8C8982"
  bg: "#F3F2EF"
  card: "#FFFFFF"
  border: "#C9C5BE"
  neg: "#D84315"
  neg-soft: "#FBE5DB"
  pos: "#1F7A33"
  pos-soft: "#E6F4EA"
  warn: "#D97706"
  panel: "#141416"
  panel-2: "#1F1F22"
  panel-text: "#F3F2EF"
  fill-tint: "#F7F5F1"
  amber-bg: "#FFF1D6"
  amber-text: "#92400E"
rounded:
  default: "0px"
spacing:
  sm: "8px"
  md: "12px"
  lg: "16px"
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.ink}"
    rounded: "{rounded.default}"
    padding: "10px 14px"
  button-outline:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.default}"
    padding: "6px 10px"
  card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.default}"
  input:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.default}"
    padding: "6px 8px"
  badge:
    backgroundColor: "{colors.fill-tint}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.default}"
    padding: "2px 6px"
---

# Design System: 小熊电器 · 客户原声洞察平台

## Overview

**Creative North Star: "仓库吊牌语法 (The Stockroom Hang-Tag)"**

这个平台是一座不停工的仓库：每条客户原声都是入库的货物，每个改进机会都是挂在货架上的硬标签，每个数据源都贴着它真实的来源标签（真实 / 演示 / 人工）。界面拒绝"白底圆角卡片 KPI 后台"的行业默认——它是一套贴在仓库地面上的标签系统，让评委和产品经理第一眼就读出"这是真在落地的分析工具"。

地面是白棉（#F3F2EF）铺着细密的仓库格点，结构是黑尼龙（#141416）的粗线框与侧板；安全橙（#FF5A1F）是唯一强调色，只做三件事：高危/不可逆状态（危贴斜纹 45° 双色条）、强调填充、以及挂耳和危险标签。数字一律用等宽数据字，读起来像库存单。直角、粗线框、直引号标签（"…"）贯穿每个元素；每一张卡片都像贴在地上，靠边框和标签本身建立层级，而不是靠浮起的阴影。

**Key Characteristics:**
- 白棉地面 + 黑尼龙结构：浅色背景上永远是黑线框，深色面板上永远是白字。
- 安全橙是唯一的饱和强调，用在 P0、高危、强调填充与挂耳上；其余全部是墨灰阶。
- 直角（radius 0），粗线框（border-2 #141416）定义卡片与控件，细线框（border #C9C5BE）做内部小结构。
- 等宽数据字承载所有数字与 ID；中文正文用系统无衬线（PingFang SC / Microsoft YaHei）。
- 直引号（.quoted 伪元素）包裹标签、说明、来源徽标文案。
- 危贴斜纹（45° ink/orange 渐变条）是 P0 优先级、高危与不可逆状态的专属语言。
- 深度靠偏移+模糊的柔和阴影（0 2px 8px）回应状态；静态时是平的。

## Colors

仓库的两色世界：白棉地面配黑尼龙墨墨，安全橙是唯一的血。

### Primary
- **安全橙 Safety Orange** (#FF5A1F): 唯一强调色。用于 按钮实心填充、激活态、挂耳条、P0 斜纹、折线图主趋势。只做强调，不做大面积地面。
- **炭橙 Charred Orange** (#C2410C, `primary-dark`): 橙色文本在浅色背景上的可读版本（对比度 ≥4.5:1）。链接、机会分数字、soft 徽标文本用这个，不用 #FF5A1F。
- **橙火 Hover Orange** (#E14B14): 橙色按钮 hover。
- **橙雾 Orange Mist** (#FFE4D6, `primary-soft`): 橙色的浅色填充（激活菜单、soft 徽标底色）。

### Neutral
- **墨墨 Ink** (#141416): 一切结构。文字、粗线框、黑尼龙侧板、危贴斜纹的黑条。黑尼龙面板（panel / panel-2）即它的深色面。
- **墨水灰 Ink-2** (#5C5A55): 次要正文、表头标签。
- **墨雾 Ink-3** (#8C8982): 说明文字、占位、来源徽标灰态。
- **白棉 Cotton** (#F3F2EF): 全局地面；面板文字（panel-text）。
- **纸白 Paper** (#FFFFFF): 卡片与输入面。
- **亚麻线 Linen** (#C9C5BE): 细线框、分隔线、滚动条。
- **账页灰 Ledger** (#F7F5F1, `fill-tint`): 卡片表头、内嵌小盒、标签底色。
- **琥珀底 Amber Wash** (#FFF1D6) + **琥珀字 Amber Ink** (#92400E): 观察中/demo/警示类徽标（对比度 ≥4.6:1）。
- **危险红 Danger** (#D84315, soft #FBE5DB): 差评率、投诉数、未见效、高危。
- **安全绿 Good** (#1F7A33, soft #E6F4EA): 好评率、已验证、已见效、真实数据徽标。

### Named Rules
**The One-Accent Rule.** 每屏安全橙不超过约 10% 的面积；它只出现在强调填充、挂耳、危贴条与关键数值上。橙的稀有就是它的力量。

**The Hard-Label Rule.** 每个 KPI、每条效果曲线、每个数据来源都带一枚硬标签徽标（真实 / 演示 / 人工 / demo / auto）。来源是界面不可省略的一部分，绝不软化或模糊。

## Typography

**Display / Headline Font:** 系统无衬线（-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei"）加 font-bold/black —— 钢印感大写由字重承担，不引入衬线。
**Body Font:** 同上。
**Label / Data Font:** 等宽（"SF Mono", ui-monospace, "Cascadia Mono", Consolas, Menlo），`tabular` 类承载。

**Character:** 标题用粗黑系统字，像仓库吊牌上的钢印；数字与 ID 一律等宽，读起来像库存单号；标签类小字用直引号包裹，像货架上的手写签。

### Hierarchy
- **Display** (font-black, 17px 顶栏标题/品牌标): 页面顶栏标题、KPI 大数字的支撑。等宽数字用 26px font-bold。
- **Headline** (font-bold, 14px): 卡片标题、主题名。
- **Title** (font-bold, 13px): 区块小标题。
- **Body** (400, 13px): 全局正文。短行，无长段落排版需求。
- **Label** (600, 11px, quoted): 字段名、徽标、来源标注。

### Named Rules
**The One Type System Rule.** 全部用系统字族；不引入外来显示字体。展示强度由字重与大小承担，而不是换字体。

## Layout

全站是 220px 黑尼龙侧栏 + 自适应主区。主区地面带 22px 的细密仓库格点（radial-gradient dot）。内容以 3px 安全橙细线 + 4px 黑线（Topbar）和黑线框卡片组织，卡片间距 12px（gap-3），页边距 24px（px-6）。

响应式约定：KPI 行在桌面 6/5 列，≥xl 保持，中等屏 3 列，移动 2 列；图表区 xl 上 8/4 与 4/8 分栏，xl 以下全部单列堆叠；主题卡 1/2/3 列随断点；流程看板 1/2/5 列随断点。所有筛选栏 flex-wrap 换行。

## Elevation & Depth

默认平——标签是贴在库房地板上的，深度来自结构而非浮起。仅两处用阴影，且必须带偏移+模糊：
- **shadow-lift** (`0 2px 8px rgba(20,20,22,0.10)`): 模态框、卡片 hover、展开的主题卡。悬浮是状态的回应。
- 禁用硬偏移块阴影（如 4px 4px 0）——那是新粗野主义服装，不是本世界的深度系统。

### Named Rules
**The Flat-By-Default Rule.** 表面静止时是平的。阴影只在状态变化（hover、模态、展开）时出现，且永远是柔和偏移阴影。

## Shapes

全局直角（radius 0）。矩形是唯一的形状：卡片、输入、按钮、标签、徽标、进度条轨道都是方角。进度条、状态点、色块一律方形。圆角胶囊被拒绝；小圆点装饰也改成小方块。

边框是定义形状的主要工具：卡片/控件用 2px 墨线（border-2 border-ink），内嵌小盒用 1px（border border-ink），表格行分隔用 1px 20% 透明度墨线。危险斜纹（`bg-hazard`，45° 双色 repeating-linear-gradient）是专属几何：P0 标签、危险提示、强调挂耳。

### Named Rules
**The Square Rule.** 本世界没有圆角。任何新元素要么方角矩形，要么不存在。

## Components

### Buttons
- **Shape:** 直角矩形（radius 0）。
- **Primary（实心）:** 安全橙填充 + 墨字 + font-bold（`bg-primary text-ink font-bold`），hover `bg-primary-hover`。它像仓库里按下去就响的橙色按钮。
- **Secondary / Outline:** 白底 + 2px 墨线框（`border-2 border-ink`），hover 边框转 `border-primary` 且文字转 `text-primary-dark`。
- **Ghost / Text:** 无框文字链接，hover 转 `text-primary-dark`。

### Chips / Badges / Tags
- **Style:** 方形硬标签，1px 边框或纯色底，直引号包裹文字（`quoted`）。不是圆角胶囊。
- **State:** 危险 = 危贴斜纹（P0）；强调 = 安全橙实心；来源 = 绿「真实」/琥珀「演示」/灰「人工·已编辑」；状态 = 账页灰/琥珀/绿/红按语义。
- **Keyword tags:** `border border-ink bg-[#F7F5F1]` 方形小签。

### Cards / Containers
- **Corner Style:** 直角。
- **Background:** 纸白 #FFFFFF；表头带/内嵌盒用账页灰 #F7F5F1。
- **Shadow Strategy:** 静止无阴影；hover/模态用 shadow-lift。
- **Border:** 2px 墨线（结构）；内部细分用 1px 墨线。
- **Internal Padding:** 14-16px（p-3.5 / p-4）；表头 px-3.5 py-2。
- **Hanging Tab:** 卡片顶部可选 4-5px 安全橙挂耳条（absolute top 条），主题卡/KPI 卡/侧栏品牌共用。

### Inputs / Fields
- **Style:** 白底 + 2px 墨线（`border-2 border-ink`），直角，caret 墨色。
- **Focus:** 全局 focus-visible 2px 墨色描边；输入框不额外发光。
- **Select:** appearance-none + 自定义挂耳（橙色图标块 / 细箭头）。

### Navigation（黑尼龙侧栏）
- **Style:** #141416 面板，2px 深一档的边框分隔；激活项白底墨字 + 左侧 3px 安全橙竖条，图标转橙；分组标题用直引号 + 大字距小字（tracking-[0.18em]）。
- **Mobile:** 侧栏固定 220px，无抽屉（本项目为演示内网工具）。

### 来源徽标 Source Badges（签名组件）
每个 KPI、每条效果曲线、每个数据来源都挂硬标签：绿「真实」/ 琥珀「演示」/ 灰「人工」/「demo」/「auto」。它把"数据诚实"做成可见的系统语言。

## Do's and Don'ts

### Do:
- **Do** 用等宽数据字（`tabular`）承载所有数字、ID、占比、评分。
- **Do** 用直引号（`.quoted`）包裹标签、说明、来源文案——它是本世界的标点。
- **Do** 把安全橙留给强调：实心按钮、挂耳、P0 斜纹、关键数值（可读用 `primary-dark`）。
- **Do** 用 2px 墨线框定义卡片与控件，1px 墨线做内部细分。
- **Do** 在 hover/模态用 shadow-lift（偏移+模糊）回应状态。
- **Do** 给每个 KPI/效果曲线/数据来源挂来源徽标。

### Don't:
- **Don't** 用圆角或圆角胶囊——本世界全是方角。
- **Don't** 用硬偏移块阴影（如 4px 4px 0）——那是新粗野主义，不是这里。
- **Don't** 在浅背景上用 #FF5A1F 做正文——用 `primary-dark`（#C2410C）保可读性。
- **Don't** 把安全橙涂满大区域——每屏橙色是稀有强调。
- **Don't** 用渐变文本、玻璃模糊或 emoji 图标代替本世界的硬标签与实心图标。
- **Don't** 让演示数据冒充真实回测——来源徽标永远在场。
