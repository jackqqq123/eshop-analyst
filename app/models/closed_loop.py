"""闭环跟踪任务 + 效果时序 ORM"""

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ClosedLoopTaskORM(Base):
    """closed_loop_tasks：建议 → 迭代任务 → PDCA 状态流转"""

    __tablename__ = "closed_loop_tasks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    suggestion_id: Mapped[int | None] = mapped_column(ForeignKey("suggestions.id", ondelete="SET NULL"))
    task_title: Mapped[str | None] = mapped_column(String(255))
    task_desc: Mapped[str | None] = mapped_column(Text)
    owner: Mapped[str | None] = mapped_column(String(64))
    department: Mapped[str | None] = mapped_column(String(64))
    due_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str | None] = mapped_column(String(16), default="open",
        comment="open/in_progress/done/verified/cancelled")
    baseline_metric: Mapped[dict | None] = mapped_column(JSON, comment="{'metric','baseline','target'}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class TaskMetricORM(Base):
    """task_metrics：任务对应主题声量时序（验证闭环效果）"""

    __tablename__ = "task_metrics"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("closed_loop_tasks.id", ondelete="CASCADE"))
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"))
    product_id: Mapped[str | None] = mapped_column(String(64))
    metric_date: Mapped[date | None] = mapped_column(Date)
    voice_count: Mapped[int | None] = mapped_column(BigInteger)
    share_pct: Mapped[float | None] = mapped_column(Numeric(5, 2), comment="该主题声量占比%")
    delta: Mapped[float | None] = mapped_column(Numeric(6, 2), comment="相对 baseline 变化（%点）")
    source: Mapped[str | None] = mapped_column(String(16), default="auto_recompute", comment="auto/manual")

    __table_args__ = (UniqueConstraint("task_id", "metric_date", name="uq_task_metric_date"),)
