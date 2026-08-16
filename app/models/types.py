"""模型共用 SQLAlchemy 类型定义

BigIntPK：主键自增列。
- PostgreSQL：BIGINT（现有 schema 保持兼容）
- SQLite：编译为 INTEGER PRIMARY KEY（rowid 别名），否则 BIGINT 主键不自增，
  插入会报 NOT NULL constraint failed。

用法：`from app.models.types import BigIntPK`，id 列用 `mapped_column(BigIntPK, primary_key=True, autoincrement=True)`。
"""

from sqlalchemy import BigInteger, Integer

# 主键自增类型：PG 用 BIGINT，SQLite 降级 INTEGER（rowid 别名，自动自增）
BigIntPK = BigInteger().with_variant(Integer, "sqlite")
