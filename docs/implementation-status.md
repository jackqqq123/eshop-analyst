# eshop-analyst 实现进度核查报告（独立实现侧核查）

- 核查人：senior-programmer（独立核查，与 requirement-analyst 的 `docs/prd-spec.md` 交叉验证）
- 核查时间：2026-08-15
- 核查方式：只读——读代码（app/services、scripts）、查库（PostgreSQL eshop 库）、对运行中服务做只读 GET、前端 tsc 只读类型检查。未改业务代码、未跑写数据脚本。
- 运行态：后端 `127.0.0.1:8076` 运行中（PID 13036）、前端 `127.0.0.1:5174` 运行中（Vite，`/eshop-analyst/app/` 子路径）、PostgreSQL 5432 / Qdrant 6333 / ES 9200 均 LISTEN。
- git：HEAD = `origin/main` = `42aa971`（单 commit「feat: 小熊电器客户原声分析与产品改进挖掘完整实现」，已推送）。**注意：当前运行中的前端依赖未提交修改**（`frontend/vite.config.ts` 加 `base:/eshop-analyst/app/`、`frontend/src/main.tsx` 加 basename），另有未跟踪文件 `docs/`、`scripts/ssh_deploy.py`、`design/roadshow-bg/`。

---

## 1. 实现完整度（逐模块）

总体：六大模块骨架全部存在且是**真实现（非占位/demo 壳）**，代码量 ~3500 行 Python + ~1700 行前端 TSX。4 个模块达到完整可用，1 个简化，1 个链路可用但有 demo 数据缺陷。

| 模块 | 判定 | 实现载体（关键文件） | 核查证据 |
|---|---|---|---|
| 1 多源接入清洗 | ✅ 完整 | `app/services/ingestion/`（base/csv_reader/cleaning）+ `scripts/load_voice_data.py`（M0） | `SourceReader` 抽象 + CSV reader（BOM/尾列/字段映射，`csv_reader.py` 57 行）；`cleaning.py` 175 行：`<br>`/中文标点切句、客服话术降噪正则、10 类问题关键词库、情感规则、MD5 全局去重、`content_clean` 优先拼问题句。双 CSV 入库，`sources` 批次追踪 |
| 2 AI 聚类主题挖掘 | ✅ 完整 | `app/services/emotion.py` + `app/services/clustering/`（clusterer/embedder/keywords/representative/topic_namer）+ `scripts/run_clustering.py`（M1） | 情感二次打标（规则预筛→仅中性非 QA 池走 LLM，分批+失败降级）；HDBSCAN 参数扫描（6/8/12 × 2/3/5）+ 轮廓系数-0.3×噪声率选优 + 噪声点质心余弦回捞；c-TF-IDF 主题词；LLM 命名/严重度/可解决性。只对投诉原声（451 条）聚类 |
| 3 问题量化机会识别 | ✅ 完整 | `app/services/scoring.py`（98 行）+ `scripts/run_opportunities.py`（M2） | **5 因子机会分** `100×freq×impact×severity×trend×solvability`，每因子有独立可解释公式（频次饱和抑制、安全词 critical_word 命中、3 点线性回归趋势、分类难度基线×LLM 可解决性）。写 26 条 opportunity + rank |
| 4 改进建议报告 | ✅ 完整（有缺口） | `app/services/suggestion_gen.py` + `scripts/run_suggestions.py` + `PUT/POST /api/suggestions/...` 人工编辑/确认流 | LLM 结构化 JSON 输出 + 防幻觉（schema 校验、根因【假设】标注、禁编数字、`ai_raw` 审计存档）+ 失败默认 draft 兜底。人工「就地覆盖」编辑优先 + draft→reviewed→approved→implemented→closed 状态流 |
| 5 决策看板与报告 | ✅ 完整 | `app/services/reporting/`（aggregator/charts/narrative/pdf_exporter/pptx_exporter）+ 前端 7 页 | 报告聚合（品类声量/Top10/建议/闭环）+ LLM 执行摘要 + PPT（python-pptx 含图表/建议表/闭环页）/PDF（reportlab+MSYH）导出，实测导出 200。前端 Overview/Opportunities/Reports 等 7 页均为真实视图（150~350 行/页） |
| 6 闭环跟踪验证 | 🟡 简化（链路可用，demo 数据有错配） | `app/api/routers/closed_loop.py` + `scripts/demo_seed.py`（M4） | 任务 CRUD + 指标写入 + 效果曲线接口完整；**但 demo 种子按建议 id 顺序映射、与任务标题错位**（见 §5 差距 4）；且效果曲线为手工构造「改进后数据」（`source=manual`），非真实回测 |

补充判断：**无任何模块是纯占位**。相对最弱的两处是模块 6（闭环数据为 demo 手工数据 + 关联错配）与模块 5 的报告默认周期（默认近 7 天与数据日期错位 → 默认生成空报告，见 §5 差距 3）。

## 2. 数据现状（已入库，与 PRD 基线一致）

PostgreSQL `eshop` 库，实际行数（查库确认）：

| 表 | 行数 | 说明 |
|---|---|---|
| voices | 1101 | 1524 原始（1500+24 CSV 行）→ MD5 去重后 1101；`is_complaint`=451；emotion_final：negative 448 / neutral 617 / positive 36 |
| topics | 6 | 真实聚类主题（见下），`status` 全 pending（前端无确认入口） |
| topic_memberships | 269 | 主题-原声归属（451 投诉中被归簇的部分，其余为噪声/未回捞） |
| opportunities | 26 | 6 主题 × 相关品类组合，含 5 因子分项 + rank |
| suggestions | 8 | 机会 Top8 生成（id 33~40），P0×4 / P1×4；1 条人工编辑（id 33，reviewed）；7 条 AI draft |
| closed_loop_tasks | 3 | 壶盖(verified) / 退货(done) / 充电(verified)，含 baseline_metric 量化目标 |
| task_metrics | 7 | 3 任务时序指标；任务 5 仅 1 点（无下降趋势） |
| report_snapshots | 7 | 周报快照（含 4 条测试产物，如 narrative-retest/period-correct-test） |
| sources | 2 | tmall_cs_zixun(1500 行) / tmall_wendajia(24 行)，均 imported |

**聚类 6 主题真实存在**（与 README/PRD 完全一致）：

| 主题 | 类目 | 声量 | 占比 | LLM 严重度 | 可解决性 |
|---|---|---|---|---|---|
| 充不进电 | 充电 | 61 | 13.53% | 4 | 3 |
| 壶盖解体玻璃炸裂 | 故障 | 60 | 13.30% | 5 | 4 |
| 退货退款纠纷 | 退货 | 53 | 11.75% | 4 | 2 |
| 发货物流咨询 | 物流 | 48 | 10.64% | 2 | 4 |
| 内胆配件咨询 | 其他 | 31 | 6.87% | 2 | 1 |
| 噪音大 | 噪音 | 16 | 3.55% | 3 | 3 |

Qdrant：`eshop_voice` collection 1101 点 / 512 维 cosine；`indexed_vectors_count=0`（HNNS `full_scan_threshold=10000`，1101 点未建索引走全量扫描，功能不受影响）。npy 缓存 `data/embeddings/voice_emb.npy` + `voice_ids.json` 就绪。

## 3. 接口就绪度（只读 GET 实测，均 200）

| 接口 | 实测 | 对应模块 |
|---|---|---|
| `GET /api/dashboard/overview` | 200（1.2KB：1101/451/40.96%、品类声量、情感、日趋势、主题/建议/闭环计数） | 5 |
| `GET /api/dashboard/top10` | 200（6 主题+占比） | **最低成果 A** |
| `GET /api/topics` / `{tid}` / `{tid}/voices` / `PATCH {tid}` | 200（主题卡数据全字段） | 2 |
| `GET /api/opportunities` | 200（10KB：26 条 5 因子分项） | 3 |
| `GET /api/suggestions` | 200（8.9KB：8 条建议全字段） | 4 |
| `GET /api/voices?limit=2` | 200（11KB：分页+字段） | 1 |
| `GET /api/closed-loop/effects` | 200（1.1KB：3 任务效果曲线） | 6 |
| `GET /api/closed-loop/tasks` | 200 | 6 |
| `GET /api/reports` / `{rid}` / `{rid}/export?format=pptx\|pdf` | 200（pptx 101KB / pdf 198KB 实测导出成功） | 5 |
| `GET /api/health` | 200（含 PG/Qdrant 状态） | 运维 |
| `GET /api/settings/llm` | 200（Key 打码） | 运维 |

前端代理实测：`http://127.0.0.1:5174/api/topics` 200，Vite `/api` 代理到 8076 正常。

## 4. 测试 / 可运行性

- **无测试**：项目内无 `tests/` 目录、无 pytest 配置、无 `test_*.py`（grep 全项目确认）。仅有 `data/exports/test_report.*` 属导出调试产物。回归靠手工核查。
- **前端可构建**：`npx tsc --noEmit -p tsconfig.app.json` 通过（exit 0）；`dist/` 已存在（曾构建成功）；`pnpm dev` 运行中，页面加载 200。依赖已装（node_modules 在）。
- **后端可运行**：uvicorn 8076 运行中，lifespan 初始化 PG+Qdrant 正常，全部路由挂载（`app/main.py` 8 个 router）。
- **README 启动步骤可执行性**：7 步脚本（init_db → load_voice_data → run_clustering → run_opportunities → run_suggestions --limit 8 → demo_seed → 起后端 → 起前端）全部存在且为幂等实现（清旧批次再插）；DB 现状即按该链路跑出的结果（batch 数据一致）。LLM Key 在 `conf/llm_settings.json`（gitignored，实际已配置 DeepSeek key）。
- **细节偏差**：README 未提 vite `base:/eshop-analyst/app/`（未提交的本地改动，部署到根路径/其他子路径会 404）；README 写「6 SKU」但库中 distinct product_id=5。

## 5. 与赛题承诺的差距（实现侧还差什么）

### 最低成果对照（prd-spec.md §5 的判定与本核查一致）

| 最低成果 | 现状 | 判定 |
|---|---|---|
| A. 展示 1 品类聚类结果（Top10 反馈类型及占比） | `/api/dashboard/top10` 6 主题含名称/数量/占比，前端 Overview 展示 | ✅ 达成 |
| B. 输出 ≥3 条可落地改进建议（含优先级） | 8 条（P0×4/P1×4），字段齐全，1 条人工编辑过 | ✅ 达成（数量达标，质量见下） |
| C. 改进建议生成工作流 Demo | M0→M1→M2→M4 管线全通、接口可用、报告可导出 | 🟡 部分达成（4 个「必须」缺口未修） |

### 必须修复（演示现场会翻车，与 prd-spec B1-B4 交叉确认）

1. **建议缺证据原声引用**：`suggestions` 行无 voice_id/原文，`problem_desc` 为 AI 转述，不可回溯复核（落地潜力打折）。
2. **建议缺量化目标**：`expected_benefit` 全定性，闭环 `baseline_metric.target` 有值但未绑到建议，无法验收效果。
3. **报告默认周期空数据**：数据日期 2026-07-31~08-03，接口默认近 7 天（08-08~08-15）→ **默认点生成即 `total_voices=0` 空报告、摘要写「总量为 0」**。现场演示默认操作必出空报告。
4. **闭环 demo 建议链接错配**：`demo_seed.py` 按建议 **id 顺序**取前 3 条（`DEMO_TASKS` 里 `match_title` 定义了但没用）：
   - 退货退款任务 → 挂「充电故障高发」建议 ✗
   - 充电任务 → 挂「优化退货流程」建议 ✗
   - 仅壶盖任务 → 挂「壶盖解体」建议 ✓（1/3 正确）
   - 效果曲线 2/3 挂在错误建议上，因果误导；且任务 5 只有 1 个指标点（无下降曲线）。
5. **演示稳定性无预案**：全链路依赖公网 DeepSeek API + 本地 PG/Qdrant；narrative 偶发返回空串（`generate_narrative` 对空串不兜底，4 次生成出现 1 次）；无离线降级/预跑快照/讲解脚本。

### 其他实现侧差距（影响评价重点「AI 应用深度 / 落地潜力」）

6. **聚类可信度不可见**：silhouette/噪声率/参数只在脚本日志，前端 Topics 页不展示，评审无法看到「AI 深度」的量化证明。
7. **建议缺机会分/严重度**：`/api/suggestions` 只返回 P0/P1/P2，不返回 opportunity_score/severity 分项，排级依据不可见。
8. **人工编辑保护缺失**：重跑 `run_suggestions.py` 会 `delete(SuggestionORM)` 清空整表（含人工编辑成果）；`source` 是 toggle（多次编辑回翻为 ai，id 33 已现 `source=ai + is_human_edited=True` 组合）。
9. **主题确认闭环前端缺失**：后端 `PATCH /topics/{tid}` 可置 confirmed，前端 Topics 页无编辑/确认入口，6 个主题 status 全 pending。
10. **闭环数据为手工构造**：效果曲线 `source=manual`，非真实回测，易被追问穿帮（建议标注「演示数据」或按真实 share 生成）。
11. **全渠道未覆盖**：仅 2 个 CSV（天猫咨询+问大家），赛题描述的多触点（评价/退货原因等）未接，`SourceReader` 抽象在但无对应 reader。
12. **建议覆盖失衡**：8 条建议中 4 条是「退货退款」类（35/36/38/39），「发货物流」仅 1 条、「噪音」「内胆」无建议，Demo 展示覆盖面偏窄。
13. **无测试**（§4）：无单元/集成测试，改代码易回归。
14. **安全暴露面（已修复 2026-08-16）**：`scripts/ssh_deploy.py` 曾明文 root 密码、`conf/llm_settings.json` 曾明文 API key——现已改为 ssh 密码读 `SSH_PASSWORD` 环境变量、LLM key 存根 `.env`，且 `ssh_deploy.py` 已从 git 历史移除。
15. **git 卫生**：main 单 commit、工作区含未提交修改（vite base/main.tsx）+ 未跟踪文件（docs/、ssh_deploy.py、roadshow-bg/）；**当前演示运行态依赖未提交的前端改动**，若换环境 checkout 干净代码，前端无法在 `/eshop-analyst/app/` 子路径加载。
16. **交付物缺口**：解决方案 PPT / 技术路线说明未产出（赛题期望成果之一）。

### 与 prd-spec.md 的交叉验证结论

本核查（实现侧、只读实测）与 requirement-analyst 的 `docs/prd-spec.md`（结构化 PRD + 盲区盘点）在以下要点**完全一致**：模块实现程度（1-5 ✅、6 🟡）、数据基线（1101/451/6/26/8）、最低成果 A/B 达成、C 部分达成、4 个「必须」缺口（证据引用/量化目标/默认空报告/闭环错配）及 B5-B20 盲区。无矛盾发现；本报告额外补充了 3 点独立观察：distinct product_id=5（README 写 6 SKU）、Qdrant 1101 点未建索引（<1 万阈值全量扫描，功能正常）、report_snapshots 含 4 条测试产物会污染报告列表展示。

---

## V2-M4 验收标准对照（PRD §10，2026-08-15 抽查）

> 对照 PRD v2.1 §10 验收标准（调整方案 7 项 + 12 条建议），标注 V2-M4 交付后达成项。核实方式：接口实测（8076）+ 前端构建（tsc）+ 查库。

| # | 验收项 | 达成 | 证据 |
|---|---|---|---|
| 1 | 技术文档 `/api/docs/data-schema` 与 `/openapi.json` 可访问；前端技术文档页 | ✅ | V2-M1 F4 已实现；开放接口清单含 V2-M4 新增 `/api/decisions/action-list`、`/api/integrations/*`、`/api/product-settings`（FastAPI OpenAPI 自动纳入） |
| 2 | 数据录入：类型切换/字段校验/批次可见/过程可视化/API 连接器配置 | ✅ | V2-M1 F3 已实现（`/data-entry`、`/dataflow`） |
| 3 | 店铺/商品页自动生成 + 补充字段编辑 + 改进机会 | ✅ | V2-M2 F5 已实现；V2-M4 F2 叠加产品统计窗口到商品详情指标 |
| 4 | 主题挖掘按店铺/产品/时间筛选 + localStorage | ✅ | V2-M2 F6/F7 已实现 |
| 5 | 改进机会退货率维度（return_rate_score）+ 筛选 | ✅ | V2-M2 F7 已实现（migrate_v2_m2 回填） |
| 6 | 改进跟踪：列表分页/搜索/模态框流转 + 流程视图 | ✅ | V2-M3 F8 已实现（`/improvement-tracking` 双视图） |
| 7 | 效果曲线独立页签 + 产品筛选 + window + 措施落地线 + 判定 | ✅ | V2-M3 F9 已实现（`/effects`）；V2-M4 M5 补 data_source 标注（auto/na/demo 徽标） |
| 12条建议-优先级 | 行动清单（综合优先级 + 依据展开 + 推 OA） | ✅ | **V2-M4 F11**：`/api/decisions/action-list` + `Decisions.tsx`（priority_basis 展开） |
| 12条建议-OA | 建议/任务推送 OA + 对外 webhook 回调 | ✅ | **V2-M4 F12**：`/api/integrations/oa/push`（mock 回执兜底）+ `/webhook`（token 鉴权+幂等）+ push-logs + `Integrations.tsx` |
| 12条建议-产品跨度 | 每产品统计时间跨度配置 | ✅ | **V2-M4 F2**：`product_settings` + `/api/product-settings` + `ProductSettings.tsx`；metrics/overview 与 products/{pid} 生效 |
| 12条建议-七日环评 | 近 7 日评价/退货/声量趋势 + 措施线 + 判定 | ✅ | V2-M3 F9 效果曲线；V2-M4 M5 数据来源标注不误导为真实回测 |
| 12条建议-订单 | 真实订单导入 + 退货率 8.9% 复现 | ✅ | V2-M1 F3 订单导入（280 行，退货率 8.93%） |
| 报告体验指标 | 报告 data 含 好评率/退货率 块 | ✅ | **V2-M4 M5**：`aggregator.py` 增 `experience_metrics`（无数据「暂无」）+ Reports.tsx 渲染 |

**V2-M4 新增验证点**：
- `GET /api/decisions/action-list` 返回 8 条建议按 priority_score 排序（51.45→39.72，P0×1/P1×6/P2×1）。
- `POST /api/integrations/oa/push`：配置 webhook_url 时 pushed=true + 写回 oa_ticket_no；未配置返回 MOCK 回执。
- `POST /api/integrations/webhook`：错误 token→401；新 ticket→processed 并更新建议/任务状态+同步闭环；同 ticket 重复→duplicate。
- `GET /api/metrics/overview?product_id=832406608200`（无 window）：window=自定义 [2026-07-02,2026-08-01]，voice_total 366→109、return_rate 12.12%→6.82%，证明 F2 窗口生效。
