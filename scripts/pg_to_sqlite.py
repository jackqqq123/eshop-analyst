"""PG → SQLite 数据迁移：把 PostgreSQL eshop 库全部数据复制到 data/eshop.db

用法（本地，PG 需 DB_TYPE=postgres）：
    .venv/Scripts/python -m scripts.pg_to_sqlite

步骤：
1. 连 PostgreSQL（读 conf/app_config.yaml 的 db_eshop，需 PG_PASSWORD 环境变量）
2. 建 SQLite 库 data/eshop.db（models create_all）
3. 按 FK 依赖顺序把 17 张表逐张复制（按主键升序，保持 id 稳定）
4. 输出各表行数对比

说明：
- 用 SQLAlchemy 双 engine，避免跨库 JSON/datetime 序列化差异。
- 依赖顺序由 app/models/*.py 的 ForeignKey 推断（sources/voices → stores → topics
  → opportunities → suggestions → products → orders → closed_loop → 其余）。
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, inspect, select, text
from sqlalchemy.ext.asyncio import create_async_engine

from app.conf.app_config import app_config
from app.models import Base
from app.models.closed_loop import ClosedLoopTaskORM, MetricSnapshotORM, TaskMetricORM
from app.models.import_template import ImportTemplateORM
from app.models.integration import IntegrationLogORM
from app.models.opportunity import OpportunityORM
from app.models.order import OrderORM
from app.models.product import ProductORM
from app.models.product_setting import ProductSettingORM
from app.models.report import ReportSnapshotORM
from app.models.source import SourceORM
from app.models.store import StoreMemberORM, StoreORM
from app.models.suggestion import SuggestionORM
from app.models.topic import TopicMembershipORM, TopicORM
from app.models.voice import VoiceORM

# 迁移顺序：先父表后子表（FK 依赖）
TABLE_ORDER = [
    SourceORM,          # 无 FK
    VoiceORM,           # 依赖 sources 理论上有但实际按 id 独立
    StoreORM,           # 无 FK
    StoreMemberORM,     # FK stores
    ProductORM,         # 无 FK
    ProductSettingORM,  # FK products
    TopicORM,           # 无 FK（topic 内容本身独立）
    TopicMembershipORM,  # FK topics + voices
    OpportunityORM,     # FK topics
    SuggestionORM,      # FK opportunities + topics
    ClosedLoopTaskORM,  # FK suggestions
    TaskMetricORM,      # FK closed_loop_tasks + topics
    MetricSnapshotORM,  # FK closed_loop_tasks + topics
    OrderORM,           # FK products（store_id 在 PG 表里是字符串，直接复制）
    ReportSnapshotORM,  # 无 FK
    IntegrationLogORM,  # 无 FK
    ImportTemplateORM,  # 无 FK
]

# 不迁移的表（PG 遗留无模型）：store_aliases 已确认无模型无引用，跳过。


async def main():
    # --- PG engine（只读源）---
    pg_cfg = app_config.db_eshop
    pg_url = (
        f"postgresql+asyncpg://{pg_cfg.user}:{pg_cfg.password}"
        f"@{pg_cfg.host}:{pg_cfg.port}/{pg_cfg.database}"
    )
    pg_engine = create_async_engine(pg_url, pool_size=3)

    # --- SQLite engine（目标）---
    sqlite_path = Path(app_config.db_eshop.path)
    sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    sqlite_url = f"sqlite+aiosqlite:///{sqlite_path.as_posix()}"
    sq_engine = create_async_engine(sqlite_url, connect_args={"check_same_thread": False})

    # 建表
    async with sq_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print(f"[pg_to_sqlite] SQLite 建表完成: {sqlite_path}")

    async with pg_engine.connect() as pg_conn, sq_engine.begin() as sq_conn:
        for model in TABLE_ORDER:
            tbl = model.__table__
            table = model.__tablename__
            # 读源行（按主键升序），用 Table 对象避免 ORM 解析歧义
            pk = inspect(model).primary_key[0].name
            result = await pg_conn.execute(
                select(tbl).order_by(text(f'"{pk}" ASC'))
            )
            rows = result.mappings().all()
            if not rows:
                print(f"[pg_to_sqlite] {table}: 0 行（跳过）")
                continue
            # 逐行插入目标（保持 id 稳定）
            for row in rows:
                await sq_conn.execute(tbl.insert().values(**dict(row)))
            print(f"[pg_to_sqlite] {table}: {len(rows)} 行")

    # --- 行数对比 ---
    print("\n===== 行数对比 =====")
    async with pg_engine.connect() as pg_conn, sq_engine.connect() as sq_conn:
        for model in TABLE_ORDER:
            tbl = model.__table__
            table = model.__tablename__
            p = (await pg_conn.execute(select(func.count()).select_from(tbl))).scalar_one()
            s = (await sq_conn.execute(select(func.count()).select_from(tbl))).scalar_one()
            mark = "OK" if p == s else "!! 不一致"
            print(f"{table}: PG={p} SQLite={s} {mark}")

    await pg_engine.dispose()
    await sq_engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
