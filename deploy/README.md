# eshop-analyst 服务器部署说明

## 架构

```
外网浏览器 → nginx(8.138.242.82:6010) → 静态 SPA /eshop-analyst/app/
                                        └── /api/* → 127.0.0.1:8076 (eshop-app 容器, host 网络)
                                                             ├── SQLite /srv/eshop/data/eshop.db
                                                             └── Qdrant /srv/eshop/qdrant_storage (eshop-qdrant, host 网络, 127.0.0.1:6333)
```

- `eshop-qdrant` 容器（`qdrant/qdrant:v1.19.0`，host 网络，6333），向量存储持久化在 `/srv/eshop/qdrant_storage/`。
- 单一 `eshop-app` 容器（python:3.11-slim，uvicorn 单 worker），sqlite 模式，**Qdrant 默认开启**（`QDRANT_ENABLED=true, QDRANT_HOST=127.0.0.1`）。
- 数据文件持久化在 `/srv/eshop/data/`（挂载卷），重建只需删 `eshop.db` 重灌。
- LLM（DeepSeek）走外网 API，key 在 `/srv/eshop/.env`。

## 目录

| 路径 | 内容 |
|---|---|
| `/srv/eshop/docker-compose.yml` | compose（唯一入口，qdrant + app） |
| `/srv/eshop/app/` | 应用代码 + Dockerfile + .dockerignore |
| `/srv/eshop/data/` | 数据卷：eshop.db / raw CSVs / exports / embeddings |
| `/srv/eshop/qdrant_storage/` | Qdrant 向量存储（挂载卷，容器持久化） |
| `/srv/eshop/.env` | 密钥：LLM_API_KEY（不入 git） |
| `/srv/eshop/backups/` | 部署备份（eshop.db 快照等） |

## 常用操作

```bash
# 启动 / 重启（qdrant + app）
cd /srv/eshop && docker-compose up -d
cd /srv/eshop && docker-compose restart

# 查看日志
docker logs -f eshop-app
docker logs -f eshop-qdrant

# 健康检查（服务器本机；health 含 qdrant 状态）
curl -s http://127.0.0.1:8076/api/health

# 重建数据（清空重灌，幂等）
docker exec eshop-app python -m scripts.init_db           # 建表
docker exec eshop-app python -m scripts.load_voice_data   # 灌原声
docker exec eshop-app python -m scripts.run_opportunities
docker exec eshop-app python -m scripts.run_suggestions --limit 8
docker exec eshop-app python -m scripts.migrate_v2_m1
docker exec eshop-app python -m scripts.import_order_data

# 停止（保留数据卷）
cd /srv/eshop && docker-compose down
```

> 聚类（`run_clustering`，需 torch + umap-learn）在**本地**跑完：本地连远程 Qdrant
> （`QDRANT_HOST=8.138.242.82`）写入向量，再把 `data/eshop.db` 上传，避免服务器 1.7GB RAM 跑 torch。
> 镜像内不装 torch/sentence-transformers/umap，运行服务不加载模型。

## 中文字体（报表导出）

两种字体都装在镜像里，各司其职：
- **fonts-noto-cjk**（CFF 轮廓）→ matplotlib 图表（`charts.py` 的 `_CN_FONT_CANDIDATES`）
- **fonts-wqy-microhei**（TrueType 轮廓）→ reportlab PDF（`pdf_exporter.py`，Noto CJK 是 CFF，
  reportlab 不支持，必须用 wqy）

改字体路径在 `app/services/reporting/charts.py` + `pdf_exporter.py` 的候选列表。

## 隧道反代已移除（2026-08-17）

后端已真实部署到服务器，ZeroTier 隧道反代（`proxy_pass http://22.22.22.170:8076` 指向本机）已从
`/etc/nginx/sites-enabled/` 删除。现在 `share.conf` 是唯一生效配置，`/api/*` 直接代理到本机容器。

nginx 配置备份在 `/root/nginx-backup-20260817/`（含旧 share.conf.bak-v2）。如确需恢复旧隧道配置，
将备份文件复制回 `sites-enabled/` 再 `nginx -t && systemctl reload nginx` 即可。
