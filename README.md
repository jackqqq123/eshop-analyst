# eshop-analyst — 小熊电器客户原声分析与产品改进挖掘

用 AI 聚类分析客户咨询/评价原声，自动挖掘产品改进机会并输出改进建议报告。

## 技术栈

```
PostgreSQL 18(eshop 数仓) + Qdrant(原声向量) + bge-small-zh-v1.5(本地 Embedding)
+ sklearn HDBSCAN(自研简化 BERTopic) + DeepSeek(主题命名/情感打标/建议生成/报告摘要)
+ FastAPI(8076) + React19+Vite+Tailwind+ECharts(5174)
```

## 启动

前置服务：PostgreSQL(5432) / Qdrant(6333) / ES(9200,可选)。

```bash
# 1. 建库建表（幂等）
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
