# eshop-analyst 产品需求文档 PRD / Spec（结构化版）

> 项目：小熊电器「客户原声分析与产品改进挖掘」（黑客松赛题产品）
> 定位：对现有全部开发信息与进度的结构化对齐，作为本项目的正式 PRD/spec 基线
> 依据资料：`design/小熊电器 — 客户原声分析与产品改进挖掘.md`（赛题原文）、`design/挖掘-痛点分析与解决方案.md`（方案）、`README.md`（实现说明）、`docs/deliverability-check.md`（可交付性核查 2026-08-15）、`app/` 代码、`frontend/src/`、`scripts/`、git log（main 单 commit `42aa971`）
> 文档撰写：2026-08-15（requirement-analyst）
> 数据基线：1524 原始 → 1101 去重原声 → 451 投诉 → 6 主题 → 26 机会 → 8 建议；原声日期范围 07-31 ~ 08-03

---

## 1. 产品定位与目标

### 1.1 一句话定位
用 AI 聚类分析客户咨询/评价原声，自动挖掘产品改进机会并输出改进建议报告，把「客服声音 → 产品改进建议」做成自动化闭环。

### 1.2 业务背景（赛题原文要点）
- **企业**：小熊电器股份有限公司，小家电研发、制造及电商零售。
- **痛点**：
  1. 客户原声分散在客服聊天、评价、退货原因、问大家等多个触点，人工翻阅成本极高，基本「做了工单就结束」；
  2. 重复问题多次出现但无归类汇总机制，产品迭代优先级难以量化；
  3. 缺少「从客服声音到产品改进建议」的自动化闭环工具，改进多依赖个案投诉。
- **影响范围**：覆盖全渠道在售产品，客服日接待量数万条，估算每月可挖掘改进机会过百条。
- **期望目标**：提效、内容生成、辅助决策、客户体验。
- **评价重点**：场景价值、AI 应用深度、落地潜力。

### 1.3 产品目标
| 目标 | 说明 | 衡量 |
|---|---|---|
| G1 原声零沉淀 | 多触点原声统一接入、清洗、去重、沉淀 | 可对任意 CSV 渠道执行 M0 导入 |
| G2 问题自动归类 | 重复问题自动聚类成主题并量化声量 | 聚类主题含声量占比、情感、商品分布、趋势 |
| G3 优先级可量化 | 改进机会按可解释公式排序 | 机会分 0-100 可下钻到因子与代表原声 |
| G4 改进建议自动化 | LLM 生成结构化建议 + 人工确认覆盖 | 建议含问题/根因/措施/收益/部门/优先级 |
| G5 闭环可验证 | 建议落地后回到原声数据看声量变化 | PDCA 状态流转 + 效果曲线 |

---

## 2. 用户与场景

| 角色 | 关注点 | 核心场景 |
|---|---|---|
| 客服组长 | 高频问题、话术改进 | 查看 Top10 反馈类型与占比，发现退货/物流类流程问题 |
| 客服主管经理 | 趋势、周报汇报 | 一键生成周报/月报（PPT/PDF）给管理层 |
| 品控团队 | 质量问题、严重度 | 下钻「壶盖解体玻璃炸裂」等高危主题，看代表原声与商品分布 |
| 客服数据运营 | 数据沉淀、量化口径 | 机会分排序，产出改进机会清单 |
| 产品经理 / 研发 | 建议可落地性、证据可回溯 | 审阅 LLM 建议，编辑覆盖，确认派单，跟踪闭环效果 |

关键用户故事：
- 运营上传一份客服原声 CSV → 系统清洗去重 → 自动聚类出主题与代表原声。
- 品控打开机会清单，按「机会分」看 Top 机会，点开能看哪些原声、哪些商品、声量多少。
- PM 收到 LLM 建议（P0/P1 排序），人工复核、可编辑覆盖，确认后进入闭环跟踪。
- 建议落地后回看该主题声量占比曲线是否下降。

---

## 3. 核心功能需求（六大模块）

> 实现状态标注：✅ 已实现并可运行 / 🟡 部分实现 / ❌ 未实现。所有路径为项目内相对路径。

### 模块 1 · 多源接入清洗
**需求**：统一接入多触点原声（客服聊天/评价/退货原因/问大家），去重、去渠道噪声、标准字段（渠道·商品·时间·内容），批次可追踪。
**实现**：✅
- `app/services/ingestion/`：`SourceReader` 抽象 + `csv_reader.py`（BOM/尾列处理、字段映射）+ `cleaning.py`（`<br>` 切句、客服话术降噪、问题关键词检测、情感规则、MD5 去重、内容清洗）。
- `scripts/load_voice_data.py`（M0）：读 `design/` 两个 CSV → 清旧批次 → 写 `sources` + `voices`（含 `content_clean`/`sentences`/`dedup_key`/`raw_json` 快照）。
- 数据要点：`voices` 表含 `emotion_raw/emotion_rule/emotion_llm/emotion_final/is_complaint`、`voice_type`（咨询/问大家）、`product_id/title/url`、`shop_name`、`batch_id`。
- 关键接口：`GET /api/voices`（分页 + product/emotion/is_complaint/keyword 过滤）、`GET /api/voices/stats`。

### 模块 2 · AI 聚类主题挖掘
**需求**：情感二次打标（信号级）→ 中文 Embedding → 密度聚类 → 主题下钻（代表原声/关键词/声量占比/情感/商品分布/趋势）。
**实现**：✅
- 情感二次打标：`app/services/emotion.py`——规则预筛（负/正/纯 QA 咨询直接判定），仅「规则中性且非纯 QA」池走 LLM 补判（分批、失败降级不阻断）。解决赛题样例「中性 80% 淹没问题信号」痛点。
- 聚类：`app/services/clustering/`——`embedder.py`（bge-small-zh-v1.5 512 维，npy 缓存 + Qdrant upsert，Qdrant 不可用降级）、`clusterer.py`（HDBSCAN cosine + 参数扫描 `min_cluster_size [6,8,12]×min_samples [2,3,5]` + 轮廓系数-0.3×噪声率选优 + 噪声点质心余弦回捞）、`keywords.py`（c-TF-IDF）、`representative.py`（质心余弦 Top5 + 多样性约束）、`topic_namer.py`（LLM 命名/分类/严重度/可解决性，12 类预置分类）。
- `scripts/run_clustering.py`（M1）：只对投诉原声（`is_complaint`）聚类，写 `topics` + `topic_memberships`。
- 数据要点：`topics` 表含 `name/description/taxonomy_category/keywords/representative_text/voice_count/share_pct/sentiment_dist/daily_trend/product_dist/severity_llm/solvability_llm/status`。
- 关键接口：`GET /api/dashboard/top10`（最低成果 A）、`GET /api/topics`、`GET /api/topics/{tid}`、`GET /api/topics/{tid}/voices`、`PATCH /api/topics/{tid}`（改名/改分类，置 confirmed）。

### 模块 3 · 问题量化机会识别
**需求**：对每个主题×品类组合量化「机会分」，产出可排序的机会清单与优先级矩阵。
**实现**：✅
- `app/services/scoring.py`：**5 因子机会分** `score = 100 × freq × impact × severity × trend × solvability`（0-100）：
  - frequency：主题×品类投诉声量占比 × 饱和系数；
  - impact：LLM 严重度归一 × 0.6 + 波及产品数占比 × 0.4；
  - severity：负向占比 × 0.5 + LLM 严重度 × 0.3 + 安全词命中 × 0.2（安全词含爆炸/起火/漏电/烧焦等）；
  - trend：3 点线性回归斜率经 tanh 压缩（上升>0.5 / 持平=0.5 / 下降<0.5）；
  - solvability：预置分类难度基线 × 0.5 + LLM 可解决性 × 0.5。
- `scripts/run_opportunities.py`（M2）：主题×品类聚合 → 写 `opportunities`（含 5 因子分项 + 综合分 + rank）。
- 数据要点：`opportunities` 表 26 条（6 主题 × 相关品类），含 `opportunity_score/rank/voice_count/share_pct/frequency_score/impact_score/severity_score/trend_score/solvability_score`。
- 关键接口：`GET /api/opportunities`、`GET /api/opportunities/{oid}`（详情带代表原声）。

### 模块 4 · 改进建议报告
**需求**：LLM 基于主题卡片 + 代表原声生成结构化改进建议（问题描述/证据/建议方案/预期收益/优先级），人工可编辑覆盖、状态流转。
**实现**：✅
- `app/services/suggestion_gen.py`：结构化 JSON 输出 + 防幻觉（JSON schema 校验、根因推测前置【假设】标注、禁止编造数字、`ai_raw` 审计存档）；失败给默认 draft。
- `scripts/run_suggestions.py`（M2）：按机会分 Top N（当前 `--limit 8`）生成，priority 由机会分阈值推导（≥70 P0、≥40 P1、否则 P2）。
- 人工编辑覆盖：`PUT /api/suggestions/{sid}`（就地覆盖 + `is_human_edited=True` + `source=manual` + `edited_at`）+ `POST /api/suggestions/{sid}/confirm`（draft→reviewed→approved→implemented→closed）。`ai_raw` 留存 AI 原始输出。
- 数据要点：`suggestions` 表 8 条，字段 `title/problem_desc/root_cause_hypothesis/measures/expected_benefit/involved_departments/priority/status/source/ai_raw/is_human_edited`。
- 关键接口：`GET /api/suggestions`（可按 status/priority 过滤）、`PUT /api/suggestions/{sid}`、`POST /api/suggestions/{sid}/confirm`。

### 模块 5 · 决策看板与报告
**需求**：概览 KPI、Top10 反馈、机会明细、报告中心（周/月报 + PPT/PDF 导出）。
**实现**：✅
- 后端：`app/api/routers/dashboard.py`（overview/top10）+ `app/services/reporting/`（`aggregator.py` 聚合品类声量/Top 主题/建议/闭环状态、`charts.py`、`narrative.py` LLM 执行摘要、`pdf_exporter.py` reportlab+MSYH、`pptx_exporter.py` python-pptx 含图表与建议清单）。
- 前端：`frontend/src/pages/` Overview（KPI + Top10 + 品类环形图 + 情感分布 + 每日趋势）、Opportunities（优先级矩阵散点 + 机会明细）、Reports（生成表单 + 历史列表 + 预览 + PPT/PDF 导出）。
- 关键接口：`POST /api/reports/generate`、`GET /api/reports`、`GET /api/reports/{rid}`、`GET /api/reports/{rid}/export?format=pptx|pdf`、`GET /api/dashboard/overview`。

### 模块 6 · 闭环跟踪验证
**需求**：建议 → 任务 → 指标时序 → 效果曲线 → PDCA 状态流转。
**实现**：🟡（链路可用，但 demo 数据映射有错配，见盲区 B4）
- `app/api/routers/closed_loop.py`：任务 CRUD（`closed_loop_tasks` 含 owner/department/due_date/status/baseline_metric）+ 指标写入（`task_metrics` 含 share_pct/delta/source）+ `GET /api/closed-loop/effects` 效果曲线。
- `scripts/demo_seed.py`（M4）：幂等注入 3 条演示任务 + 7 条时序指标（壶盖解体 verified 13.3%→8.9%、退货退款 in_progress、充电 open）。
- 关键接口：`GET /api/closed-loop/tasks`、`POST /api/closed-loop/tasks`、`PATCH /api/closed-loop/tasks/{tid}`、`POST /api/closed-loop/tasks/{tid}/metrics`、`GET /api/closed-loop/effects`。

---

## 4. 非功能需求

| 类别 | 需求 | 现状 |
|---|---|---|
| 性能 | 样例 1500 条全流程可分钟级跑通 | ✅ 已达标（本机跑通）；日数万条规模未验证（见盲区 B13） |
| 数据 | PostgreSQL（eshop 库）数仓 + Qdrant 向量 + npy 缓存；导入幂等可重跑 | ✅ |
| 成本 | 情感打标规则预筛减少 LLM 调用；本地 embedding（bge-small） | ✅ |
| 稳定性 | LLM 失败不阻断（打标/命名/建议/摘要均有降级） | 🟡 narrative 空串不兜底（盲区 B8）；依赖公网 DeepSeek API（盲区 B5） |
| 权限 | 无鉴权、无角色区分、CORS `*` | ❌（盲区 B9） |
| 安全 | 敏感项走 `.env` 注入 | 🟡 `conf/llm_settings.json` 明文 API key、`scripts/ssh_deploy.py` 明文 root 密码（均未提交/已 gitignore，但存在泄漏面，见盲区 B12） |
| 可维护性 | 服务分层（api/services/models/clients）+ 幂等脚本 + 参数集中配置 | ✅ `conf/app_config.yaml`（OmegaConf）；prompt 硬编码在 py 内，`conf/prompts/` 为空 |
| 可配置性 | 运行期可改 LLM 配置 | ✅ Settings 页 + `GET/PUT /api/settings/llm`；聚类/评分参数仅配置文件（盲区 B10） |
| 可观测性 | 健康检查、日志 | ✅ `GET /api/health`、`app/core/log.py` |

---

## 5. 验收标准（对照赛题最低成果 A/B/C）

| 最低成果 | 验收标准（可测） | 现状 | 证据 |
|---|---|---|---|
| **A. 展示 ≥1 个品类客户原声聚类结果（Top10 反馈类型及占比）** | `/api/dashboard/top10` 返回 ≥6 主题含名称/数量/占比；前端 Overview 展示 Top10 卡片 | ✅ 达成 | 6 主题：充不进电 13.5% / 壶盖解体玻璃炸裂 13.3%(严重度5) / 退货退款 11.8% / 发货物流 10.6% / 内胆配件 6.9% / 噪音 3.6% |
| **B. 输出 ≥3 条可落地改进建议（含优先级排序）** | `suggestions` ≥3 条，含 problem_desc/measures(≥3 条, 结构/材料/软件/客服话术四层面)/involved_departments/priority，可人工编辑确认 | ✅ 达成 | 8 条（P0×4 / P1×4），1 条已人工编辑（id 33 壶盖解体） |
| **C. 展示改进建议生成工作流 Demo** | M0→M1→M2→M4 全流程脚本可跑通；前端闭环页展示效果曲线；报告可导出 | 🟡 部分达成 | 管线与接口可用；但 4 个「必须」缺口未修：建议无证据原声引用、无量化目标、报告默认空数据、闭环效果曲线 2/3 挂错建议（见 §7 盲区 B1-B4） |

**可交付性判定（沿用 deliverability-check 结论）**：**部分可交付** —— 「AI 起草 + 人工复核后派单」下限已达标；4 个「必须」缺口补齐前，建议每份先人工复核（当前仅 1/8 复核）再派单。

---

## 6. 里程碑与现状

| 阶段 | 内容 | 状态 | 产物/证据 |
|---|---|---|---|
| **Phase 1 · 数据+聚类** | 接入清洗 → 情感二次打标 → Embedding+HDBSCAN → 主题下钻 | ✅ 完成 | `scripts/load_voice_data.py`、`scripts/run_clustering.py`；1101 原声 / 451 投诉 / 6 主题 |
| **Phase 2 · 机会+建议** | 机会评分 → LLM 建议生成 + 人工确认流 | ✅ 完成 | `scripts/run_opportunities.py`、`scripts/run_suggestions.py`；26 机会 / 8 建议 |
| **Phase 3 · 闭环+Demo** | 建议跟踪看板 → 周报导出 → 演示脚本 | 🟡 部分完成 | `scripts/demo_seed.py`、报告 PPT/PDF 导出可用；4 个「必须」缺口未修，演示脚本/解决方案 PPT 未产出 |

**交付物清单**：
- [x] 7 页产品原型 `design/page/`（概览/主题挖掘/改进机会/改进建议/报告中心/闭环跟踪/设置）
- [x] 前端 React 实现 7 页（对应原型全流程）
- [x] 数据接入清洗 + 聚类引擎（Phase 1）
- [x] 机会量化 + LLM 建议生成（Phase 2）
- [x] 闭环跟踪 + 周报导出 + Demo 数据（Phase 3 主体）
- [x] `docs/deliverability-check.md` 可交付性核查
- [ ] 4 个「必须」缺口修复（证据引用/量化目标/默认空报告/闭环错配）
- [ ] 解决方案 PPT + 技术路线说明（赛题期望交付物）
- [ ] 演示稳定性预案（离线兜底/预跑数据/讲解脚本）

---

## 7. 盲区与风险

### 7.1 已解决问题清单（实现已完成并验证）

1. **多触点原声接入与统一字段**：`SourceReader` 抽象 + CSV reader（BOM/尾列/字段映射），`sources` 批次可追踪。
2. **原声清洗**：切句、客服话术降噪、问题关键词检测、MD5 全局去重（1524→1101）、`content_clean` 优先拼接问题句。
3. **情感二次打标**：规则预筛 + 仅不确定中性池走 LLM 补判，成本可控，解决「中性淹没问题信号」痛点（样例中性 80% 中捞回 451 投诉）。
4. **主题自动聚类**：HDBSCAN 参数扫描 + 噪声回捞 + c-TF-IDF 关键词 + LLM 命名/严重度/可解决性打分。
5. **机会量化**：5 因子可解释机会分 + 排名 + 主题×品类组合，支持下钻代表原声。
6. **建议生成防幻觉**：JSON schema 校验、根因【假设】标注、禁止编造数字、`ai_raw` 审计存档。
7. **人工编辑覆盖与状态流转**：AI 区与人工区并读同一行、就地覆盖优先；`is_human_edited/edited_at` 记录；draft→reviewed→approved→implemented→closed。
8. **报告交付**：周/月报聚合 + LLM 执行摘要 + PPT/PDF 导出（中文 MSYH）。
9. **闭环跟踪**：任务 CRUD + 指标时序 + 效果曲线 + PDCA 状态。
10. **最低成果 A/B/C 全覆盖**：top10 接口、8 条建议、全流程 Demo 数据。
11. **工程化基础**：幂等 init_db/load/run 脚本、`.env` 敏感项注入、LLM 配置运行期可改、健康检查。

### 7.2 未解决盲区清单（按优先级）

#### P0 · 演示前必须修复（直接影响可交付性与 Demo 可信度）

| # | 盲区 | 影响 | 建议修复 |
|---|---|---|---|
| B1 | **建议缺证据原声引用（必须）**：`suggestions` 行无 `voice_id`/原声原文，`problem_desc` 是 AI 转述；`representative_text` 只挂在机会详情，与建议未关联 | 工程师无法定位原始原声/工单复核，建议不可回溯；评价重点「落地潜力」打折 | `SuggestionORM` 增 `evidence_voice_ids`/`evidence_texts` 字段（从 opportunity/topic 代表原声带入），`/api/suggestions` 返回；建议编辑表单展示原声引用 |
| B2 | **建议缺量化目标（必须）**：`expected_benefit` 全为定性（"降低故障率"），无「从 X% 降到 Y%」；闭环 `baseline_metric.target` 有目标值但未绑定到建议 | 无法验收改进效果，闭环「可验证」名不副实 | 建议生成 prompt 增加「预期收益量化」（引用 baseline 与目标值），`expected_benefit` 支持量化模板；demo_seed 建立 suggestion↔target 绑定 |
| B3 | **报告默认周期与数据日期错配（必须）**：数据日期 07-31~08-03，接口默认近 7 天（08-08~08-15）→ 默认生成 `total_voices=0` 空报告、执行摘要写「总量为 0」 | 演示现场默认操作即出空报告，观感灾难 | 默认周期改为「覆盖数据实际日期范围」或强制要求选择周期；前端 Reports 页默认填入数据日期范围 |
| B4 | **闭环 demo 建议链接错配（必须）**：`demo_seed.py` 按建议 **id 顺序**取前 3 条映射，与任务标题不对应——退货退款任务挂在「充电故障」建议、充电任务挂在「退货流程」建议（仅壶盖 1/3 正确） | 演示效果曲线 2/3 挂在错误建议上，造成因果误导，直接伤害演示说服力 | 改为按建议标题关键词匹配（`match_title` 已在 DEMO_TASKS 定义但未使用），回退时显式告警 |
| B5 | **演示稳定性无预案**：全链路依赖外部 PostgreSQL/Qdrant/**公网 DeepSeek API**；LLM 偶发失败（narrative 空、chat_json 需加大 max_tokens 重试） | 演示现场断网/API 限流即失败，无离线兜底 | 预跑数据快照 + 本地 LLM 降级/缓存上次结果；准备演示讲解脚本与预生成报告 |

#### P1 · 提升 AI 应用深度与说服力

| # | 盲区 | 影响 | 建议修复 |
|---|---|---|---|
| B6 | **建议行缺机会分数/严重度**：`/api/suggestions` 不返回 `opportunity_score/severity_score`，仅 P0/P1/P2；排级依据不可见 | 「优先级可量化」闭环断裂，评审追问排级依据时无法解释 | `_to_dict` 联表返回机会分项；前端建议卡展示 score 与严重度徽标 |
| B7 | **人工编辑保护缺失**：`run_suggestions.py` 重跑 `delete(SuggestionORM)` 清空整表（含人工编辑成果）；`source` 是 toggle（`manual if !=ai else ai`，多次编辑回翻回 ai，id 33 已现 `source=ai + is_human_edited=True`） | 重跑管线丢人工成果；来源标记不可信 | 重跑改按机会增量 upsert、人工编辑行跳过；`source` 改为单向置 manual，`is_human_edited` 用于列表置顶/标记 |
| B8 | **narrative 偶发为空**：`generate_narrative()` 仅对异常兜底，LLM 返回空串（`text.strip()==""`）不兜底，直接落空串 | 部分报告执行摘要缺失 | 空串同样走降级文案；可加 1 次重试 |
| B9 | **全渠道接入未覆盖**：仅实现 2 个 CSV（天猫咨询+问大家）；赛题描述覆盖客服聊天/评价/退货原因/问大家多触点；`SourceReader` 抽象在但无京东聊天/评价/退货原因 reader | 与赛题「全渠道」场景有落差，落地潜力受限 | 补京东聊天/评价/退货原因 CSV reader（复用 `SourceReader` + `CsvVoiceReader`），字段映射对齐 |
| B10 | **主题确认闭环前端缺失**：后端 `PATCH /topics/{tid}` 可改名/置 confirmed，但前端 Topics 页无编辑/确认入口，`topics.status` 永远 pending | 人机协同的「AI 命名 → 人工确认」流转走不通 | Topics 页补编辑/确认交互（复用后端已有接口） |
| B11 | **演示数据真实性弱**：`demo_seed.py` 手工构造「改进后曲线」（非真实回测），baseline/target 与主题实际 share_pct 仅部分吻合 | 「闭环可验证」是演示亮点，但人工数据易被追问穿帮 | 效果曲线标注「演示数据」；或基于真实主题 share_pct 生成验证期曲线 |
| B12 | **聚类可信度未展示**：主题 silhouette/噪声率等质量指标仅在脚本日志，前端不展示；无与人工标签一致性评估 | 评价重点「AI 应用深度」缺少可展示的量化证明 | 聚类质量指标（silhouette/noise/主题数/参数）入库并在 Topics 页展示 |

#### P2 · 产品化 / 工程化 / 安全

| # | 盲区 | 影响 | 建议修复 |
|---|---|---|---|
| B13 | **权限与多用户缺失**：无登录鉴权、CORS `*`、无角色区分、无操作审计 | 多角色（品控/客服/PM）协作场景无法落地，企业环境不可用 | 引入轻量鉴权（API key / 简单角色），前端按角色控制编辑入口 |
| B14 | **可配置性不足**：聚类参数/机会分权重/关键词词典（`cleaning.py COMPLAINT_TOPIC_KW`）硬编码，新品类/新触点需改代码重跑 | 扩展至全渠道多品类时维护成本高 | 词典/阈值外置到配置或数据库；评分权重做成可调 |
| B15 | **部署运维缺失**：无 Docker/compose、无 systemd/CI、无一键部署脚本；`ssh_deploy.py` 手工 SSH | 现场/服务器部署繁琐，无法快速迁移演示环境 | 补 docker-compose（PG+Qdrant+backend+frontend）+ 部署文档；SSH 密码改环境变量 |
| B16 | **数据规模与性能未验证**：HDBSCAN 全量内存向量（451 条小样本）；样例仅 4 天日期、6 SKU；日数万条接待量下聚类耗时/内存未评估 | 赛题宣称「日数万条」与实现规模差距大 | 规模压测；必要时引入 UMAP 降维/增量聚类（设计文档原选型） |
| B17 | **无测试**：无单元/集成测试，回归靠手工核查 | 改代码易回归，交付信心不足 | 为 scoring/suggestion_gen/emotion 补单测；为关键接口补集成冒烟 |
| B18 | **安全暴露面（已修复 2026-08-16）**：`scripts/ssh_deploy.py` 曾明文 root 密码、`conf/llm_settings.json` 曾明文 API key | 若误提交/泄露即服务器沦陷 | ✅ 已改：ssh 密码读 `SSH_PASSWORD` 环境变量；LLM key 存根 `.env` 经 `${oc.env:...}` 注入；`ssh_deploy.py` 已从 git 历史移除并 gitignore |
| B19 | **git 卫生**：main 单 commit「完整实现」，工作区含未提交修改（`frontend/src/main.tsx`、`vite.config.ts`）+ 未跟踪文件（`docs/`、`scripts/ssh_deploy.py`、`frontend/src/vite-env.d.ts`） | 无分支/PR 流程，代码演进不可追踪 | 拆提交、敏感文件入 gitignore、后续迭代走分支 + MR |
| B20 | **交付物缺口**：解决方案 PPT / 技术路线说明未产出（赛题期望成果含 PPT + 技术路线） | 赛题「期望成果」未全部覆盖 | 基于本 PRD 出解决方案 PPT + 技术路线说明 |

### 7.3 设计-实现偏差记录（方案文档 vs 实际实现）

| 项 | 设计方案（`design/挖掘-痛点分析与解决方案.md`） | 实际实现 | 影响 |
|---|---|---|---|
| 降维 | UMAP 降维后聚类 | ✅ 已实现（2026-08-21）：`umap_reduce.py` 先把 bge 512 维降到 8 维（cosine），再对降维结果做 HDBSCAN（euclidean）；`conf/app_config.yaml` 新增 `umap:` 段可调 | 原直接 512 维 HDBSCAN 已替换 |
| 机会分公式 | 影响面 × 严重度 × 可行性（3 因子） | 5 因子（frequency/impact/severity/trend/solvability） | 更细，但需向评审说明口径 |
| 情感打标粒度 | 每条**句子**打标 | 整条原声（`content_clean` 拼问题句）打标 | 信号级目标部分达成，句级标记仍在 `sentences` 字段 |
| Qdrant 用途 | 去重 + 代表原声召回 | ✅ 已接入（2026-08-21）：Qdrant 语义去重（`semantic_dedup.py`，相似度 ≥ `cluster.dedup_threshold` 0.85 标 `is_duplicate`/`dup_of_voice_id`）+ 代表原声 Qdrant 检索（`representative.py` 用 `search()` 召回簇质心近邻）；MD5 仅作 DB 唯一键 | 向量检索能力已启用（去重/召回主链路） |
| Elasticsearch | 可选全文检索 | 未接入任何路由 | 配置有、功能无 |
| 技术栈 | PostgreSQL + Qdrant + HDBSCAN + DeepSeek + React | 与方案一致（前端由静态原型升级为 React 实现） | — |

---

## 8. 下一步建议（按优先级）

1. **演示前（P0）**：修 B1-B4 四个「必须」缺口（证据引用、量化目标、默认报告周期、闭环错配）+ B5 演示稳定性预案。
2. **提升说服力（P1）**：B6 建议展示机会分、B7 人工编辑保护、B8 narrative 兜底、B10 主题确认 UI、B11 演示数据标注。
3. **产品化（P2）**：B9 全渠道接入、B13 权限、B14 可配置化、B15 部署、B19 git 卫生、B20 交付物补齐。
4. 修复后重跑 `docs/deliverability-check.md` 的核查流程，验收达标后再向企业演示。
