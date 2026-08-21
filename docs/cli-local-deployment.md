# CLI 本地部署方案（VectorStore 抽象 + 嵌入式 Qdrant）

> 制定：2026-08-22 ｜ 对应主线：Qdrant 真正技术选型（语义去重 / 代表原声召回）+ UMAP 降维后聚类
> 目标：不依赖 Docker / 不依赖独立服务的「命令行本地跑通 M0→M1→M2→M4 全链路」。

---

## 1. 背景与目标

已交付的 web 部署（`deploy/docker-compose.yml`）用 Qdrant server 容器承载向量检索。对有 **私有/本地分析**诉求的用户，
需要一种不用起容器、不装 Docker 的部署形态：**`python -m cli.local` 一条命令跑完** 原声导入 → 语义去重 → UMAP 聚类
→ 代表原声召回 → 机会评分 → LLM 建议 → 闭环演示数据。

## 2. 关键取舍：向量引擎 = 嵌入式 Qdrant（不引入降级后端）

| 选项 | 结论 |
|---|---|
| 独立 Qdrant server（Docker） | ❌ 本地部署要装 Docker / 起守护进程，违背「零服务」目标 |
| **嵌入式 Qdrant**（`qdrant-client` 自带同款 Rust 引擎，`path=` 注入） | ✅ 进程内起引擎，**零服务、零外部依赖**，语义去重/代表召回照跑；回归已实测 0 numpy 回退 |
| 纯 numpy / 质心余弦「lite 后端」 | ❌ **刻意不做**——这正是主线一直要避免的「降级方案」。若放在正式能力里，等于把 Qdrant 替换成内存组装检索 |

因此 `VectorStore` 抽象下的**唯一实现引擎是 Qdrant**，分两个模式：

- `QDRANT_MODE=embedded`：内嵌引擎，数据写本地目录（默认 `data/qdrant_embedded/`），适合 CLI 本地/单机；
- `QDRANT_MODE=server`：连既定 Qdrant server（本机 `127.0.0.1:6333` 或经 `QDRANT_HOST` 指远程），适合 web/已部署形态。

> 限制要写清楚：**内嵌引擎是单进程存储**，同一 `data/qdrant_embedded/` 不能同时被多进程写；CLI 单进程跑管线无碍，
> 若你将来要在本地开多 worker 的 web 服务，请切回 `server` 模式。

## 3. 架构与新增文件

```
cli/
  local.py                     ← CLI 本地部署入口（argparse 子命令）
app/services/clustering/
  vector_store.py              ← VectorStore ABC + QdrantVectorStore + get_vector_store() 单例
  embedder.py                  ← 批量嵌入 → 经 VectorStore upsert（不再直接依赖 qdrant_client_manager）
  semantic_dedup.py            ← 语义去重 → 经 VectorStore search（store 可注入）
  representative.py            ← 代表原声召回 → 经 VectorStore search（store 可注入）
scripts/run_clustering.py      ← 用 get_vector_store() 建 store，贯穿整个聚类管线
```

### VectorStore 接口契约（`app/services/clustering/vector_store.py`）

```python
class VectorStore(ABC):
    def init(self)                             # 连接（server 连实例 / embedded 起内嵌引擎）
    async def ensure_collection(self, collection)
    async def upsert_points(self, collection, ids, embeddings, payloads, batch_size=20)
    async def search(self, collection, embedding, limit=20, score_threshold=None)
                                               # → [(point_id, score, payload)]
    async def scroll_all(self, collection, limit=1000)
    async def close(self)
```
`get_vector_store()` 返回绑定 `qdrant_client_manager` 的单例；模式由 `app_config.qdrant.mode` 决定。
embedder / semantic_dedup / representative / run_clustering 都只依赖该接口。

## 4. CLI 用法

```bash
# 默认嵌入式 Qdrant（零服务）
.venv/Scripts/python -m cli.local run                       # 全量 M0→M1→M2→M4→闭环
.venv/Scripts/python -m cli.local run --skip-load           # 数据已导入过
.venv/Scripts/python -m cli.local run --skip-llm-retag      # 跳过慢的 LLM 情感二次打标
.venv/Scripts/python -m cli.local cluster                   # 单节点：聚类
.venv/Scripts/python -m cli.local init | load | opportunities | suggestions | demo
.venv/Scripts/python -m cli.local status                    # voices/去重/主题/代表/机会/建议 统计
.venv/Scripts/python -m cli.local topics                    # 主题 Top10
.venv/Scripts/python -m cli.local --backend server run      # 复用已部署 Qdrant server
```

后台模式细节：
- `init`：`scripts.init_db.main()`（幂等建库建表）
- `load`：`scripts.load_voice_data.load()`（需 `design/` 下源 CSV）
- `cluster`：嵌入 → 语义去重(`dedup_threshold=0.85`) → UMAP 降维 → HDBSCAN → 代表原声召回 → LLM 命名 → 写 `topics`/`topic_memberships` + 标 `is_duplicate`
- `opportunities` / `suggestions[--limit]` / `demo`：各自脚本函数
- 向量存储位置：`data/qdrant_embedded/`（embedded）或远程 server（`--backend server`）

## 5. 已实测回归（本机，嵌入式 Qdrant 真实引擎）

| 检查点 | 结果 |
|---|---|
| `VectorStore` 接口冒烟 | init / ensure / upsert / search / scroll_all / close 全绿 |
| `cli.local status` | voices=1101, is_duplicate=79, topics=13, representatives=64, opportunities=47, suggestions=8 |
| `cli.local run --skip-load --skip-llm-retag --limit 5` | 全链路完成；代表原声召回 **0 次 numpy 回退**，全部来自 Qdrant 引擎 |
| 语义去重 | 79 条「表述不同但意思相同」标 `is_duplicate=True` + `dup_of_voice_id`（threshold=0.85） |
| 主题 | 13 个（退货物流/充电故障/玻璃壶易碎/煮饭异常/漏水/进水…） |

## 6. 与 web / 既有部署的关系

- web（FastAPI）与 CLI 共用**同一套** `VectorStore` 下的 Qdrant 能力，只是 CLI 默认 embedded、web 走 server。
- 服务器部署（`deploy/docker-compose.yml`）已含 `qdrant` 服务 + app `QDRANT_ENABLED=true`，不受 CLI 影响。
- ER 向量数据：embedded 模式在本地 `data/qdrant_embedded/`；server 模式连 `/srv/eshop` 或远程 IP 的 Qdrant。

## 7. 后续（如规模化/产品化）

- **增量聚类 / 运行时语义搜索**：规模上到「日数万条」时，`VectorStore.search()` 可接增量归属检索与对外语义搜索 API（A 主线 B16）；embedded 引擎同样支持近邻查询。
- **彻底无向量库的 `--lite`**：如需「连 qdrant-client 都不要」的极端轻量，可在 `VectorStore` 下追加一个显式的 numpy 实现；此为 **opt-in 附加能力，不是默认，也不替代 Qdrant**——保持主线「不用降级方案」的立场。