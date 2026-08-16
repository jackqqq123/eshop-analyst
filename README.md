# eshop-analyst — 小熊电器客户原声分析与产品改进挖掘

用 AI 聚类分析客户咨询/评价原声，自动挖掘产品改进机会并输出改进建议报告。

## 技术栈

```
SQLite(默认, data/eshop.db) 或 PostgreSQL 18(eshop 数仓) + Qdrant(原声向量)
+ bge-small-zh-v1.5(本地 Embedding) + sklearn HDBSCAN(自研简化 BERTopic)
+ DeepSeek(主题命名/情感打标/建议生成/报告摘要)
+ FastAPI(8076) + React19+Vite+Tailwind+ECharts(5174)
```

## 数据库（SQLite / PostgreSQL 二选一）

- **默认 SQLite**：零配置开箱，数据文件 `data/eshop.db`（gitignored）。适合演示/无 PG 环境。
- **PostgreSQL**：`.env` 设 `DB_TYPE=postgres` 并配置 `PG_PASSWORD`，其余连接参数在
  `conf/app_config.yaml` 的 `db_eshop` 段（host/port/user/database）。
- 数据文件路径可用 `SQLITE_PATH` 覆盖（相对项目根）。

## 启动

前置服务：Qdrant(6333) / ES(9200,可选)；SQLite 模式无需 PostgreSQL。

```bash
# 1. 建库建表（幂等；SQLite 建 data/eshop.db，PG 建 eshop 库）
.venv/Scripts/python -m scripts.init_db
# 2. 导入 CSV（去重/切句/情感规则）→ voices
.venv/Scripts/python -m scripts.load_voice_data
# 3. M1 聚类：情感二次打标 + bge 向量 + HDBSCAN + c-TF-IDF + LLM 命名
.venv/Scripts/python -m scripts.run_clustering
# 4. M2 机会评分 + LLM 建议生成
.venv/Scripts/python -m scripts.run_opportunities
.venv/Scripts/python -m scripts.run_suggestions --limit 8
# 5. M4 演示闭环数据（改进后效果曲线）
.venv/Scripts/python -m scripts.demo_seed
# 6. 启动后端
.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8076
# 7. 启动前端
cd frontend && pnpm dev   # http://127.0.0.1:5174（/api 代理到 8076）
```

## V2 增量迁移与数据脚本（v2.0 起，按顺序幂等执行）

V2 模块在 v1 数据链路上增量建表/加列，迁移均为幂等（可重复跑）。
SQLite 与 PostgreSQL 共用同一套脚本：SQLite 建表/加列一致生效，
仅 PostgreSQL 专用回填（如 opportunities.return_rate_score 的 UPDATE...FROM）在 SQLite 下跳过并提示。

```bash
# V2-M0 地基（v1.0 M1 B1-B5 修复：证据原声/量化目标等列）
.venv/Scripts/python -m scripts.migrate_v2_m0
# V2-M1 多店铺 + 订单/评价导入（stores/orders/import_templates + voices 店铺/评分列）
.venv/Scripts/python -m scripts.migrate_v2_m1
# V2-M2 商品页 + 度量（products 表 + voices.star_rating + opportunities 退货率/曝光/类型列并回填）
.venv/Scripts/python -m scripts.migrate_v2_m2
# V2-M3 改进跟踪 + 效果曲线（closed_loop_tasks 时效列 + metric_snapshots 快照表）
.venv/Scripts/python -m scripts.migrate_v2_m3
# V2-M4 决策闭环（suggestions priority_score/priority_basis/oa_ticket_no/pushed_at 列 + integrations_logs/product_settings 新表）
.venv/Scripts/python -m scripts.migrate_v2_m4
```

数据脚本（幂等，可重复跑）：
```bash
# V2-M1 订单数据导入（淘宝订单 CSV → orders，退货率口径）
.venv/Scripts/python -m scripts.import_order_data
# V2-M2 商品自动生成（ensure_products 在 GET /api/products 时自动触发，也可手动跑）
# V2-M4 建议优先级回填（对现有建议计算 priority_score/basis）
.venv/Scripts/python -m scripts.run_priorities
# 商品主图补全（CSV 主图链接失效时，经虎窝淘镜像站按标题抓取真实主图 URL 回填）
.venv/Scripts/python -m scripts.fetch_product_images
```

V2 新增前端页面：数据录入 `/data-entry`、店铺管理 `/store-admin`、店铺页 `/stores/:id`、商品页 `/products/:id`、产品统计配置 `/product-settings`、优先级决策 `/decisions`、反馈对接 `/integrations`、技术文档 `/tech-docs`、数据处理流程 `/dataflow`、效果曲线 `/effects`（改进跟踪 `/improvement-tracking` 为列表+流程双视图）。

## 六大模块对应

| 模块 | 实现 |
|---|---|
| 1. 多源接入清洗 | `app/services/ingestion/`（SourceReader 抽象 + CSV + 去重/切句/情感规则） |
| 2. AI 聚类主题挖掘 | `app/services/clustering/`（embedder/clusterer HDBSCAN/keywords c-TF-IDF/topic_namer）+ 情感二次打标 `app/services/emotion.py` |
| 3. 问题量化机会识别 | `app/services/scoring.py`（5 因子机会分数）+ `run_opportunities.py` |
| 4. 改进建议报告 | `app/services/suggestion_gen.py` + `run_suggestions.py`（人工编辑覆盖优先） |
| 5. 决策看板与报告 | 前端 Overview/Opportunities/Reports + `app/services/reporting/`（PPT/PDF 导出） |
| 6. 闭环跟踪验证 | `app/api/routers/closed_loop.py` + `scripts/demo_seed.py`（PDCA） |

## 数据（design/ 两个 CSV）

1524 原始 → 1101 去重原声；情感二次打标后投诉 451；聚类 6 主题：
充不进电 13.5% / 壶盖解体玻璃炸裂 13.3%(严重度5) / 退货退款 11.8% / 发货物流 10.6% / 内胆配件 6.9% / 噪音 3.6%。

## 关键 API

- `GET /api/dashboard/overview` `GET /api/dashboard/top10`（最低成果 A）
- `GET /api/topics` `GET /api/opportunities` `GET /api/suggestions`
- `GET /api/closed-loop/effects` `POST /api/reports/generate` `GET /api/reports/{id}/export?format=pptx|pdf`

## 注意

- LLM Key 在 `conf/llm_settings.json`（gitignored），DeepSeek deepseek-v4-flash（reasoning 模型，chat_json 自动加大 max_tokens 重试）。
- 端口 8076（后端）/ 5174（前端），避开 Windows 保留段与 ai-order-analyst 的 8075。
- 聚类只针对投诉原声（is_complaint），中性咨询不参与主题聚类（聚焦产品改进）。
