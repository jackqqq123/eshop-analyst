"""报告快照 ORM"""

from datetime import date, datetime

from sqlalchemy import Date, DateTime, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class ReportSnapshotORM(Base):
    """report_snapshots：周/月报聚合数据 + LLM 叙述快照"""

    __tablename__ = "report_snapshots"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    report_type: Mapped[str | None] = mapped_column(String(16), comment="weekly/monthly/top10/opportunity")
    period_start: Mapped[date | None] = mapped_column(Date)
    period_end: Mapped[date | None] = mapped_column(Date)
    product_id: Mapped[str | None] = mapped_column(String(64), comment="NULL=全品类")
    title: Mapped[str | None] = mapped_column(String(255))
    data: Mapped[dict | None] = mapped_column(JSON, comment="聚合数据完整快照")
    narrative: Mapped[str | None] = mapped_column(Text, comment="LLM 执行摘要")
    status: Mapped[str | None] = mapped_column(String(16), default="generating")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
