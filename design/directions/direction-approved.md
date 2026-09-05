# 方向展示记录 · direction-approved 前置

## 三方向已产出（真实数据 · 1440×900 · Playwright 截图）

| 方向 | 文件 | 截图 | 一句话 |
|---|---|---|---|
| A · 工作台 Studio Deck | `design/directions/A-studio-deck.html` | `A-studio-deck.png` | 安静编辑级仪表：蓝系统 + 琥珀限量，靠**排印/留白/层级**取胜 |
| B · 观测站 Field Notes | `design/directions/B-field-notes.html` | `B-field-notes.png` | 纸感叙事报告：编辑导语 + 图注 + 证据原声引文 + AI 策展批注 |
| C · 舱 Copilot Cockpit | `design/directions/C-cockpit.html` | `C-cockpit.png` | 一站式仪表舱 AI 驾驶：暖琥珀接管系统、指标巨像、底部领航条 |

## 用户选择（原话）
> 用户：「方向C」  （2026-09-05）

**选定方向：C · 舱 Copilot Cockpit** —— 一站式仪表舱 AI 驾驶：暖琥珀接管系统、指标巨像、底部领航条。
展示的三版截图路径：`A-studio-deck.png` / `B-field-notes.png` / `C-cockpit.png`。

## 落地承诺（进入主干执行）
把方向 C 落地进真实 `frontend/src`（React 19 + Vite + Tailwind + ECharts）：
1. 主题 token 重构（tailwind.config.ts + styles.css + chartColors.ts）→ C 的暖琥珀系统 + 暖炭底 + 蓝降级冷点缀。
2. App 外壳重构（App.tsx + 新的 Dock 侧栏 + Topbar→compact topmini + 底部 Navy 领航条替代右侧 AI 面板）。
3. Overview 重做成 C 的签名屏（指标巨像 + 信号环 + mini KPI + 主题上浮 sheet），保留真实数据 + 数据诚实徽标/口径。
4. 共享组件（Card/KpiCard/Badge/PriorityTag/StatusTag）重主题，让其余 16 页自动继承 C 的世界。
5. build 通过 + Playwright 截图验证。

## 落地完成（2026-09-05）

方向 C 已落地进真实 `frontend/src`（React 19 + Vite + Tailwind + ECharts），全站 17 路由均继承 C 世界：

**token 层** — `tailwind.config.ts` / `styles.css` / `lib/chartColors.ts`：暖琥珀接管系统（`primary` remap 到 #F0A24A 系列 + 新增 `primary.ink` #1A1512 确保琥珀上深字 ≥4.5:1）；暖炭底 `bg` #16130F / `card` #1F1B15 / `panel` #262019；发丝 `border` #312A20；新增 `blue` 冷点缀；语义 `pos` #37A083 / `neg` #E06A54（暗底亮档）；`brand.soft/text` 保持。放射线/圆角/阴影 remap 到暗色世界。

**外壳** — `App.tsx`：左 `IconDock`（56px 图标坞 + 激活琥珀条 + 移动抽屉）+ 顶部 `Topbar` 改 compact topmini + 底部 `NavyBar`（暖琥珀 AI 领航条，会话上浮 sheet，替代原右侧 AssistantPanel）。删除 `Sidebar.tsx` / `AssistantPanel.tsx`。NavyBar/IconDock 为新增组件。

**Overview** — 重做成 C 签名屏：中央「指标巨像」琥珀信号环（真数据 `complaint_count` 466/占比 42.3%）+ 右侧 mini KPI 列（总原声/投诉数/主题数/改进建议/闭环完成率）+ 底部三张上浮 sheet（高频主题/情感分布/品类声量）+ 诚实徽标。真实数据加载（overview/top10/metricsOverview）保持。

**共享组件** — `components/ui/index.tsx`：KpiCard/Badge/PriorityTag/StatusTag tone 映射 remap 到暗色世界（brand→amber 主、-soft 暗底、-text 亮档）。Card 自动继承。

**接线修复** — 全站补 `bg-card` 到无背景 input/select/textarea（Settings/StoreAdmin/LLMSetupModal/ImprovementTracking/DataEntry/Integrations）；`bg-primary text-white` → `text-primary-ink`（8 文件，琥珀上白字对比失效）；ECharts visualMap/`#fff` 边框重扫到暗色（SkuTopicReport/Opportunities/StoreAdmin/EffectCurves/DataFlow）。

**验证** — `tsc --noEmit` 通过；`pnpm build` 通过；playwright 截图 overview/topics/opportunities/sku-topic-report/data-entry/reports/improvement-tracking/decisions/settings/store-admin/integrations/tech-docs 均无 console/page error，C 世界一致。
