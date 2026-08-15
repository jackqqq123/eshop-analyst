# 小熊电器「客户原声分析与产品改进挖掘」开发 PRD v2.1（多店铺·双轨度量·改进跟踪）

> 项目代号：eshop-analyst
> 版本：v2.1（开发版，评审后修订）
> 日期：2026-08-15
> 撰写：requirement-analyst（基于 12 条产品改进建议 + 项目调整方案 + 真实订单数据样例）
> 状态：待开发排期
> 目标读者：senior-programmer（开发）、project-manager（排期）、评审

---

## 1. 文档信息与关联

| 项 | 内容 |
|---|---|
| 文档定位 | **开发版 PRD**，在现有已实现基础上增量扩展。用户拍板：增量扩展 v2.0；评审后按「项目调整方案」修订为 **v2.1** |
| 上游输入 | 12 条产品改进建议；**项目调整方案**（§3）；**真实订单数据样例**（淘宝 2026-07/08 订单导出，280 行/19 列）；现有 `docs/PRD.md`（v1.0）、`docs/m2-blueprint-spec.md`（M2）、`docs/prd-spec.md`、`docs/implementation-status.md` |
| 基线 | 代码：`app/models/`（9 ORM 表）+ `app/api/routers/`（8 router）+ `scripts/` + 前端 7 页；数据：1524 原始 → 1101 去重 → 451 投诉 → 6 主题 → 26 机会 → 8 建议 |
| 与 v2.0 的关系 | v2.0（上一稿）的模块重新编排为「数据录入 / 店铺商品页 / 主题挖掘 / 改进机会 / 改进跟踪 / 效果曲线 / 技术文档」结构；新增技术文档功能、数据录入模块重构、改进建议与闭环跟踪合并为「改进跟踪」 |
| 与 M2 spec 关系 | 采纳 M2 底座：`import_templates`、`voices.order_no`、`refund_orders`、报告节奏、社媒字段。冲突处以本 PRD 为准 |

**两条结构性改动（贯穿全文）**：
- **新增「店铺（store）」实体**：全量数据（原声/订单/指标）按店铺归属，所有分析/报表/权限按店铺切分（店 = 电商多店铺，已拍板）。
- **新增「订单 + 体验指标」数据域**：`orders`（退货率分母）+ 评价评分（好评率分子），与投诉聚类并列，构成「问题挖掘 + 体验度量」双轨。

**真实订单数据基线（v2.1 新采）**：
- 来源：`my-wiki/datahub/xiaoxiong/output/淘宝/小熊电器官方店/order/2026-07.csv + 2026-08.csv`
- 结构：19 列，**子订单行粒度**（1 父订单可拆 N 行子订单，每行对应一个商品），`商品链接` 含 `item.htm?id=<product_id>`（与语音原声 `product_id` 对齐）
- 统计：280 行 / 5 商品 / 1 店铺 / 日期 07-02~08-15；**退货率 退款成功 25/280=8.9%，含退款中 41/280=14.6%**
- **店铺名不一致实证**：订单 CSV 店铺名「小熊电器官方店」vs 语音 CSV「小熊电器官方旗舰店」——同一店铺两种写法，店铺归并规则必须有（见 F1/R-V2-2）

---

## 2. 背景与目标

### 2.1 目标指标

| 目标 | 成功指标（可测） |
|---|---|
| G-V2-1 多店铺管理 | ≥2 店铺可建、数据按店铺隔离；产品经理/部门经理/门店店长按店铺集过滤 |
| G-V2-2 数据录入 | 评论/订单两类数据可人工上传（含字段校验 + 过程可视化）；自动获取 API 可配置（暂不开发） |
| G-V2-3 店铺/商品页 | 数据导入后自动生成店铺页/商品页（常规字段自动填充 + 人工补充 + 改进机会） |
| G-V2-4 双轨度量 | 好评率/中评率/差评率/退货率按店铺·产品·时间窗可查；退货率进入机会分与建议 |
| G-V2-5 改进跟踪 | 建议列表（分页/搜索/模态框流转）+ 闭环流程视图同功能两视图；效果曲线独立页签 |
| G-V2-6 技术文档 | 数据结构 + 开放接口文档可访问，供扩展/项目写作 |
| G-V2-7 效果可验证 | 措施落地后按观察窗自动出效果判定（时效性） |

---

## 3. 项目调整方案（v2.1 范围主线）

用户评审后的调整方案，是 v2.1 的功能骨架：

| # | 调整项 | 本文对应 |
|---|---|---|
| 1 | **技术文档功能**：暴露数据结构和开放接口，用于项目写作（数据获取扩展接口、对外接口均写入） | F4、模块 A |
| 2 | **数据录入模块**：输入类型分 评论数据/订单数据；输入方式分 人工录入（Excel/CSV 上传 + 数据处理过程可视化：接入→聚类→机会→建议→闭环）/ 自动获取（可配置 API，千牛/淘宝/京东/拼多多开放平台，**暂不开发**，可后续扩展入技术文档）；需字段校验 | F3、模块 B |
| 3 | **自动生成店铺、商品页面**：常规字段从数据获取，其他信息人工编辑补充，显示该店铺/商品相关改进机会 | F5、模块 B |
| 4 | **主题挖掘**：按店铺/产品筛选；更多时间维度统计（1 月/7 天/自定义）；localStorage 记录筛选偏好；点击商品跳转对应商品页 | F6、模块 C |
| 5 | **改进机会**：增加退货率统计维度；按店铺/产品筛选；时间维度（1 月/7 天/自定义）；localStorage 记录 | F7、模块 C |
| 6 | **改进跟踪**（改进建议 + 闭环跟踪合并为同一功能两视图）：列表视图（原改进建议：分页/搜索/点击模态框流转）+ 流程视图（原闭环跟踪：基于改进建议） | F8、模块 D |
| 7 | **效果曲线独立页签**：按产品筛选；时间维度（1 月/7 天/自定义） | F9、模块 D |

---

## 4. 用户与角色

| 角色 | 数据范围 | 关注点 | 核心场景 |
|---|---|---|---|
| **门店店长（新增）** | 本店铺 | 本店好评率/退货率/TOP 问题 | 看本店效果曲线、单品归因、派发本店改进 |
| **部门经理（新增）** | 所辖多店铺 | 跨店对比、优先级、周报 | 对比多店好评率/退货率，挑重点店改进 |
| **产品经理（新增）** | 所辖多店铺/多产品 | 商品归因、优先级、闭环效果 | 商品页归因 + 优先级行动清单 + 效果曲线验证 |
| 客服组长/主管经理 | 店铺内 | 高频问题、话术、周报 | 沿用 v1.0 |
| 品控团队 | 店铺内 | 严重度、退货根因 | 沿用 v1.0 + 退货率维度 |
| 客服数据运营 | 店铺内 | 数据沉淀、量化口径 | 数据录入 + 过程可视化 + 批次审计 |

---

## 5. 功能需求明细

> 优先级：**P0** = v2.1 演示/交付必须；**P1** = 提升完整性；**P2** = 试点期/后置。
> 标注：`新增` = v2.1 提出；`扩展` = 现有基础上增强；`沿用` = 采纳 M2 或 v1.0。

### 模块 A · 多店铺 · 技术文档 · 产品跨度

#### F1 多店铺管理（P0，新增）

- **店铺实体** `stores`：手工创建，或导入时按「店铺名称」自动归并建店。
- **店铺名归一化（关键，实证风险）**：订单 CSV「小熊电器官方店」vs 语音 CSV「小熊电器官方旗舰店」实为同一店铺。归并规则：去除「旗舰/官方/专卖」等修饰词后的核心名 + 平台维度对齐；首次归并需人工确认，确认后写 `stores` 映射缓存（`store_aliases`）。
- **店铺成员/角色** `store_members`：`product_manager` / `department_manager` / `store_manager` / `operator`，一人可绑多店。
- **数据边界（store scope）**：分析接口增加 `store_id` 过滤 + 后端按用户店铺集强校验。
- **全局店铺切换器**：前端顶部，切换后所有页面数据随之过滤。
- **接口**：`app/api/routers/stores.py` —— 店铺 CRUD / 成员管理 / `/current`（可访问店铺集）。**P0**。

#### F2 产品统计时间跨度（P1，新增）

- `product_settings`：每产品配置 `stats_start_date`（默认上架/首次数据日）+ `stats_window_days`（默认 30/90/自定义）+ `use_custom_window`。报表/指标/机会时间窗按此覆盖全局默认。**P1**。

#### F3 数据录入模块（P0，新增，核心）

- **输入数据类型**（二选一/多选）：
  1. **评论数据**（评价/问大家/咨询原声 → `voices`）
  2. **订单数据**（订单/子订单 → `orders`）
- **输入方式**（二选一）：
  1. **人工录入（Excel/CSV 上传）**：
     - 上传 → **字段校验**（必填/格式/范围，校验失败返回行级错误清单，可下载错误行）→ 导入批次（原始/通过/失败/入库计数）。
     - **数据处理过程可视化**：导入后展示完整管线节点：**数据接入 → 聚类分析 → 机会量化 → 建议生成 → 闭环验证**，每节点状态/批次/耗时/计数（详见 F10）。
  2. **自动获取（可配置 API）**：
     - 支持配置 千牛/淘宝/京东/拼多多 等开放平台接口（连接器注册，含授权/端点/字段映射）。
     - **本版本暂不开发真实调用**，仅提供连接器配置界面 + 注册表 + 文档说明；后续扩展真实实现时**扩展接口写入技术文档**（F4）。
- **模板**：预置 淘宝订单模板（19 列，见 §7）、评论模板（沿用 M2 `import_templates`）。任意 CSV/Excel 可自定义字段映射并保存为模板。
- **字段校验规则**（示例）：订单必填 `订单编号/子订单编号/商品链接(抽 product_id)/下单日期/商品退款状态`；日期格式 YYYY-MM-DD；金额/数量数值；退款状态枚举映射 `未退款→none / 退款中→pending / 退款成功→refunded`。
- **接口**：`app/api/routers/imports.py`（扩展）+ `app/api/routers/integrations.py`（连接器）：
  - `GET /api/imports/templates` / `POST /api/imports`（上传+校验+导入） / `GET /api/imports/batches`
  - `GET/POST /api/imports/connectors`（API 连接器配置，仅配置不调用） / `GET /api/imports/connectors/{id}`（文档）
- **前端**：`DataEntry.tsx`（新增页面，核心）：类型切换（评论/订单）→ 上传/配置 → 字段校验结果 → 过程可视化管线。**P0**。

#### F4 技术文档功能（P1，新增）

- **定位**：暴露**数据结构 + 开放接口**，供项目写作（报告/方案/README）与后续扩展（自动获取 API 扩展、对外接口）。
- **内容**：
  1. **数据结构文档**：各表 schema（stores/orders/voices/…）自动生成 Markdown/HTML，含字段/类型/枚举/说明。
  2. **开放接口文档**：`/api/*` 路由清单（方法/路径/入参/出参示例），含 OA 对外 webhook、数据获取扩展接口预留。
- **实现**：后端以 OpenAPI（FastAPI 自带）为源，生成静态文档页 + 数据结构页；前端 `TechDocs.tsx` 只读展示。
- **接口**：`GET /api/docs/data-schema`（数据结构）、`GET /api/docs/openapi.json`（接口文档，FastAPI 内置）。
- **前端**：`TechDocs.tsx`（新增页面，Sidebar 入口「技术文档」）。**P1**。

### 模块 B · 店铺/商品页 · 数据域

#### F5 自动生成店铺、商品页面（P0，新增）

- **自动生成**：数据导入后自动生成 店铺页 与 商品页：
  - **店铺页**：店铺名/平台/数据批次/所属改进机会清单（该店机会聚合）。
  - **商品页**：常规字段从数据获取（商品名/图片链接/链接/product_id/店铺/单价区间/销量/好评率/退货率/统计跨度），**其他信息人工编辑补充**（规格/定位/负责人/备注），显示**该商品相关改进机会**（机会卡 + 建议）。
- **编辑**：商品/店铺补充字段可人工编辑（`PATCH /api/products/{pid}` / `PATCH /api/stores/{sid}`）。
- **页面关系**：全站任意商品名/商品 ID 可点击 → 跳转对应商品页；店铺名 → 跳转店铺页。
- **接口**：
  - `GET /api/products`（列表，store/product 过滤）、`GET /api/products/{pid}`（聚合：基本信息 + 指标 + 改进机会）
  - `GET /api/stores/{sid}`（聚合：店铺信息 + 商品列表 + 改进机会）
  - `PATCH /api/products/{pid}` / `PATCH /api/stores/{sid}`（补充字段编辑）
- **前端**：`StorePage.tsx` / `ProductPage.tsx`（新增页面，动态路由）。**P0**。

#### F6 订单与体验指标数据域（P0，新增）

- **`orders` 表**：按真实 19 列淘宝导出建模（子订单行粒度，见 §7）。导入见 F3。
- **退货率**：`refunded / total`（按店铺×产品×时间窗），含「含退款中」口径展示。
- **好评率**：评价类原声 `star_rating`（1-5）→ 好评率（4-5 星）/中评率（3）/差评率（1-2）。
- **指标快照** `metric_snapshots`：`good_review_rate / mid_review_rate / bad_review_rate / return_rate / complaint_rate / topic_share`，按日/周快照，供趋势与时效验证。
- **接口**：`app/api/routers/metrics.py`：
  - `GET /api/metrics/overview`（好评率/退货率等，store/product/时间窗过滤）
  - `GET /api/metrics/trend`（时序，`window=1m|7d|custom`）
- **前端**：概览 KPI + 商品页指标卡 + 效果曲线页签。**P0**。

### 模块 C · 主题挖掘 · 改进机会（筛选增强）

> 共同约定（F6/F7 均适用）：
> - **筛选**：按店铺、产品筛选。
> - **时间维度**：`window=1m（近 1 月）| 7d（近 7 天）| custom（自定义起止）`，接口支持。
> - **localStorage 持久化**：用户当前 店铺/产品/时间维度 筛选偏好写入 localStorage，刷新/回访保留。
> - **跳转**：商品可点击跳转对应商品页。

#### F6 主题挖掘（扩展，P0）

- 现有主题聚类结果（主题卡：关键词/声量占比/情感/趋势/商品分布）之上：
  - 按店铺/产品筛选（`GET /api/topics?store_id=&product_id=&window=`）。
  - 时间维度统计：主题声量/占比/趋势支持 1 月/7 天/自定义。
  - localStorage 记录当前筛选偏好。
  - 主题卡内商品分布条目可点击 → 跳转商品页。
- **接口**：扩展 `GET /api/topics`（store/product/window 过滤 + trend 支持 window）。**P0**。

#### F7 改进机会（扩展，P0）

- 在 7 因子机会分（frequency×impact×severity×trend×solvability×exposure×**return_rate**）基础上：
  - **增加退货率统计维度**：机会卡展示该机会关联商品退货率及变化；`return_rate_score` 进机会分。
  - 按店铺/产品筛选；时间维度 1 月/7 天/自定义；localStorage 记录。
  - 机会关联商品可跳转商品页。
- **接口**：扩展 `GET /api/opportunities`（store/product/window/type 过滤；返回 `return_rate_score`/`exposure_score`）。**P0**。

### 模块 D · 改进跟踪 · 效果曲线 · 优先级 · 闭环

#### F8 改进跟踪（合并「改进建议」+「闭环跟踪」，P0，重构）

> 改进建议与闭环跟踪**同一功能（改进跟踪）的不同视图**，共享 `suggestions` 数据模型。

- **列表视图（原「改进建议」）**：
  - 按 店铺/产品/状态/优先级 筛选；**分页**（后端分页，page/size + 总数）；**搜索**（标题/问题描述关键词）。
  - 点击记录 → **模态框**：详情 + **状态流转**（draft→reviewed→approved→implemented→closed；闭环任务同步），可编辑证据/量化目标/优先级依据。
- **流程视图（原「闭环跟踪」）**：基于改进建议的 PDCA 流程视图（任务卡/时间线/效果曲线入口），任务挂建议、效果曲线从建议进入。
- **接口**：
  - 扩展 `GET /api/suggestions`：分页（page/size/total）、搜索（`q`）、store/product/status/priority 过滤。
  - `PUT /api/suggestions/{sid}`：状态流转（复用，模态框提交）。
  - `GET /api/closed-loop/effects?suggestion_id=`：流程视图效果。
- **前端**：`ImprovementTracking.tsx`（合并页面，顶部视图切换：列表/流程）+ 模态框组件。原 `Suggestions.tsx`/`ClosedLoop.tsx` 并入。**P0**。

#### F9 效果曲线（独立页签，P0，新增）

- **独立页签**，按**产品**筛选，时间维度 1 月/7 天/自定义（localStorage 记录）。
- **内容**：该产品 好评率/中评率/差评率/退货率/投诉声量占比 时序曲线 + **措施落地时间线**（闭环任务落地日竖线）+ 观察窗判定（`effect_verdict`）。
- **即「七日环评趋势」产品化**：近 7 日评价标签趋势 + 退货率 + 声量，叠加措施线判断是否生效。
- **接口**：`GET /api/metrics/trend?product_id=&window=&landmarks=`。
- **前端**：`EffectCurves.tsx`（新增页面/页签）。**P0**。

#### F10 数据处理过程可视化（P0，新增，并入数据录入）

- **管线节点**：数据接入 → 聚类分析 → 机会量化 → 建议生成 → 闭环验证，每节点展示 状态/批次/耗时/计数。
  - 数据接入（各通道来源/原始/通过/入库数）→ 清洗去重 → 情感二次打标（投诉捞回）→ 主题聚类（主题数/覆盖率）→ 机会评分（机会数）→ 建议生成（建议数）→ 闭环验证（任务/判定）。
- **入口**：数据录入上传后自动展示管线推进；也可从全局「数据处理流程」进入查看历史批次。
- **接口**：`GET /api/dataflow`（聚合各节点最新批次状态）。
- **前端**：`DataFlow.tsx`（SVG 泳道图 + 节点卡片，点击看明细/日志）。**P0**。

#### F11 优先级排序（P0，新增/扩展）

- 建议优先级综合：`priority_score = 0.3×机会分(含退货率) + 0.25×趋势恶化 + 0.2×退货率 + 0.15×好评率影响 + 0.1×可解决性` → P0/P1/P2 + `priority_basis`（依据可展开）。
- **行动清单视图**：按店铺过滤，待处理建议按 priority_score 排序，每条带依据 + 「推送到 OA」。
- **接口**：扩展 `GET /api/suggestions` 返回 priority_score/basis；`GET /api/decisions/action-list`。
- **前端**：`Decisions.tsx`（新增页面：「优先级决策」行动清单）。**P0**。

#### F12 反馈闭环：OA 对接 + 对外接口（P1，新增）

- **OA 配置**：webhook/token/推送模板；建议/闭环任务 → OA 工单（含证据原声、量化目标、负责人）。
- **对外接口**：`POST /api/integrations/oa/push`（推送）、`POST /api/integrations/webhook`（OA 回调，token 鉴权 + 幂等，更新状态）、`GET /api/integrations/push-logs`（审计）。
- **技术文档联动**：对外接口写入 F4 技术文档。
- **数据模型**：`suggestions` 加 `oa_ticket_no`/`pushed_at`；`integrations_logs` 表。
- **前端**：`Integrations.tsx`（OA 配置 + 接口测试 + 推送日志）。**P1**。

---

## 6. 页面清单（新增 10 页 + 扩展 5 页）

| # | 页面 | 类型 | 路由 | 内容要点 |
|---|---|---|---|---|
| 1 | 概览 | 扩展 | `/` | 全局店铺切换器 + 店铺级 KPI（声量/好评率/退货率/TOP 问题） |
| 2 | **数据录入** | 新增 | `/data-entry` | 评论/订单类型切换 · 上传/API 配置 · 字段校验结果 · 过程可视化管线 |
| 3 | **店铺页** | 新增 | `/stores/:id` | 店铺信息（自动+人工补充）+ 商品列表 + 该店改进机会 |
| 4 | **商品页** | 新增 | `/products/:id` | 商品常规字段（自动）+ 补充信息（人工编辑）+ 指标卡 + 改进机会 |
| 5 | 主题挖掘 | 扩展 | `/topics` | 店铺/产品筛选 · 时间维度（1月/7天/自定义）· localStorage · 商品跳转 |
| 6 | 改进机会 | 扩展 | `/opportunities` | 退货率维度 · 店铺/产品筛选 · 时间维度 · localStorage · 商品跳转 |
| 7 | **改进跟踪** | 合并 | `/improvements` | 列表视图（分页/搜索/模态框流转）+ 流程视图（闭环）切换 |
| 8 | **效果曲线** | 新增 | `/effect-curves` | 按产品筛选 · 时间维度 · 好评/退货/声量曲线 + 措施落地线 |
| 9 | **优先级决策** | 新增 | `/decisions` | PM「先改什么」行动清单（综合优先级 + 依据展开 + 推 OA） |
| 10 | **反馈对接** | 新增 | `/integrations` | OA 配置 + 对外接口测试 + 推送日志 |
| 11 | **技术文档** | 新增 | `/tech-docs` | 数据结构 + 开放接口文档（自动生成） |
| 12 | **店铺管理** | 新增 | `/store-admin` | 店铺 CRUD + 成员角色管理 + 店铺名归并确认 |
| 13 | **产品统计配置** | 新增 | `/product-settings` | 每产品统计时间跨度配置 |
| 14 | 报告中心 | 扩展 | `/reports` | 周/月/专题 + 体验指标（好评率/退货率）+ 归档对比 |
| 15 | 设置 | 扩展 | `/settings` | 沿用 + 新增项 |

---

## 7. 数据模型（v2.1 增量）

> 现有 9 表不动；「新增」= v2.1 提出；「扩展」= 现有表加字段；M2 底座（`import_templates`/`refund_orders`/`review_meetings`/社媒字段）采纳。

### 7.1 新增表

**stores（店铺）+ store_aliases（店铺名归并缓存）**
```ts
stores: { id, store_id: string unique, store_name: string,
  platform: 'tmall'|'jd'|'douyin'|'other', owner: string|null,
  status: 'active'|'disabled', created_at, updated_at }
store_aliases: { id, store_id FK(stores), alias: string unique, source: string, confirmed: bool }
// 归并：导入时按核心店名(去修饰词)匹配，未确认写入 aliases 待人工确认（F1）
```

**store_members（店铺成员/角色）**
```ts
{ id, store_id FK, user_id, display_name,
  role: 'product_manager'|'department_manager'|'store_manager'|'operator',
  is_admin: bool, created_at }  // 唯一 (store_id, user_id)
```

**orders（订单数据，退货率分母，按真实淘宝导出建模）**
```ts
{ id,
  order_no: string,           // 父订单编号（一个父订单可拆多行子订单）
  sub_order_no: string unique,// 子订单编号（每行一个商品）
  channel: string, store_id FK(stores),
  product_id: string,         // 从 商品链接 item.htm?id=<id> 解析
  product_title: string, sku_name: string|null,   // 颜色分类
  order_date: date, quantity: int, unit_price: numeric,
  total_amount: numeric,      // 订单实付款
  refund_status: 'none'|'pending'|'refunded',     // 未退款/退款中/退款成功
  order_status: string|null,  // 交易状态原文（交易成功/待发货/…）
  batch_id, source_key, raw_json, created_at, updated_at }
// 索引：store_id+order_date, product_id, refund_status, order_no
```

**product_settings（产品统计配置）**
```ts
{ id, product_id: string unique, store_id FK(stores),
  stats_start_date: date|null, stats_window_days: int,
  use_custom_window: bool, notes: text|null, created_at, updated_at }
```

**metric_snapshots（体验指标快照）**
```ts
{ id, store_id FK, product_id: string|null, topic_id FK|null,
  metric_type: 'good_review_rate'|'mid_review_rate'|'bad_review_rate'|'return_rate'|'complaint_rate'|'topic_share',
  metric_date: date, value: numeric, base_count: int,
  source: 'auto'|'manual'|'demo', created_at }
// 唯一 (store_id, product_id, topic_id, metric_type, metric_date)
```

**integrations_logs（OA 推送/回调审计）**
```ts
{ id, direction: 'push'|'callback', target: 'oa'|'webhook',
  suggestion_id FK|null, task_id FK|null, oa_ticket_no: string|null,
  payload: json, status: string, created_at }
```

### 7.2 现有表扩展

| 表 | 新增字段 | 说明 |
|---|---|---|
| `voices` | `store_id`（String，店铺归属，经 store_aliases 归并） | F1 |
| `voices` | `star_rating`（Int 1-5，评价类原声） | 好评率 |
| `voices` | `order_no`/`interaction_count`/`social_meta`/`verify_status` | M2 采纳 |
| `opportunities` | `return_rate_score`（Numeric(4,3)）、`exposure_score`/`opportunity_type` | F7 / M2 |
| `suggestions` | `store_id`、`priority_score`/`priority_basis`、`oa_ticket_no`/`pushed_at`、`evidence_voice_ids`/`evidence_texts`/`quantified_target` | F8/F11/F12 + v1.0 M1 |
| `closed_loop_tasks` | `measure_landed_date`/`effect_window_days`/`effect_metric`/`effect_verdict` | F9 时效验证 |

---

## 8. 数据处理流程（可视化 + 双轨）

```
数据录入（F3）
 ├─ 人工：评论/订单 CSV 上传 → 字段校验 → 导入批次
 └─ 自动：API 连接器配置（千牛/淘宝/京东/拼多多，暂不开发 → 技术文档预留）
        ▼
  数据接入 → 清洗去重 → 情感二次打标（投诉捞回）──问题挖掘轨──► 主题聚类
        ▼                                                      │
  订单(orders) → 好评率/退货率/差评率指标（metric_snapshots）──体验度量轨──┘
        ▼
  机会评分（7因子 含退货率/曝光）→ 建议生成（证据+量化目标）→ 优先级行动清单
        ▼
  改进跟踪：列表视图（分页/搜索/模态框流转）│ 流程视图（闭环 PDCA）
        ▼
  效果曲线页签（F9）→ 时效判定（有效/无效/待观察）→ OA 反馈闭环（F12 对外接口）
```

- **可视化**：F10 数据流程页把「数据接入 → 聚类分析 → 机会量化 → 建议生成 → 闭环验证」逐节点展示状态/批次/耗时；「数据进 → 处理 → 提取改进建议」完整可见。

---

## 9. 技术选型（增量）

| 项 | 选型 | 说明 |
|---|---|---|
| 后端 | FastAPI + SQLAlchemy(async) + PostgreSQL | 沿用；新增 routers: stores/orders/metrics/imports(扩展)/integrations |
| 向量/聚类 | 沿用（Qdrant + bge-small-zh + HDBSCAN） | 不变 |
| 指标计算 | SQL 聚合 + pandas（`scripts/collect_metrics.py`） | 好评率/退货率/指标快照 |
| 订单导入 | 复用 `import_templates` + `pd.read_excel`（openpyxl）+ 预置淘宝订单模板（19 列） | 字段校验 |
| 技术文档 | FastAPI OpenAPI（`/openapi.json`）→ 静态文档页 | F4 |
| localStorage | 前端 `localStorage` 存 店铺/产品/时间维度 筛选偏好 | F6/F7/F9 |
| 对外接口 | FastAPI Webhook + token + 幂等键 | F12 |
| 前端 | React 19（沿用） | 新增 10 页 + 全局店铺切换器 |

---

## 10. 验收标准（对照调整方案 7 项 + 12 条建议，可测）

| 调整/建议 | 验收标准 |
|---|---|
| 1 技术文档 | `/api/docs/data-schema` 与 `/openapi.json` 可访问；前端技术文档页展示数据结构 + 开放接口 |
| 2 数据录入 | 评论/订单类型可切换；上传后字段校验返回行级错误；上传成功批次可见；过程可视化节点（接入→聚类→机会→建议→闭环）状态可见；API 连接器可配置（不调用）且扩展说明入技术文档 |
| 3 店铺/商品页 | 导入后自动生成店铺页/商品页；常规字段自动填充；补充字段可编辑保存；页内显示该店/商品改进机会 |
| 4 主题挖掘 | 按店铺/产品筛选生效；window=1m/7d/custom 生效；筛选偏好 localStorage 保留；商品可跳转商品页 |
| 5 改进机会 | 增加退货率统计维度（return_rate_score）；店铺/产品筛选 + 时间维度 + localStorage 生效 |
| 6 改进跟踪 | 列表视图分页/搜索/模态框状态流转可用；流程视图基于建议闭环；两视图同一数据 |
| 7 效果曲线 | 独立页签；按产品筛选；window 生效；好评率/退货率/声量曲线 + 措施落地线 + 判定 |
| 12 条建议 | 沿用 v2.0 §10 对照（单品归因/好评率/退货率参数/时效/产品跨度/多店铺/三通道/流程可视化/优先级/OA/七日环评/订单） |

---

## 11. 依赖与风险

### 11.1 依赖

| 依赖 | 被依赖项 |
|---|---|
| F1 多店铺（store_id + 归并） | 所有店铺维度/店铺页/商品页/筛选 |
| F3 数据录入（评论/订单导入） | 店铺/商品页自动生成、退货率/好评率、主题/机会筛选数据 |
| 评价评分（star_rating）接入 | 好评率、效果曲线、优先级 |
| B1/B2（v1.0 M1 证据原声/量化目标） | 改进跟踪、效果验证、OA 推送内容 |
| F7 退货率 + F6 好评率 | 优先级综合、效果曲线 |

### 11.2 风险

| # | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-V2-1 | 评论数据缺评分列（样例语音 CSV 无 star_rating），好评率演示缺真实分子 | 高 | 订单数据已有（退款率可算）；评价评分靠评价模板导入；演示构造 `source=demo` 标注 |
| R-V2-2 | 店铺名归并错（「官方店」vs「官方旗舰店」实证） | 高 | `store_aliases` 归并缓存 + 人工确认入口（F1） |
| R-V2-3 | store scope 越权 | 高 | 后端 scope 中间件强校验 + 接口测试 |
| R-V2-4 | 平台 API 暂不开发导致「自动获取」仅配置无数据 | 中 | 设计为连接器注册 + 文档预留；人工录入兜底演示 |
| R-V2-5 | 改进建议+闭环合并重构影响现有 F4.4 人工编辑流 | 中 | 数据模型不拆（suggestions 单表），仅前端视图重构；状态流转复用 |
| R-V2-6 | OA 对接环境不可得 | 中 | 对外 webhook 独立可用 + mock OA 回执 |
| R-V2-7 | 范围膨胀 | 中 | 按 P0 硬切：F1/F3/F5/F6/F7/F8/F9/F10/F11 先上，P1（F2/F4/F12）后置 |

### 11.3 开放问题

| # | 问题 | 影响 |
|---|---|---|
| O-V2-1 | 评论数据是否有评分列（好评率真实分子）？能否提供评价导出样例？ | 好评率真实性 |
| O-V2-2 | 多店铺用户体系：现有无登录，店铺权限先按 user_id 配置还是引入账号体系？ | store_members 与 M4 衔接 |
| O-V2-3 | 自动获取 API（千牛/淘宝/京东/拼多多）授权是否可得？ | F3 自动通道真实程度 |
| O-V2-4 | OA 类型与对接方式（飞书审批/企业微信/自研 webhook）？ | F12 实现 |

---

## 12. 里程碑（v2.1）

> 前置：先完成 v1.0 M1 的 B1-B5 修复（证据原声/量化目标/默认周期/闭环挂接/演示稳定）。

| 里程碑 | 内容 | 验收出口 | 工作量参考 |
|---|---|---|---|
| **V2-M0 地基** | v1.0 M1 B1-B5 修复 | 建议可回溯/量化；默认报告非空；闭环挂对 | 2~3 人日 |
| **V2-M1 店铺与录入** | F1 多店铺（含归并）+ store scope + F3 数据录入（评论/订单 + 字段校验 + 过程可视化管线） | 订单 CSV 真实导入成功（280 行，退货率 8.9% 复现）；店铺页自动生成 | 4~5 人日 |
| **V2-M2 页面与度量** | F5 店铺/商品页 + F6/F7 主题/机会筛选增强（退货率维度/时间维度/localStorage/跳转） | 店铺/商品页可演示；主题/机会按店铺/产品/时间筛选 + 退货率列 | 3~4 人日 |
| **V2-M3 改进跟踪与效果** | F8 改进跟踪合并（列表+流程）+ F9 效果曲线页签 + F10 流程可视化完善 | 列表分页/搜索/模态框流转 + 流程视图 + 效果曲线独立页签 | 3~4 人日 |
| **V2-M4 决策与闭环** | F11 优先级 + F12 OA 对接 + F4 技术文档 + F2 产品跨度 | 行动清单 + OA 推送/回调 + 技术文档页可演示 | 2~3 人日 |
| **V2-M5 打磨** | 演示脚本、报告补体验指标、P2 评估 | v2.1 验收（§10）通过 | 1~2 人日 |

**关键路径**：V2-M0 → M1 → M2 → M3 → M4 → M5。P0 项在 M1-M3 全部覆盖，可先行演示「订单真实导入 + 店铺/商品页 + 主题/机会筛选 + 改进跟踪 + 效果曲线」主线。

---

*本 PRD 基于 2026-08-15 的 12 条改进建议 + 项目调整方案 + 真实订单数据样例（淘宝 2026-07/08 导出）增量撰写；用户已拍板「店 = 电商多店铺」「增量扩展 v2.0」，并给出调整方案 7 项。所有「新增/扩展」标注与现有代码/真实数据核对，未臆造。*
