# eshop-analyst 改进建议可交付性核查报告

- 核查时间：2026-08-15
- 核查方式：只读（查库 / 调用只读接口 + 任务要求的 `POST /api/reports/generate` 与导出接口验证）
- 服务状态：后端 FastAPI `127.0.0.1:8076` 运行中，Qdrant `6333/6334` 运行中，前端 `5173` 运行中，PostgreSQL `5432`（库 `eshop`）运行中
- 数据规模：1101 去重原声 → 451 投诉 → 6 主题 → 26 机会 → 8 建议

---

## 1. 建议数据现状

**数量**：`suggestions` 表 8 条（`run_suggestions.py --limit 8` 从机会评分 Top8 生成）。

**内容结构完整性**（8/8 全部非空）：
- `title`（改进建议标题）、`problem_desc`（问题描述）✓
- `root_cause_hypothesis`（根因假设，推测均带 `【假设】` 前缀）✓
- `measures`（落地措施 3~4 条，覆盖 结构/材料/软件/客服话术 四个层面，无空条）✓
- `expected_benefit`（预期收益，定性描述）✓
- `involved_departments`（涉及部门：研发/品控/客服/市场/IT）✓
- `priority`（P0 4 条 / P1 4 条，由 opportunity_score 阈值 ≥70 P0、≥40 P1 推导）✓

**内容质量样例**（人工抽读）：
- id 33「壶盖解体玻璃炸裂紧急整改（高频高危）」：措施含 结构卡扣/螺纹、材料 PPS/高硼硅+均质化、冷热冲击品控测试、客服快速退换机制；问题描述准确转述原声（"使用十几次后壶盖完全解体"）。
- id 34「充电故障高发」、id 37「内胆配件信息透明化」等：措施具体、非空泛话术，分类归属清晰。

**字段覆盖与工程师落地所需对照**：

| 落地所需要素 | 现状 |
|---|---|
| 问题描述 | ✓ 有（AI 转述，非原文） |
| 证据原声引用 | ✗ 建议行无 voice_id / 原文引用；仅 opportunity 详情接口带 `representative_text`（每主题 4~5 条），与建议未关联 |
| 严重度 / 机会分数 | ✗ 建议行不存 opportunity_score/severity，`/api/suggestions` 也不返回，仅有 P0/P1/P2 优先级；需 join opportunities 表才能拿到 |
| 落地建议 | ✓ 有（measures，四层面具体措施） |
| 负责人建议 | ✓ 有（involved_departments 涉及部门） |

## 2. 人工编辑覆盖

**机制存在**：
- 后端 `PUT /api/suggestions/{sid}` 可编辑全部字段，编辑后置 `is_human_edited=True`、`edited_at` 记录、`source` 置 manual；`POST /suggestions/{sid}/confirm` 支持状态流转（draft→reviewed→approved→implemented→closed）。
- 前端 `Suggestions.tsx` 有编辑表单 + 保存 + confirm 按钮。
- "人工编辑优先"实质靠**就地覆盖**实现：编辑直接改同一行字段，任何读取链路（列表 / 报告聚合 `aggregator.py`）自然读到人工编辑后的内容，无独立 AI 快照会覆盖人工结果（`ai_raw` 仅作审计留存）。

**现状数据**：8 条中 1 条人工编辑过（id 33，`is_human_edited=True`，status=reviewed），其余 7 条纯 AI、draft。

**缺口**：
- `scripts/run_suggestions.py` 重跑时 `delete(SuggestionORM)` **清空整表**（含人工编辑的），无保护/覆盖保护机制 —— 重跑管线会丢人工成果。
- `source` 字段编辑逻辑是 toggle（`manual if != ai else ai`），多次编辑会回翻回 "ai"（id 33 已现 source=ai + is_human_edited=True 的组合）。
- `is_human_edited` 标志未被任何读取/聚合路径用于置顶或标记，仅作记录。

## 3. 报告交付物

**生成**：`POST /api/reports/generate` 可用（HTTP 200，落快照，status=done）。存量 4 条 + 本次验证新增 3 条测试快照（id 5/6/7）。

**导出**：`GET /api/reports/{id}/export?format=pptx|pdf` 均正常：
- pptx 61KB（PK zip 头，含图表 + 建议清单表 + 闭环状态）
- pdf 105KB（%PDF 头，reportlab + MSYH 中文字体）

**重要数据问题**：
- 原声日期范围为 **07-31 ~ 08-03**，而接口默认周期 = 今天前推 7 天（08-08 ~ 08-15），**默认生成的报告 `total_voices=0`、图表为空**、执行摘要里写"客户原声总量为 0"。传入正确周期（07-28~08-05）后聚合正常（1101 原声 / 6 产品 / 6 主题 / 8 建议）。前端 Reports.tsx 有周期输入框但默认空 → 走服务器默认近 7 天 → 默认流程产出空报告。
- **narrative（执行摘要）偶发为空**：本次 4 次生成中 1 次返回空串。`generate_narrative()` 仅对异常兜底降级文案，对 LLM 返回空文本（`text.strip()==""`）不兜底，直接落空串。

## 4. 闭环验证数据

- `closed_loop_tasks` 3 条 + `task_metrics` 7 条，`/api/closed-loop/effects` 正常返回各任务效果曲线（share_pct 时序 + delta，baseline/target 齐全，如"壶盖解体投诉占比 13.3% → 目标 6.0%"）。
- `scripts/demo_seed.py` 幂等（先清后插），数据就绪。
- **链接错配问题**：demo 任务按建议 **id 顺序**映射（`sorted by id` 取前 3 条），与任务标题不对应：
  - task #4「退货退款流程客服话术优化」→ 挂在建议 id 34「充电故障高发」上 ✗
  - task #5「抽水器充电电路可靠性优化」→ 挂在建议 id 35「优化退货流程与质量保障」上 ✗
  - 仅 task #3「养生壶盖结构加强迭代」→ 建议 id 33「壶盖解体」✓ 正确。
  - 即闭环效果曲线有 2/3 挂在了错误建议上，展示时会造成因果误导。
- 闭环 baseline 的量化目标（target）存在，但未与 suggestion.measures 打通（建议本身不带量化目标）。

## 5. 缺口清单（若要交付给工程师）

按重要性排序：

1. **建议缺证据原声引用（必须）**：建议行无 voice_id / 原声原文引用，`problem_desc` 是 AI 转述。工程师无法定位到具体原声/原始工单复核；`representative_text` 只挂在机会详情，未与建议关联。
2. **建议缺量化目标（必须）**：`expected_benefit` 全为定性（"降低故障率""提升满意度"），无"从 X% 降到 Y%"类量化成功标准；闭环 baseline.target 有目标值但未绑定到建议。
3. **建议行缺机会分数/严重度（建议）**：仅 priority，不存不返 opportunity_score/severity 分项，排级依据不可见。
4. **人工编辑保护缺失（建议）**：重跑 `run_suggestions.py` 清空整表，人工编辑成果丢失。
5. **报告默认周期与数据时间错配（必须）**：默认近 7 天产出空报告，需默认覆盖数据日期区间或强制引导选择周期。
6. **narrative 偶发为空（建议）**：LLM 空响应不兜底，需加空串回退。
7. **闭环 demo 建议链接错配（必须）**：效果曲线 2/3 挂在错误建议上，需按标题/主题真实匹配。
8. （次要）`source` toggle bug；`run_suggestions` 全删后写，非按机会增量覆盖。

## 结论

**判断：部分可交付（"AI 起草 + 人工复核后派单"下限已达标，但直接交给工程师仍有缺口）。**

- 建议文本质量：达到可用程度 —— 8 条全部含 问题描述 + 落地措施 + 涉及部门 + 优先级，结构规范、内容具体，人工编辑链路可用。
- 报告/导出/闭环：管线与接口均可运行。
- 尚不能"直接无人工接手交给工程师"的关键阻碍：**证据原声不可回溯（缺口 1）+ 无量化目标（缺口 2）+ 默认报告空数据（缺口 5）+ 闭环效果挂错建议（缺口 7）**。这四项补齐前，建议先人工复核每一份建议（当前仅 1/8 经人工复核）再派给工程师；补齐后可达到直接派单程度。
