# eshop-analyst M2 增强蓝图 技术规格说明书（Spec）

> 项目：小熊电器「客户原声分析与产品改进挖掘」（eshop-analyst）
> 版本：v0.1（规划稿，仅讨论/规划，暂不部署）
> 日期：2026-08-15
> 撰写：requirement-analyst（基于实际场景文档 + M2 增强蓝图 + 现有代码只读核查）
> 核查方式：只读——读 `app/`、`scripts/`、`frontend/src/`、`design/search/评论数据获取方案探索.md`、`docs/` 四份文档、`progress/eshop-m2-blueprint-viz/index.html`。未改业务代码、未跑数据脚本。

---

## 1. 文档信息与关联文档

| 项 | 内容 |
|---|---|
| 文档名称 | M2 增强蓝图技术规格说明书 |
| 目标读者 | senior-programmer（实现）、project-manager（进度与排期）、评审 |
| 上游输入 | 企业实际场景《原声分析主要工作流程》、M2 增强蓝图（`progress/eshop-m2-blueprint-viz/index.html`） |
| 关联文档 | `docs/PRD.md`（正式 PRD v1.0）、`docs/prd-spec.md`（结构化 spec 基线 + 盲区 20 项）、`docs/implementation-status.md`（实现进度独立核查）、`docs/deliverability-check.md`（可交付性核查）、`design/search/评论数据获取方案探索.md`（评价数据获取路径探索）、`README.md`（实现说明） |
| 代码基线 | `app/models/`（9 张 ORM 表）、`app/api/routers/`（8 个 router）、`scripts/`（6 个幂等脚本）、前端 7 页（React 19） |
| 数据基线 | 1524 原始 → 1101 去重原声 → 451 投诉 → 6 主题 → 26 机会 → 8 建议；原声日期 07-31 ~ 08-03 |

**里程碑命名约定**：本 Spec 的「M2 增强」指蓝图中标注的增强阶段（紧随 PRD M1「演示前修复」之后）。与 PRD 里程碑 `M0 现状基线 / M1 演示前修复 / M2 演示交付补齐 / M3 真实数据试点 / M4 产品化` 的关系见 §6 映射表，避免两套编号歧义。

---

## 2. 背景与目标

### 2.1 实际场景 → 数字化映射

企业实际场景文档《原声分析主要工作流程》原文要点：

> 「人工或 RPA 从**千牛、京东、抖音**等平台导出**评价内容、问大家明细**，或者根据**退货订单号爬取买家聊天记录**，分析退货原因；使用 **Excel** 存储以上明细，使用 **workbuddy** 等工具分析生成报告，用于**周度/月度或临时性的复盘改善**。」

逐环节数字化映射（蓝图判定：4 个调整全部纳入）：

| 实际环节 | 数字化落点 | 调整 |
|---|---|---|
| 人工/RPA 从千牛/京东/抖音导出评价、问大家明细 | 平台模板适配器（千牛/京东/抖音评价+问大家模板）、通用 CSV/Excel 导入、社媒评论接入器 | **调整一** |
| 按退货订单号爬取买家聊天记录，分析退货原因 | 退货分析专用通道（退货单号批量导入 → 聊天记录按单号关联 → 退货原因结构化标注） | **调整二** |
| 用 Excel 存储明细、workbuddy 生成报告，周度/月度/临时复盘 | 报告中心按复盘节奏定制（周报/月报/临时专题 + Excel 优先导出 + 历史归档对比） | **调整三** |
| 周度/月度/临时性的复盘改善 | 闭环跟踪对接复盘会议（改进事项台账替代 Excel 台账 + 会议模式 + 声量验证 + 超期提醒） | **调整四** |

### 2.2 核心叙事（产品定位基调）

- **不是「舆情看板」，而是「行动闭环」**：AI 打标（可信数据）→ 双向洞察（新品机会 + 负面归因）→ 可溯源追问（验证性）→ 智能工单（行动闭环）。
- **溯源 = 最大卖点**：每条结论可追溯到用户原话（B1 证据原声引用），恰好是「企业叙事 vs 消费者反馈」分歧最大、最能体现 AI 增量价值之处。
- **数字化现有流程**：人工 + Excel + workbuddy → 平台模板适配 + 退货专用通道 + 复盘会议模式 + 报告中心，落地潜力有真实场景背书（"落地潜力"评价点的直接证据）。

### 2.3 目标

| 目标 | 说明 | 对应调整 |
|---|---|---|
| G-M2-1 平台化接入 | 从「2 个天猫 CSV 硬编码 reader」升级为「模板化多平台接入（千牛/京东/抖音）+ 通用字段映射 + 社媒评论」 | 调整一 |
| G-M2-2 退货归因自动化 | 从「人工翻聊天记录分析退货原因」升级为「退货单导入 → 聊天关联 → 原因结构化标注」 | 调整二 |
| G-M2-3 报告按复盘节奏 | 从「周/月报 + PPT/PDF」升级为「周报/月报/临时专题 + Excel 优先 + 历史归档对比」 | 调整三 |
| G-M2-4 闭环对接复盘会议 | 从「Excel 台账 + 人工会议」升级为「改进事项台账 + 会前数据包/会中确认/会后纪要 + 声量验证 + 超期提醒」 | 调整四 |
| G-M2-0 前置修复（P0 必须） | B1 证据原声引用 / B2 量化目标 / B3 报告默认周期 / B4 闭环链接正确挂接 / B5 演示稳定性 | 关联前置 |

---

## 3. 范围

### 3.1 纳入项

- **调整一 · 平台模板适配器**（L1 层）：1.1.1 平台模板（千牛/京东/抖音评价+问大家）、1.1.2 通用 CSV/Excel 导入（自定义字段映射）、1.1.3 社媒评论接入器（微博/小红书/抖音，V1.5 扩展，统一 schema 含互动数）；互动数曝光因子进入机会分（L4 微增强）；新品机会挖掘（L4，P2 试点）。
- **调整二 · 退货分析专用通道**（L1 层）：1.4.1 退货单号批量导入、1.4.2 聊天记录按单号关联、1.4.3 退货原因结构化标注。
- **调整三 · 报告中心按复盘节奏定制**（L7 层）：7.1 周报、7.2 月报、7.3 临时专题、7.4 导出格式 Excel 优先>Word>PPT>PDF、7.5 历史报告归档与对比。
- **调整四 · 闭环跟踪对接复盘会议**（L6 层）：6.1 改进事项台账、6.2 复盘会议模式（会前数据包/会中逐条确认/会后纪要+任务分配）、6.3 声量验证、6.4 超期提醒。
- **关联前置修复**：M1 P0 五缺口（B1 证据原声引用、B2 量化目标、B3 报告默认周期、B4 闭环链接、B5 演示稳定性）；社媒「验证」状态位（AI 建议→官号私信核实→用户回复→标记已验证）。
- **演示性价比顺手项**：B6 建议行带机会分/严重度、B8 narrative 空串兜底、B10 主题确认 UI、B11 演示数据标注、B12 聚类质量指标前端展示。

### 3.2 排除项（本 Spec 不覆盖，仍归 PRD 原有里程碑）

- 产品化工程（鉴权多角色 F-P2.1、docker-compose F-P2.2、测试 F-P2.3、规模压测 F-P2.4、安全加固 F-P2.5）→ PRD M4。
- 真实数据试点回测（PRD M3 的 L2 硬前提）→ PRD M3；本 Spec 只定义「声量验证」的数据结构与接口（6.3），不承担真实回测本身。
- 前台公开评价接口直连 / 第三方聚合 API（`design/search/评论数据获取方案探索.md` 已判定不推荐，不在本项目范围）。
- 全量会话分析（维持 PRD L1 限定：聚类只针对投诉原声 `is_complaint`）。

**明确声明**：本 Spec 为**规划稿**，当前仅讨论/规划，**暂不部署**到演示/生产环境；实施顺序见 §6。

---

## 4. 目标架构（7 层总览）

以数字化后 7 层架构为目标，标注新增/增强/不变：

| 层 | 名称 | 判定 | 本 Spec 涉及 |
|---|---|---|---|
| L1 | 多触点数据接入清洗 | **本层增强** | 调整一（1.1.1 平台模板 / 1.1.2 通用导入 / 1.1.3 社媒接入）、调整二（1.4 退货专用通道） |
| L2 | 情感二次打标 | 不变 | 社媒评论复用信号级打标（规则预筛 + LLM 补判，复用 `app/services/emotion.py`） |
| L3 | AI 聚类主题挖掘 | 不变 | 新增「互动数」进入主题/代表原声展示（仅展示与因子输入） |
| L4 | 问题量化机会识别 | 微增强 | 机会分公式增加曝光影响因子（互动数）；新品机会挖掘（P2 试点） |
| L5 | 改进建议生成 | P0 修复 | B1 证据原声引用、B2 量化目标（关联前置） |
| L6 | 闭环跟踪验证 | **本层增强** + B4 修复 | 调整四（6.1 台账 / 6.2 会议 / 6.3 声量验证 / 6.4 超期提醒）+ B4 链接修正 |
| L7 | 报告中心 | **本层增强** | 调整三（7.1 周报 / 7.2 月报 / 7.3 专题 / 7.4 导出 / 7.5 归档对比）+ B3 默认周期 |

依赖关系（先修后建）：**B3 → 调整三报告**（默认周期不修，周/月报默认即空报告）；**B4 → 调整四会议**（效果曲线挂错建议，会中数据包/声量验证全部因果误导）；**订单号字段（`voices.order_no` 新增）→ 调整二退货通道**（蓝图明示需确认退货记录与聊天记录都带订单号）；**互动数（`voices.interaction_count` 新增）→ L4 曝光因子**；**B1 证据原声 → 溯源卖点**（调整一/二提供更多原声证据输入）；**B2 量化目标 → 6.3 声量验证 baseline.target**；**社媒验证状态位 → 行动闭环卖点**。

---

## 5. 逐模块规格

> 表结构/字段以现有 ORM（`app/models/*.py`）为基准；**「新增」** 标注为本 Spec 提出、现有代码无；未标注即现状已有。

### 5.0 关联前置：M1 P0 修复（L5/L6/L7 交叉）

> 现状缺口依据：`docs/prd-spec.md` §7.2（B1-B4）、`docs/deliverability-check.md` §5、`docs/implementation-status.md` §5，三方交叉确认一致。

#### 5.0.1 B1 证据原声引用（必须，溯源核心卖点）

- **现状**：`suggestions` 表无 voice_id/原声原文；`problem_desc` 为 AI 转述；`topics.representative_text`（JSON，含 `{'voice_id','text','score'}`）只挂在主题/机会详情，未与建议关联。`run_suggestions.py` 已把 `reps`（代表原声文本列表）传入 prompt，但未持久化 voice_id。
- **功能规格**：每条建议可回溯到原始原声（voice_id + 原文 + 来源渠道），工程师可一键打开原声复核。
- **数据模型变更**：
  - `suggestions` 表新增 `evidence_voice_ids`（JSON 数组，voice_id 列表）——**新增**
  - `suggestions` 表新增 `evidence_texts`（JSON 数组，`{'voice_id','text','channel'}`）——**新增**
- **接口变更**：
  - 修改 `GET /api/suggestions`（`app/api/routers/suggestions.py` `_to_dict`）：返回 `evidence_voice_ids` / `evidence_texts`——**新增字段返回**
  - 修改 `PUT /api/suggestions/{sid}`：允许人工编辑/覆盖证据引用——**新增字段**
- **脚本变更**：`scripts/run_suggestions.py` 从 `topic.representative_text[:5]` 携带 `voice_id`+`text` 写入 evidence 字段（不再只传 text 字符串列表）。
- **前端页面变更**：`Suggestions.tsx` 建议卡/编辑弹窗展示证据原声列表（点击可展开原文），标注来源渠道与主题。
- **优先级**：P0。**依赖**：无（纯表字段 + 脚本带入）。

#### 5.0.2 B2 量化目标（必须）

- **现状**：`suggestions.expected_benefit` 全为定性（"降低故障率"）；`closed_loop_tasks.baseline_metric`（JSON `{'metric','baseline','target'}`）有量化目标但未绑定到建议；`demo_seed.py` 的 baseline/target 与建议无绑定。
- **功能规格**：建议的预期收益从定性升级为「从 X% 降到 Y%」，并绑定闭环基线；闭环曲线可对照验收。
- **数据模型变更**：
  - `suggestions` 表新增 `quantified_target`（JSON，`{'metric','baseline','target'}`）——**新增**
- **接口变更**：
  - 修改 `GET /api/suggestions`：返回 `quantified_target`——**新增字段返回**
  - 修改 `PUT /api/suggestions/{sid}`：可编辑量化目标——**新增字段**
- **脚本变更**：`suggestion_gen.py` 生成 prompt 增加「预期收益量化」要求（引用代表原声声量占比，输出从 X% 降到 Y%），`build_prompt` 传入主题 `share_pct`；`demo_seed.py` 按 `match_title` 匹配建议后把 `baseline_metric` 同步写入 `suggestion.quantified_target`。
- **前端页面变更**：`Suggestions.tsx` 展示量化目标徽标；编辑弹窗新增量化目标输入（metric/baseline/target）。
- **优先级**：P0。**依赖**：B1（证据原声是量化基线的数据来源）。

#### 5.0.3 B3 报告默认周期错配空报告（必须）

- **现状**：`app/api/routers/reports.py` `_default_period()` 用 `date.today()` 前推 7/30 天；数据日期为 07-31~08-03，默认生成 `total_voices=0` 空报告。前端 `Reports.tsx` 周期输入框默认空 → 走服务器默认。
- **功能规格**：默认操作不得产出空报告；默认周期覆盖数据实际日期范围。
- **接口变更**：修改 `POST /api/reports/generate`（`reports.py`）——`_default_period()` 改为查询 `voices.voice_date` 的 MIN/MAX 作为默认周期（无数据时回退今日前推）；新增返回字段 `"period_hint"`（数据实际日期范围）供前端默认填入——**新增字段**。
- **前端页面变更**：`Reports.tsx` 生成表单默认填入数据实际日期范围（加载报告页时从 `/api/voices/stats` 或 overview 取日期范围）。
- **优先级**：P0。**依赖**：无（调整三报告所有节奏的前提，见 §5.4）。

#### 5.0.4 B4 闭环 demo 建议链接错配（必须）

- **现状**：`scripts/demo_seed.py` 按建议 **id 顺序**取前 3 条（注释明确「按建议 id 顺序匹配」），与 `DEMO_TASKS[].match_title`（已定义但未使用）不符——退货退款任务挂「充电故障」建议、充电任务挂「退货流程」建议，仅壶盖 1/3 正确。
- **功能规格**：闭环效果曲线必须挂在正确建议上；匹配失败显式告警。
- **脚本变更**：`demo_seed.py` 改为按 `DEMO_TASKS[].match_title` 在 `suggestions.title` 中做关键词匹配（如"壶盖解体"→标题含"壶盖"），匹配不到则告警日志并跳过，不静默错配。
- **前端页面变更**：`ClosedLoop.tsx` 效果曲线标注「演示数据」（配合 B11）。
- **优先级**：P0。**依赖**：无（调整四 6.2 会议模式与 6.3 声量验证的前提，曲线挂错则数据包/验证全错）。

#### 5.0.5 B5 演示稳定性预案（必须）

- **现状**：全链路依赖公网 DeepSeek API + 本地 PG/Qdrant；`generate_narrative()`（`app/services/reporting/narrative.py`）对 LLM 空串（`text.strip()==""`）不兜底，直接落空串。
- **功能规格**：断网/限流不阻断演示；narrative 空串兜底。
- **变更**：
  - 修改 `narrative.py`：`text.strip()==""` 同样走降级文案（与异常分支一致），可加 1 次重试——**顺手修 B8**。
  - 新增演示预案（三选一或组合）：离线降级 / 预跑快照（报告与建议预生成、前端读缓存）/ 讲解脚本。属演示脚本产物，不入本 Spec 数据模型。
- **优先级**：P0。

---

### 5.1 调整一 · 平台模板适配器（L1 层增强）

> 代码现状：`app/services/ingestion/base.py` 有 `SourceReader` 抽象 + `RawVoice` dataclass（统一 schema）；`csv_reader.py` 的 `CsvVoiceReader.COLUMN_MAP` **硬编码**天猫样例中文列名（渠道/原声情感/原声类型/原声日期/原声内容/店铺名称/商品id/商品标题/商品链接/原声id）；`cleaning.py` 处理切句/降噪/去重。导入仅通过 `scripts/load_voice_data.py`（脚本级），无导入 API。评价数据获取路径已由 `design/search/评论数据获取方案探索.md` 探索确认（千牛/京麦卖家后台导出 = CSV，字段含 评价内容/评价时间/商品信息/评价id/订单号/评分；前台接口被风控不推荐）。

#### 5.1.1 平台模板适配器（千牛/京东/抖音评价 + 问大家）

- **功能规格**：
  1. 预置模板：`qianniu_review`（千牛评价）、`qianniu_wenda`（千牛问大家）、`jd_review`（京东评价）、`jd_wenda`（京东问大家）、`douyin_review`（抖音评价）——每模板定义 列名映射 → RawVoice 字段、渠道名推导、voice_type 推导。
  2. 上传对应平台导出 CSV → 按模板导入 → 走现有清洗/去重 → 写 `sources` + `voices`（批次可追踪）。
  3. 千牛/京东导出含「订单号」列时映射到 `voices.order_no`（为调整二 1.4.2 关联打基础）。
- **数据模型变更**：
  - 新增 `import_templates` 表（模板注册表，预置 + 用户自定义统一存 DB）——**新增**
    - 字段：`id`、`template_key`（String 64 unique，如 `qianniu_review`）、`platform`（String 32，千牛/京东/抖音/通用）、`content_type`（String 32，review/qa/chat/social/refund）、`name`（String 128）、`column_map`（JSON，`{'原声内容':'content','评价时间':'voice_date',...}`）、`channel_default`（String 32）、`voice_type_default`（String 32）、`is_preset`（Boolean）、`created_at`/`updated_at`
  - `voices` 表新增 `order_no`（String 64，nullable，订单号/退货单号）——**新增**（调整二关联依赖）
  - `sources` 表无需结构变更（复用 `source_key`/`source_type`/`file_name`/`row_count`/`status`/`batch_id`）
- **接口变更**（新增 router `app/api/routers/imports.py`）——**全部新增**：
  - `GET /api/imports/templates`：模板列表（预置 + 自定义）
  - `POST /api/imports`：multipart 上传文件 + `template_key`（或 `column_map`）→ 导入批次（同步或异步 job），响应批次统计 `{raw, dedup, kept, batch_id}`（对照 `load_voice_data.py` 的 raw→dedup→kept 口径）
  - `GET /api/imports/batches`：批次列表（查 `sources`，按 created_at 倒序）
- **前端页面变更**：新增「数据导入」页 `/imports`（Sidebar 新增导航）——模板下拉 + 文件上传 + 字段映射预览 + 批次结果（原始/去重/入库行数）。
- **优先级**：P1（演示性价比 #2，顺路补盲区 B9）。**依赖**：无；为调整二 `order_no` 提供数据入口。

#### 5.1.2 通用 CSV/Excel 导入（自定义字段映射）

- **功能规格**：
  1. 任意 CSV/Excel（xlsx）可导入：前端列名 → 标准字段手动映射，映射可保存为自定义模板（写 `import_templates`，`is_preset=False`）。
  2. Excel 支持：现有 `csv_reader.py` 用 `pd.read_csv`，需扩展 `pd.read_excel`（openpyxl）。
- **数据模型变更**：复用 `import_templates`（自定义模板落库）；无新增表。
- **接口变更**：
  - 新增 `POST /api/imports/templates`（保存自定义模板）——**新增**
  - 新增 `DELETE /api/imports/templates/{id}`——**新增**
  - `POST /api/imports` 支持 `column_map` 直传（不存模板，临时映射导入）
- **前端页面变更**：`/imports` 页增加「自定义映射」模式（上传 → 选标准字段 → 保存为模板 / 直接导入）。
- **优先级**：P1。**依赖**：5.1.1 的 `import_templates` 表。

#### 5.1.3 社媒评论接入器（微博/小红书/抖音，V1.5 扩展）

- **功能规格**：
  1. 统一 schema 接入社媒评论：**渠道 · 商品 · 时间 · 内容 · 互动数**（点赞/回复/转发）。社媒评论同走 L2 情感打标与 L3 聚类（聚焦投诉的限定不变）。
  2. 社媒「验证」状态位：AI 建议 → 官号私信核实 → 用户回复 → 标记已验证，作为行动闭环卖点。
  3. 互动数作为曝光影响因子进入机会分（见 5.3 L4）。
- **数据模型变更**：
  - `voices` 表新增 `interaction_count`（BigInteger，nullable，互动数总量）——**新增**
  - `voices` 表新增 `social_meta`（JSON，`{'likes','comments','forwards','author','platform_post_id'}`）——**新增**
  - `voices` 表新增 `verify_status`（String 16，`unverified/pending/in_progress/verified/rejected`）——**新增**
  - `voices` 表新增 `verified_at`（DateTime，nullable）、`verify_note`（Text，nullable）——**新增**
- **接口变更**：
  - 新增 `POST /api/voices/{vid}/verify`：推进验证状态位（unverified→pending→in_progress→verified/rejected）——**新增**
  - 修改 `GET /api/voices`：返回 `interaction_count`/`verify_status` 字段；新增 `channel`/`verify_status` 过滤——**新增字段与过滤**
- **前端页面变更**：`Topics.tsx` 代表原声展示互动数徽标与验证状态徽标；`Suggestions.tsx` 证据原声行可点击「标记验证」。
- **优先级**：P2（V1.5 扩展，试点期）。**依赖**：接入方（微博/小红书/抖音）抓取或开放接口需现场确认（见 §8 开放问题）。

---

### 5.2 调整二 · 退货分析专用通道（L1 层新增）

> 现状：无任何退货相关表/接口/页面；退货主题（"退货退款纠纷" 11.8%）来自客服原声聚类，无退货单维度数据。

#### 5.2.1 退货单号批量导入（1.4.1）

- **功能规格**：批量导入退货单（CSV/Excel，含退货单号/订单号、商品、退货日期、买家退货原因文本），批次可追踪、幂等可重跑。
- **数据模型变更**：
  - 新增 `refund_orders` 表——**新增**
    - 字段：`id`、`order_no`（String 64，退货单号/订单号，索引）、`batch_id`（String 64）、`channel`（String 32）、`source_key`（String 64）、`product_id`（String 64）、`product_title`（String 512）、`refund_date`（Date）、`reason_text`（Text，买家填写的退货原因原文）、`refund_type`（String 32，退货类型，LLM 标注后回填：七天无理由/质量问题/物流问题/发错货/不喜欢/其他）、`root_cause`（String 64，根因归类，对齐 `topics.taxonomy_category`）、`root_cause_llm`（JSON，LLM 原始标注 + `ai_raw` 审计，防幻觉同建议生成）、`related_voice_ids`（JSON 数组，关联客服聊天原声 id）、`status`（String 16，`imported/matched/analyzed/reviewed`）、`analyzed_at`（DateTime）、`raw_json`（JSON）、`created_at`/`updated_at`
    - 索引：`order_no`、`batch_id`、`refund_type`、`status`
- **接口变更**（新增 router `app/api/routers/refunds.py`）——**全部新增**：
  - `POST /api/refunds/import`：multipart 上传退货单 CSV/Excel → 批次导入（响应批次统计）
  - `GET /api/refunds`：退货单列表（`status`/`refund_type`/`channel`/`product_id` 过滤）
  - `GET /api/refunds/{rid}`：单条详情（含关联聊天记录）
  - `GET /api/refunds/stats`：退货原因分布（按 `refund_type`/`root_cause` 聚合计数）
- **前端页面变更**：新增「退货分析」页 `/refunds`（Sidebar 新增导航）——导入入口 + 列表 + 分布图。
- **优先级**：P1（演示性价比 #1）。**依赖**：无。

#### 5.2.2 聊天记录关联匹配（1.4.2，按单号自动关联客服对话）

- **功能规格**：退货单 → 客服聊天原声按订单号自动关联（`refund_orders.order_no` = `voices.order_no`）；支持手动补充关联。
- **数据模型变更**：依赖 `voices.order_no`（§5.1.1 新增）；`refund_orders.related_voice_ids`（§5.2.1）存关联结果——均为 **新增**。
- **接口变更**：
  - 新增 `POST /api/refunds/match`：全量自动匹配（`order_no` join），返回匹配统计（命中/未命中）——**新增**
  - 新增 `PATCH /api/refunds/{rid}/link`：手动关联/解除关联（body 传 `voice_ids` 数组）——**新增**
  - `GET /api/refunds/{rid}` 返回 `related_voice_ids` 对应的原声（含 `content_clean`、`channel`、`voice_date`）
- **前端页面变更**：`/refunds` 详情抽屉展示关联聊天记录（可手动勾选关联）。
- **优先级**：P1。**依赖**：`voices.order_no` 字段 + 千牛/京东聊天导出带订单号（开放问题确认）。

#### 5.2.3 退货原因结构化标注（1.4.3）

- **功能规格**：对已关联聊天记录的退货单，LLM 基于 退货原因原文 + 关联聊天原声 结构化标注 退货类型 + 根因归类；防幻觉（schema 校验、`ai_raw` 存档、未标注需人工复核）。退货根因可汇总进退货主题/机会分析。
- **数据模型变更**：复用 `refund_orders.refund_type` / `root_cause` / `root_cause_llm` / `status`（§5.2.1 定义）——**新增**。
- **接口变更**：
  - 新增 `POST /api/refunds/{rid}/analyze`：LLM 标注单条（或 `POST /api/refunds/analyze-batch` 批量）——**新增**
  - 修改 `GET /api/refunds/stats`：支持按 `root_cause` 分布（退货根因 vs 客服聚类主题的交叉对账）
- **前端页面变更**：`/refunds` 列表标注状态徽标（待标注/已标注/已复核）；标注详情可查看 LLM 依据的关联原声。
- **优先级**：P1。**依赖**：5.2.1 + 5.2.2。

---

### 5.3 L4 微增强 · 机会分曝光影响因子 + 新品机会

- **现状**：`app/services/scoring.py` 5 因子 `score = 100 × freq × impact × severity × trend × solvability`；`opportunities` 表存 5 因子分项；`run_opportunities.py` 从投诉原声按主题×品类聚合。
- **功能规格**：
  1. **曝光影响因子**：社媒评论的互动数（`voices.interaction_count`）作为第 6 因子进入机会分。exposure = 主题×品类成员互动数之和的对数归一（`log1p(Σ interaction)` 归一化到 0.5~1.0 区间，避免无互动时因子归零）。
  2. **新品机会（P2 试点）**：从投诉中的需求信号（非故障类，如"要是有XX功能就好了"）挖掘新品机会，维持 L1 聚焦投诉的限定，`opportunities` 增类型区分。
- **数据模型变更**：
  - `opportunities` 表新增 `exposure_score`（Numeric(4,3)，0-1）——**新增**
  - `opportunities` 表新增 `opportunity_type`（String 16，`improvement`/`new_product`，默认 `improvement`）——**新增**（新品机会试点用）
- **接口变更**：
  - 修改 `GET /api/opportunities` / `{oid}`（`opportunities.py` `_to_dict`）：返回 `exposure_score`/`opportunity_type`——**新增字段返回**
  - `GET /api/opportunities` 新增 `type` 过滤参数——**新增**
- **前端页面变更**：`Opportunities.tsx` 机会明细展示曝光因子；优先级矩阵可切换「改进机会 / 新品机会」。
- **优先级**：曝光因子 P1；新品机会 P2（试点期）。**依赖**：`voices.interaction_count`（§5.1.3）。

---

### 5.4 调整三 · 报告中心按复盘节奏定制（L7 层增强）

> 现状：`report_snapshots` 表 `report_type` 枚举 weekly/monthly/top10/opportunity（后两个未实际生成）；`POST /api/reports/generate` 支持 weekly/monthly + period/product_id/title；导出 `format=pptx|pdf`；`aggregator.py` 聚合 per_product/top_topics/suggestions/closed_loop。

#### 5.4.1 周报（7.1）

- **功能规格**：周报内容升级为「新增主题 / 声量 TOP5 / 待处理机会」三块，配合 B3 默认周期。
- **数据模型变更**：`report_snapshots.data`（JSON）内新增聚合块，无表结构变更。
- **接口变更**：修改 `aggregator.py`（`app/services/reporting/aggregator.py`）——`data` 增加：
  - `new_topics`（本期新增主题：与上期对比，或本周期内 topic 首次出现）
  - `top5_voices`（声量 TOP5 主题，含 share/趋势）
  - `pending_opportunities`（`opportunities` 中 `status=pending` 且 rank 靠前的机会清单，含机会分）
- **前端页面变更**：`Reports.tsx` 预览区增加「新增主题」「声量 TOP5」「待处理机会」卡片。
- **优先级**：P1。**依赖**：**B3**（默认周期，不修则周报默认空报告）。

#### 5.4.2 月报（7.2）

- **功能规格**：月报内容升级为「趋势对比 / 改进落地 / 品类交叉」。
- **数据模型变更**：无表结构变更；`data` 聚合块新增。
- **接口变更**：修改 `aggregator.py`——
  - `trend_compare`（本期 vs 上期：total_voices、主题声量变化，需 `period_prev_start/end`）
  - `improvement_landing`（`closed_loop_tasks` done/verified 清单 + 对应 `suggestion.quantified_target` 与最新 share）
  - `category_cross`（品类 × 主题声量矩阵）
  - `POST /api/reports/generate` 增加可选 `compare`（bool，月报默认 true）——**新增参数**
- **前端页面变更**：`Reports.tsx` 月报预览增加趋势对比折线、改进落地清单、品类交叉矩阵。
- **优先级**：P1。**依赖**：**B3**；`suggestion.quantified_target`（B2）。

#### 5.4.3 临时专题报告（7.3）

- **功能规格**：按 特定 SKU / 突发问题 / 关键词 范围出临时专题报告。
- **数据模型变更**：`report_snapshots.report_type` 枚举扩展 `special`（专题）；`data` 增加 `scope` 快照——**新增枚举值**。
- **接口变更**：修改 `POST /api/reports/generate`——`report_type` 支持 `special`；新增 `scope`（JSON：`{'product_ids':[], 'topic_ids':[], 'keyword':'', 'window':[start,end]}`）——**新增参数**
- **前端页面变更**：`Reports.tsx` 生成表单增加「临时专题」类型与范围选择（选 SKU / 选主题 / 填关键词）。
- **优先级**：P1。**依赖**：B3（默认周期兜底）。

#### 5.4.4 导出格式 Excel 优先 > Word > PPT > PDF（7.4）

- **功能规格**：导出优先级 xlsx > docx > pptx > pdf；Excel 为首选（贴合「用 Excel 存储明细」的实际习惯）。
- **接口变更**：
  - 修改 `GET /api/reports/{rid}/export`：`format` 支持 `xlsx`、`docx`——**新增格式**
  - 新增 `app/services/reporting/xlsx_exporter.py`（多 sheet：品类声量/主题/建议/闭环/退货原因）、`docx_exporter.py`（可选）——**新增文件**
- **前端页面变更**：`Reports.tsx` 导出按钮组：Excel / Word / PPT / PDF（Excel 置首）。
- **优先级**：P1。**依赖**：需新增依赖 `openpyxl`（python-docx 可选）。

#### 5.4.5 历史报告归档与对比（7.5）

- **功能规格**：报告归档分组（周/月/专题）+ 两份报告对比（声量/主题/建议/闭环）。
- **数据模型变更**：`report_snapshots` 表新增 `archived`（Boolean，默认 False）——**新增**。
- **接口变更**：
  - 新增 `PATCH /api/reports/{rid}/archive`（归档/取消归档）——**新增**
  - 新增 `GET /api/reports/compare?rid_a=&rid_b=`：返回两份报告 `data` 差异对比（total_voices、top 主题变化、建议数、闭环状态）——**新增**
  - 修改 `GET /api/reports`：支持 `archived` 过滤与分组——**新增参数**
- **前端页面变更**：`Reports.tsx` 历史列表归档分组 + 对比视图（选两份 → 并排/差异表）。
- **优先级**：P1。**依赖**：无（独立）。

---

### 5.5 调整四 · 闭环跟踪对接复盘会议（L6 层增强）

> 现状：`closed_loop_tasks`（suggestion_id/task_title/owner/department/due_date/status/baseline_metric）+ `task_metrics`（share_pct/delta/source）+ `GET /api/closed-loop/effects`。B4 修复是本节所有「挂接」的前提。

#### 5.5.1 改进事项台账（6.1，替代 Excel 台账）

- **功能规格**：闭环任务即台账；支持进度日志（时间线）、来源标记、优先级，替代 Excel 台账。
- **数据模型变更**：
  - `closed_loop_tasks` 表新增 `priority`（String 8，P0/P1/P2，默认取关联建议）——**新增**
  - `closed_loop_tasks` 表新增 `progress_log`（JSON 数组，`{'ts','status','note','operator'}`）——**新增**
  - `closed_loop_tasks` 表新增 `source`（String 16，`suggestion/review_meeting/manual`）——**新增**
- **接口变更**：
  - 新增 `POST /api/closed-loop/tasks/{tid}/logs`（追加进度日志，同步更新 `progress_log` 与 `status`）——**新增**
  - 修改 `GET /api/closed-loop/tasks` / `effects`：返回 `priority`/`progress_log`/`source`——**新增字段**
- **前端页面变更**：`ClosedLoop.tsx` 任务卡展示优先级徽标、来源、进度日志时间线。
- **优先级**：P2（试点期）。**依赖**：B4（台账与建议/曲线挂接正确）。

#### 5.5.2 复盘会议模式（6.2）

- **功能规格**：
  - **会前**：自动生成本期复盘数据包（周期内声量变化 + 待处理改进事项 + 超期清单）——调用方 `POST /api/reviews/meetings/{mid}/package`。
  - **会中**：逐条过改进事项，现场确认/调整（状态、due_date、负责人）→ 同步 `closed_loop_tasks`。
  - **会后**：自动生成会议纪要 + 任务分配（新任务落 `closed_loop_tasks`，source=review_meeting）。
- **数据模型变更**：
  - 新增 `review_meetings` 表——**新增**
    - 字段：`id`、`title`（String 255）、`meeting_type`（String 16，weekly/monthly/special）、`meeting_date`（Date）、`status`（String 16，scheduled/in_progress/done）、`package_data`（JSON，会前数据包快照）、`minutes`（JSON，`{'summary','decisions','action_items'}`）、`created_at`/`updated_at`
  - 新增 `meeting_items` 表——**新增**
    - 字段：`id`、`meeting_id`（FK `review_meetings.id` CASCADE）、`task_id`（FK `closed_loop_tasks.id` SET NULL，可空——议题可不关联既有任务）、`item_text`（String 255）、`status`（String 16，open/confirmed/adjusted/closed）、`decision`（Text）、`adjusted_due_date`（Date）、`action_owner`（String 64）、`created_at`/`updated_at`
- **接口变更**（新增 router `app/api/routers/reviews.py`）——**全部新增**：
  - `POST /api/reviews/meetings`：创建复盘会议
  - `GET /api/reviews/meetings`：会议列表
  - `POST /api/reviews/meetings/{mid}/package`：会前生成复盘数据包（聚合：周期声量变化 + pending 改进事项 + 超期清单 → 写 `package_data`，返回快照）
  - `GET /api/reviews/meetings/{mid}/items`：会中事项清单（含关联任务详情）
  - `PATCH /api/reviews/meetings/{mid}/items/{iid}`：会中逐条确认/调整（改 status/decision/adjusted_due_date/action_owner → 同步 `closed_loop_tasks.status/due_date/owner`）
  - `POST /api/reviews/meetings/{mid}/minutes`：会后生成纪要（写 `minutes`，并按 action_items 生成新 `closed_loop_tasks`）
- **前端页面变更**：新增「复盘会议」页 `/reviews`（Sidebar 新增导航）——会议列表 + 会前数据包视图 + 会中逐条确认交互 + 会后纪要。
- **优先级**：P2（试点期，工程量大，需真实复盘节奏对齐）。**依赖**：**B4**（效果曲线挂接正确）、6.1 台账、B2 量化目标（数据包内的声量验证基线）。

#### 5.5.3 声量验证（6.3）

- **功能规格**：改进落地后回到真实原声数据看声量变化（对比 baseline/target）；效果曲线标注数据来源（演示/真实）。
- **数据模型变更**：`task_metrics.source` 现有（auto/manual），默认 `auto_recompute` 已有——新增 `task_metrics.is_demo`（Boolean，默认 False）标注演示数据——**新增**。
- **接口变更**：
  - 新增 `POST /api/closed-loop/tasks/{tid}/verify`：触发该任务对应主题的声量重算（按 `task_metrics.topic_id` 从 `voices` 重算 share_pct，写 `task_metrics`，source=auto_recompute）——**新增**
  - 修改 `GET /api/closed-loop/effects`：返回 `is_demo`——**新增字段**
- **前端页面变更**：`ClosedLoop.tsx` 效果曲线标注「演示数据 / 真实数据」徽标（配合 B11）。
- **优先级**：P2（真实回测属 PRD M3；本项只定义结构与触发接口）。**依赖**：B4、B2（baseline/target 绑定）。

#### 5.5.4 超期提醒（6.4）

- **功能规格**：`due_date` 逾期且状态未完结（非 done/verified/cancelled）的任务，系统提醒（前端红标 + 定时脚本/后端巡检）。
- **数据模型变更**：
  - `closed_loop_tasks` 表新增 `overdue_reminded`（Boolean，默认 False）、`reminded_at`（DateTime，nullable）——**新增**
- **接口变更**：
  - 新增 `GET /api/closed-loop/tasks` 过滤参数 `overdue=true`（逾期未完结）——**新增**
  - 新增脚本 `scripts/check_overdue.py`（新增，巡检逾期 → 置 `overdue_reminded`/`reminded_at` + 日志输出），或由 `POST /api/reviews/meetings/{mid}/package` 聚合时顺带计算
- **前端页面变更**：`ClosedLoop.tsx` 任务卡逾期红标；`/reviews` 会前数据包含超期清单。
- **优先级**：P2（试点期）。**依赖**：6.1 台账字段。

---

### 5.6 演示性价比顺手项（P1，随 M2 主项实施）

| 编号 | 现状 | 变更 | 优先级 |
|---|---|---|---|
| B6 建议行带机会分/严重度 | `GET /api/suggestions` 仅 P0/P1/P2，不返回 opportunity_score/severity 分项 | `suggestions.py` `_to_dict` 联表 `opportunities` 返回 `opportunity_score`/`severity_score`；`Suggestions.tsx` 建议卡展示分数与严重度徽标 | P1 |
| B8 narrative 空串兜底 | `narrative.py` 仅对异常兜底，空串不兜底 | 空串走降级文案 + 1 次重试 | P1 |
| B10 主题确认 UI | 后端 `PATCH /topics/{tid}` 可置 confirmed，前端无入口 | `Topics.tsx` 补编辑/确认交互（改名/分类/确认） | P1 |
| B11 演示数据标注 | 闭环效果曲线手工构造（source=manual）易穿帮 | `ClosedLoop.tsx` 标注「演示数据」；`task_metrics.is_demo`（§5.5.3） | P1 |
| B12 聚类质量指标前端展示 | silhouette/噪声率仅脚本日志 | `topics` 表新增 `clustering_quality`（JSON：`{'silhouette','noise_ratio','params','n_clusters','n_rematched','total_voices'}`）——**新增**；`run_clustering.py` 写入（已有 result 值）；`GET /api/topics` 返回；`Topics.tsx` 展示 | P1 |

---

## 6. 里程碑拆分

> 与 PRD 里程碑 M0-M4 的映射：**M1（前置修复）** ≈ PRD M1；**M2 增强** ≈ PRD M2（演示/交付补齐）的扩展；**试点期项** ≈ PRD M3；产品化（鉴权/部署/测试等）仍归 PRD M4，不在本 Spec 范围（§3.2）。

| 阶段 | 内容 | 验收出口 | 工作量参考 | 对应蓝图排期 |
|---|---|---|---|---|
| **M1 · 前置修复（P0×5）** | B1 证据原声引用、B2 量化目标、B3 默认周期、B4 闭环链接、B5 演示稳定性（含 B8 顺手） | 最低成果 C 完整达成；建议可回溯原声；默认操作无空报告；闭环曲线挂对建议 | 2~3 人日 | P0 演示保底（蓝图 §④） |
| **M2 · 增强主项** | 调整二 退货通道（1.4.1/1.4.2/1.4.3）、调整三 报告节奏（7.1-7.5）、调整一 平台模板（1.1.1/1.1.2）、L4 曝光因子、顺手项 B6/B10/B11/B12 | 演示一条线「用户吐槽→归类→翻原话→确认→改进」全通；退货分析页/数据导入页/报告节奏可演示 | 3~5 人日 | 演示性价比 #1（调整二+三）、#2（调整一） |
| **试点期项（后置）** | 调整四 复盘会议模式（6.1-6.4）、社媒接入器 1.1.3 + 验证状态位、新品机会、真实数据试点回测（PRD M3） | 复盘会议页可用；社媒评论可接入；闭环基于真实 share 验证 | 1~2 周 | 后置（蓝图 §④：工程量大，试点期） |
| **PRD M4（不在本 Spec）** | 鉴权、docker、测试、压测、可配置化、安全 | 企业可独立部署 | 2~4 周 | — |

**关键路径**：M1（B1-B5）→ M2 增强（调整二+三 → 调整一 → 顺手项）→ 试点期（调整四）。

**依赖关系汇总**：

| 依赖 | 被依赖项 |
|---|---|
| B3 报告默认周期 | 调整三 7.1 周报 / 7.2 月报 / 7.3 专题（不修则默认空报告） |
| B4 闭环链接正确挂接 | 调整四 6.1 台账 / 6.2 会议数据包 / 6.3 声量验证（挂错则全部因果误导） |
| `voices.order_no`（新增） | 调整二 1.4.2 聊天记录关联 |
| `voices.interaction_count`（新增） | L4 曝光影响因子（5.3） |
| B1 证据原声引用 | 溯源卖点 + 调整一/二证据输入 |
| B2 量化目标 | 6.3 声量验证 baseline.target + 月报改进落地 |
| `import_templates` 表（新增） | 调整一 1.1.1 / 1.1.2 |

---

## 7. 验收标准（对照实际场景环节，可测）

| 实际场景环节 | 验收标准（可测） |
|---|---|
| **人工/RPA 从千牛/京东/抖音导出评价、问大家** | ① `GET /api/imports/templates` 返回 ≥5 个预置模板（千牛评价/问大家、京东评价/问大家、抖音评价）；② 用任一模板上传样例 CSV → `POST /api/imports` 返回 `{raw, dedup, kept, batch_id}`，`sources` 新增一条 imported 批次，`voices` 可查；③ 千牛/京东导出含订单号列时 `voices.order_no` 正确落库 |
| **按退货订单号爬取买家聊天记录，分析退货原因** | ④ `POST /api/refunds/import` 批量导入退货单 → `GET /api/refunds` 可见且批次追踪；⑤ `POST /api/refunds/match` 按 order_no 自动关联聊天原声（命中率 >0，未命中可手动 `PATCH /api/refunds/{rid}/link`）；⑥ `POST /api/refunds/{rid}/analyze` 标注 `refund_type`/`root_cause`（含 `root_cause_llm.ai_raw` 审计），`GET /api/refunds/stats` 展示原因分布 |
| **用 Excel 存储以上明细** | ⑦ 通用导入：自定义字段映射导入可用且可保存为模板（`POST /api/imports/templates`）；Excel（xlsx）可导入 |
| **使用 workbuddy 等工具分析生成报告** | ⑧ 周报 `data` 含 新增主题/声量 TOP5/待处理机会；月报含 趋势对比/改进落地/品类交叉；`report_type=special` 支持按 SKU/主题/关键词范围；⑨ 导出 `format=xlsx` 返回 xlsx 文件（Excel 优先，随后 Word/PPT/PDF）；⑩ `GET /api/reports/compare` 返回两份报告差异；⑪ **默认生成（不填周期）非空报告**（B3 验收） |
| **用于周度/月度或临时性的复盘改善** | ⑫ 创建复盘会议 → `POST /api/reviews/meetings/{mid}/package` 自动生成数据包（含待处理事项+超期清单）；会中 `PATCH .../items/{iid}` 逐条确认/调整并同步 `closed_loop_tasks`；会后 `POST .../minutes` 生成纪要并产出任务；⑬ 逾期任务 `GET /api/closed-loop/tasks?overdue=true` 命中且前端红标 |
| **（溯源卖点）** | ⑭ 每条建议 `GET /api/suggestions` 返回 `evidence_voice_ids`/`evidence_texts`（非空），可打开原声原文复核（B1）；⑮ 建议带 `quantified_target`（从 X% 降到 Y%）（B2）；⑯ 闭环效果曲线 `suggestion_title` 与任务主题一致（B4），标注「演示/真实」数据（B11） |

---

## 8. 风险与开放问题

### 8.1 风险清单

| # | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R-M2-1 | 平台导出字段以真实后台为准：千牛/京麦/抖音导出列名、是否含订单号未现场核对 | 高 | 实施前按 `design/search/评论数据获取方案探索.md` §10 检查单现场核对；模板列映射设计为可配置（`import_templates.column_map`） |
| R-M2-2 | 退货聊天记录可能不带订单号：蓝图明示「需确认退货记录与聊天记录都带订单号」 | 高 | 先做数据样例核查；无订单号时退化为 按商品+时间窗 模糊关联（P2），或人工关联 |
| R-M2-3 | 社媒接入合规与风控：微博/小红书/抖音接口授权、反爬、频率限制 | 中 | 走官方开放接口或授权导出；控制频率；V1.5 试点期小批量验证 |
| R-M2-4 | 互动数口径差异：不同渠道互动量级差异大，直接入机会分会失真 | 中 | 对数归一 + 0.5~1.0 下限（§5.3），渠道分桶归一 |
| R-M2-5 | 会议模式工程量大、需真实复盘节奏对齐 | 中 | 排试点期；会前/会中/会后三段接口解耦，先做会前数据包最小闭环 |
| R-M2-6 | 演示数据穿帮延续：效果曲线仍为手工构造（B11 只标注不换真数据） | 中 | 标注「演示数据」；真实回测归 PRD M3（6.3 只提供触发接口） |
| R-M2-7 | 公网 LLM 依赖：M2 新增 退货标注/会议纪要/专题叙事 多调用点 | 高 | 沿用防幻觉兜底（schema 校验/ai_raw/降级文案）；B5 预跑快照覆盖演示路径 |
| R-M2-8 | 范围膨胀：调整四 + 社媒 + 新品机会同时纳入可能拖期 | 中 | 按 §6 优先级硬切；社媒/新品机会明确 V1.5/试点期，不阻塞演示主线 |

### 8.2 开放问题（需主 Agent 代问用户 / 现场验证）

| # | 问题 | 影响决策 |
|---|---|---|
| O-M2-1 | 企业侧退货记录与客服聊天记录导出是否都带「订单号」字段？导出文件样例能否提供一份？ | 决定调整二 1.4.2 匹配主路径（订单号精确匹配 vs 时间窗模糊匹配） |
| O-M2-2 | 千牛/京东/抖音 评价导出字段清单与入口是否与 `design/search` 探索一致（含问大家、追评、评分）？ | 决定预置模板 `column_map` 与导入入口形态 |
| O-M2-3 | 社媒渠道（微博/小红书/抖音）是否已具备官方授权/数据入口？互动数（点赞/评论/转发）是否可得？ | 决定 1.1.3 接入方式与 L4 曝光因子可用性 |
| O-M2-4 | 复盘会议的真实节奏（周/月/临时）与参与角色、会中确认流程，是否可提供一次真实会议样例？ | 决定调整四 6.2 会议模式的字段与会中交互 |
| O-M2-5 | 报告 Excel 优先导出：是否有标准 Excel 模板样式要求（表头/配色/页签结构）？ | 决定 `xlsx_exporter.py` 版式 |

---

*本 Spec 基于 2026-08-15 的代码（`app/models/`、`app/api/routers/`、`scripts/`、`frontend/src/`）、四份 docs 文档、`design/search/评论数据获取方案探索.md` 与 M2 增强蓝图只读核查撰写；所有「新增」标注均与现有代码核对，未臆造。*
