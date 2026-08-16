"""数据源注册/导入批次表 ORM"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class SourceORM(Base):
    """sources：多源接入的数据源注册与导入批次审计"""

    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    source_key: Mapped[str] = mapped_column(String(64), unique=True, comment="源标识，如 tmall_cs_zixun / jd_chat")
    source_type: Mapped[str | None] = mapped_column(String(32), comment="源类型 cs_chat/qa/review")
    display_name: Mapped[str | None] = mapped_column(String(128), comment="展示名")
    batch_id: Mapped[str | None] = mapped_column(String(64), comment="本次导入批次号")
    file_name: Mapped[str | None] = mapped_column(String(255), comment="源文件名")
    row_count: Mapped[int | None] = mapped_column(BigInteger, comment="原始行数")
    status: Mapped[str | None] = mapped_column(String(32), comment="imported/loading/failed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
