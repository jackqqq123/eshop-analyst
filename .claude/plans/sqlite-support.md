# SQLite 支持方案

背景：为演示/无 PG 环境提供开箱即用。`DB_TYPE` 默认 `sqlite`，PostgreSQL 需显式开启（`DB_TYPE=postgres`）。双库共存，PG 路径行为不变。

## 关键结论（已验证）

- 所有 20 个路由 + 服务 + run-脚本都只经 `app/clients/pg_client.py` 的 `session_factory` 访问 DB，且用 SQLAlchemy 通用 ORM 写法，**无需改动**。
- 模型层全部通用类型，唯一例外：`BigInteger` 主键在 SQLite 下不自增 → 用 `BigInteger().with_variant(Integer, "sqlite")` 编译成 `INTEGER PRIMARY KEY`（rowid 别名，自动自增）。
- SQLite 方言 `on_conflict_do_nothing(index_elements=[...])` 去重可用（等价 `INSERT OR IGNORE`）。
- SQLite `select 1`（无 FROM）、`DateTime(timezone=True)`+`func.now()` 均正常。

## 1. 配置层（app/conf/app_config.py + conf/app_config.yaml + .env.template）

- `DBConfig` 增加 `type: str = "sqlite"` 与 `path: str = "data/eshop.db"`；`password` 改为 `str | None`（SQLite 无凭据）。
- `yaml`：`db_eshop.type: ${oc.env:DB_TYPE, 'sqlite'}`；`password: ${oc.env:PG_PASSWORD, ''}`；新增 `path: ${oc.env:SQLITE_PATH, 'data/eshop.db'}`。保留 PG host/port/user/database 字段（SQLite 忽略）。
- `.env.template` 新增注释说明（PG 可留空字段）。

## 2. 连接层（app/clients/pg_client.py → db_client.py）

- `_get_url()` 按 type 分支：sqlite → `sqlite+aiosqlite:///<abs path>`（父目录 `mkdir`）；postgres → 原 URL。连接参数：SQLite `connect_args={"check_same_thread": False}`；PG `pool_size=10, pool_pre_ping=True`。
- 保留文件 `app/clients/pg_client.py` 作为别名模块（`from app.clients.db_client import ...`），**35 处 import 零改动**。
- 模块级单例：`db_manager = DBSessionManager(app_config.db_eshop)`，保留别名 `eshop_pg_client_manager`。

## 3. 模型层（15 个 ORM）

- 新建 `app/models/types.py`：`BigIntPK = BigInteger().with_variant(Integer, "sqlite")`，并补注释。
- 替换各模型 `id` 列的 `BigInteger` → `BigIntPK`（15 个表）。`orders.quantity` 等非主键 `BigInteger` 保持原样（SQLite 用 BIGINT 存储，无碍）。

## 4. 导入服务（app/services/import_service.py）

- 引入 `from sqlalchemy.dialects.sqlite import insert as sqlite_insert`，按 `app_config.db_eshop.type` 选 `pg_insert` / `sqlite_insert`（都是 `.on_conflict_do_nothing/do_update`，接口一致）。

## 5. 健康检查（app/api/routers/meta.py）

- 探测语句按 dialect 分支：sqlite → `select 1`（无 FROM），postgres → `select 1`。删除可疑的带分号写法（当前是 `text("select 1")`，无分号，保持即可，仅确认 PG 分支无分号）。

## 6. 脚本层（scripts/ 下 8 个 asyncpg 脚本）

- 新建 `app/db/dialect.py`（工具函数）：`dialect()`（当前驱动）、`list_tables()`、`table_columns()`、`add_column_if_not_exists()`、`current_database()`。
- `init_db.py`：SQLite → `mkdir data/` + `create_all` + `PRAGMA foreign_keys=ON`；PG → 原逻辑。
- `migrate_v2_m0/m1/m1a/m2/m3/m4`：统一改为基于 `db_client` 的 `dialect()` 分支。
  - 建表部分两库一致（`create_all`）。
  - SQLite：`add_column_if_not_exists`（`ALTER TABLE ADD COLUMN`）+ 列表核对；跳过 PG 专用回填，打印提示。
  - PG：原 `asyncpg` 逻辑保留，仅把 `information_schema`/`pg_tables` 查询改为走 `dialect.py` 工具（减少重复）。
  - m2 的 `UPDATE...FROM`/`FILTER` 回填：仅 PG 执行，SQLite 打印「回填仅在 PG，跳过」。
- 运行数据脚本（`load_voice_data/import_order_data/demo_seed/run_*`）：只经 `session_factory`，无需改动，SQLite 下自动生效。

## 7. 依赖与文档

- `requirements.txt` 追加 `aiosqlite`。
- `README.md`：技术栈、启动步骤、`DB_TYPE`/`SQLITE_PATH` 说明、迁移脚本「SQLite 跳过 PG 回填」说明。
- `.gitignore` 追加 `data/eshop.db`、`data/eshop.db-journal`、`data/*.db`。

## 验证

1. `python -m scripts.init_db`（默认 sqlite）→ 建 `data/eshop.db`、全部表。
2. `python -m scripts.load_voice_data` / `import_order_data` → 原声/订单入库。
3. `python -m scripts.migrate_v2_m0..m4` → SQLite 加列/建表幂等跑通，PG 回填提示跳过。
4. `python -m scripts.run_clustering` / `run_opportunities` / `run_suggestions` → 全链路跑通（LLM 依赖时跳过）。
5. 启动后端 `uvicorn` → `/api/health` 显示 `db: ok`。
6. PG 回归：`DB_TYPE=postgres` 下 `init_db` + 一个迁移，确认行为不变。
