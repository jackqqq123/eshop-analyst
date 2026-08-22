# eshop-analyst — 客户原声分析与产品改进挖掘

用 AI 聚类分析客户咨询 / 评价原声，自动挖掘产品改进机会、量化优先级并输出改进建议报告，
通过改进跟踪与效果曲线验证措施是否生效，形成「客户原声 → 产品改进决策 → 效果验证」的闭环。

```
客户原声 CSV → 清洗去重 → 情感二次打标 → UMAP 降维 + HDBSCAN 聚类(c-TF-IDF + LLM 命名)
  → 机会评分(5 因子) → LLM 改进建议 → 优先级决策 → 闭环效果曲线(PDCA)
```
> 聚类阶段用 Qdrant 做**语义去重**（表述不同但意思相同 → `is_duplicate`）与**代表原声召回**（簇质心近邻检索），
> 高维向量经 **UMAP 降维**后再 HDBSCAN；MD5 仅作 DB 唯一完整性键。

## 系统架构

```
┌──────────────┐   /api/* (HTTP)     ┌──────────────────────────────────┐
│  React 前端   │ ──────────────────► │  FastAPI (main.py + lifespan)     │
│  (Vite)      │ ◄────────────────── │  dashboard/topics/opportunities/… │
└──────────────┘        JSON         └──────────────┬───────────────────┘
                                                    │ 服务层
                ┌───────────────┬───────────────────┼───────────────┬──────────────┐
                ▼               ▼                   ▼               ▼              ▼
        ┌─────────────┐ ┌─────────────┐     ┌─────────────┐ ┌─────────────┐ ┌───────────┐
        │ 数仓(SQLite │ │ Qdrant      │     │ 本地 Embedding│ │ 聚类引擎     │ │ LLM       │
        │ /PostgreSQL)│ │ 原声向量     │     │ bge-small-zh │ │ HDBSCAN      │ │ DeepSeek  │
        └─────────────┘ └─────────────┘     └─────────────┘ └─────────────┘ └───────────┘
```

## 技术栈

| 模块 | 技术 | 作用 |
|---|---|---|
| 数仓 | SQLite（默认）或 PostgreSQL 18 | 原声 / 主题 / 机会 / 建议 / 订单 / 闭环等表 |
| 向量检索 | Qdrant | 原声向量缓存 + **语义去重** + **代表原声召回**（`search()` 接入主链路；`mode=server|embedded`） |
| 全文检索 | Elasticsearch（可选） | 原声内容 IK 分词检索 |
| Embedding | 本地模型 `BAAI/bge-small-zh-v1.5`（512 维，无需 API Key） | 文本 → 向量 |
| 聚类 | UMAP 降维 + sklearn HDBSCAN + c-TF-IDF（自研简化 BERTopic） | 投诉原声密度聚类与关键词提取 |
| LLM | DeepSeek（OpenAI 兼容，运行期可换 provider/model） | 主题命名 / 情感补判 / 建议生成 / 报告摘要 |
| 后端 | FastAPI + SQLAlchemy(async) | REST API 与报表导出 |
| 前端 | React 19 + Vite + Tailwind + ECharts | 决策看板与各业务页 |
| 报表 | python-pptx + reportlab + matplotlib | PPT / PDF 导出（含中文图表） |

## 目录结构

```
eshop-analyst/
├── app/
│   ├── api/            # FastAPI 入口、lifespan、routers（20+ 业务路由）
│   ├── clients/        # db / pg / qdrant / es / embedding / llm 客户端
│   ├── conf/           # 配置加载（OmegaConf + .env 注入）
│   ├── core/           # 日志 / request_id
│   ├── db/             # SQLite/PG 方言抽象（dialect.py）
│   ├── models/         # SQLAlchemy ORM（voice/topic/opportunity/suggestion/…）
│   ├── schemas/        # Pydantic 请求/响应模型
│   └── services/       # ingestion / clustering / scoring / suggestion_gen / reporting …
├── conf/               # app_config.yaml、llm_settings.json、prompts/
├── data/               # SQLite 数据文件、CSV、导出（gitignored）
├── frontend/           # React 前端
├── scripts/            # 建库 / 导入 / 聚类 / 评分 / 迁移等数据脚本
├── deploy/             # Dockerfile + docker-compose（服务器部署）
├── design/             # 赛题资料 / 原型 / 演示材料
├── docs/               # PRD / 规格 / 实现状态等文档
├── app/main.py         # FastAPI 应用入口
└── requirements.txt    # 依赖
```

## 快速开始

### 1. 安装依赖

```bash
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt   # Windows；其他平台 .venv/bin/pip
```

### 2. 准备配置

```bash
cp .env.template .env
# 默认 DB_TYPE=sqlite 零配置开箱；如用 PostgreSQL 则设 DB_TYPE=postgres 并填 PG_PASSWORD
```

可选基础服务：Qdrant（原声向量）、Elasticsearch（全文检索）；SQLite 模式无需 PostgreSQL。

### 3. 建库建表并灌数据

```bash
.venv/Scripts/python -m scripts.init_db          # 建库建表（幂等）
.venv/Scripts/python -m scripts.load_voice_data  # 导入 CSV → 去重/切句/情感规则 → voices
```

### 4. 跑通分析管线

```bash
.venv/Scripts/python -m scripts.run_clustering    # M1 聚类：情感二次打标 + 向量 + HDBSCAN + LLM 命名
.venv/Scripts/python -m scripts.run_opportunities # M2 机会评分
.venv/Scripts/python -m scripts.run_suggestions --limit 8  # M4 改进建议（LLM）
.venv/Scripts/python -m scripts.demo_seed         # 演示闭环数据（改进后效果曲线）
```

> 也可用一条命令跑通以上全流程（无需 Docker / 独立服务，默认嵌入式 Qdrant）：`python -m cli.local run`（详见下文「CLI 本地部署」）。

### 5. 启动服务

```bash
.venv/Scripts/python -m uvicorn app.main:app --host 127.0.0.1 --port 8076  # 后端
cd frontend && pnpm install && pnpm dev                                        # 前端（/api 代理到后端）
```

前端默认可在「模型设置」配置 LLM provider / model / API Key（保存后即时生效，Key 不入 git）。

## 数据脚本（幂等，可重复执行）

V2 增量迁移（SQLite 与 PostgreSQL 共用同一套脚本）：

```bash
.venv/Scripts/python -m scripts.migrate_v2_m0   # 地基：证据原声/量化目标等列
.venv/Scripts/python -m scripts.migrate_v2_m1   # 多店铺 + 订单/评价导入
.venv/Scripts/python -m scripts.migrate_v2_m1a
.venv/Scripts/python -m scripts.migrate_v2_m2   # 商品页 + 度量（products + 退货率/曝光列）
.venv/Scripts/python -m scripts.migrate_v2_m3   # 改进跟踪 + 效果曲线快照
.venv/Scripts/python -m scripts.migrate_v2_m4   # 决策闭环（优先级 + OA 对接）
```

数据导入与回填：

```bash
.venv/Scripts/python -m scripts.import_order_data    # 订单 CSV → orders（退货率口径）
.venv/Scripts/python -m scripts.run_priorities       # 对现有建议回填优先级分
.venv/Scripts/python -m scripts.fetch_product_images # 商品主图抓取回填
.venv/Scripts/python -m scripts.merge_stores         # 店铺合并
.venv/Scripts/python -m scripts.pg_to_sqlite         # PG → SQLite 数据迁移
```

## CLI 本地部署（cli.local）

不依赖 Docker / 独立服务，默认用**嵌入式 Qdrant**（进程内同款 Rust 引擎，零服务）一条命令跑通 M0→M1→M2→M4→闭环：

```bash
.venv/Scripts/python -m cli.local run                       # 全量：init→load→cluster→opp→sugg→demo
.venv/Scripts/python -m cli.local run --skip-load           # 数据已导入过，跳过接入
.venv/Scripts/python -m cli.local run --skip-llm-retag      # 跳过慢的 LLM 情感二次打标
.venv/Scripts/python -m cli.local --backend server run      # 复用已部署 Qdrant server
# 单节点
.venv/Scripts/python -m cli.local init | load | cluster | opportunities | suggestions | demo
.venv/Scripts/python -m cli.local status                    # voices/去重/主题/代表/机会/建议 统计
.venv/Scripts/python -m cli.local topics                    # 主题 Top10
```

- **向量引擎**：默认 `QDRANT_MODE=embedded`（数据落 `data/qdrant_embedded/`）；`--backend server` 切到既定 Qdrant server（`QDRANT_HOST` 可指远程）。
- 语义去重（`dedup_threshold=0.85`）、代表原声召回、UMAP 聚类全部走真实 Qdrant，不引入 numpy 降级后端。
- 架构与选型见 `docs/cli-local-deployment.md`。

## 主要接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查（db / qdrant 状态） |
| GET | `/api/dashboard/overview` | 概览 KPI / 情感分布 / 品类声量 |
| GET | `/api/dashboard/top10` | Top10 反馈类型及占比 |
| GET | `/api/topics` | 聚类主题列表 |
| GET | `/api/opportunities` | 改进机会（机会分） |
| GET | `/api/suggestions` | 改进建议（含优先级） |
| GET | `/api/closed-loop/effects` | 闭环效果曲线 |
| POST | `/api/reports/generate` | 生成报告 |
| GET | `/api/reports/{id}/export?format=pptx|pdf` | 导出报告 |
| GET | `/api/settings/llm` / `PUT` | 读取 / 保存 LLM 配置 |

## 模块划分

| 模块 | 实现 |
|---|---|
| 1. 多源接入清洗 | `app/services/ingestion/`（SourceReader 抽象 + CSV + 去重/切句/情感规则） |
| 2. AI 聚类主题挖掘 | `app/services/clustering/`（embedder / clusterer / keywords / topic_namer）+ `app/services/emotion.py` |
| 3. 问题量化机会识别 | `app/services/scoring.py`（5 因子机会分） |
| 4. 改进建议报告 | `app/services/suggestion_gen.py`（人工编辑覆盖优先） |
| 5. 决策看板与报告 | 前端 Overview/Opportunities/Reports + `app/services/reporting/`（PPT/PDF） |
| 6. 闭环跟踪验证 | `app/api/routers/closed_loop.py`（PDCA 效果曲线） |

## 能力边界

本项目聚焦「客户原声 → 产品改进决策」的分析链路，不覆盖生产级治理能力：
- 店铺权限为前端模拟，无真实登录与 store scope 强校验（CORS 开放）。
- 聚类仅针对投诉原声（`is_complaint`），中性咨询不参与主题聚类（聚焦产品改进）。
- 闭环效果曲线由 `scripts/demo_seed.py` 构造的演示数据，非真实回测，需标注来源。
- 真实 OA 对接为自研 webhook + mock 回执，平台自动获取 API 仅连接器配置、不真实调用。
