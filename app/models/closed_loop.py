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
from app.models.types import BigIntPK


class ClosedLoopTaskORM(Base):
    """closed_loop_tasks：建议 → 迭代任务 → PDCA 状态流转"""

    __tablename__ = "closed_loop_tasks"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    suggestion_id: Mapped[int | None] = mapped_column(ForeignKey("suggestions.id", ondelete="SET NULL"))
    task_title: Mapped[str | None] = mapped_column(String(255))
    task_desc: Mapped[str | None] = mapped_column(Text)
    owner: Mapped[str | None] = mapped_column(String(64))
    department: Mapped[str | None] = mapped_column(String(64))
    due_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str | None] = mapped_column(String(16), default="open",
        comment="open/in_progress/done/verified/cancelled")
    baseline_metric: Mapped[dict | None] = mapped_column(JSON, comment="{'metric','baseline','target'}")
    # V2-M3 F9 时效验证
    measure_landed_date: Mapped[date | None] = mapped_column(Date, comment="措施落地日（F9 观察窗起点）")
    effect_window_days: Mapped[int | None] = mapped_column(default=14, comment="观察窗天数 7/14/30")
    effect_metric: Mapped[str | None] = mapped_column(String(32),
        comment="good_review_rate|return_rate|complaint_rate|topic_share")
    effect_verdict: Mapped[str | None] = mapped_column(String(16), default="pending",
        comment="pending/observing/effective/ineffective")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class TaskMetricORM(Base):
    """task_metrics：任务对应主题声量时序（验证闭环效果）"""

    __tablename__ = "task_metrics"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("closed_loop_tasks.id", ondelete="CASCADE"))
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"))
    product_id: Mapped[str | None] = mapped_column(String(64))
    metric_date: Mapped[date | None] = mapped_column(Date)
    voice_count: Mapped[int | None] = mapped_column(BigInteger)
    share_pct: Mapped[float | None] = mapped_column(Numeric(5, 2), comment="该主题声量占比%")
    delta: Mapped[float | None] = mapped_column(Numeric(6, 2), comment="相对 baseline 变化（%点）")
    source: Mapped[str | None] = mapped_column(String(16), default="auto_recompute", comment="auto/manual")

    __table_args__ = (UniqueConstraint("task_id", "metric_date", name="uq_task_metric_date"),)


class MetricSnapshotORM(Base):
    """metric_snapshots：指标时序快照（F9 时效验证）

    记录产品/主题在某个日期的指标值（好评率/退货率/投诉占比/主题声量占比），
    供效果曲线与观察窗判定使用。source：baseline（落地日基线）/observation（观察期）/manual。
    """

    __tablename__ = "metric_snapshots"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    task_id: Mapped[int | None] = mapped_column(ForeignKey("closed_loop_tasks.id", ondelete="CASCADE"))
    store_id: Mapped[str | None] = mapped_column(String(64), comment="店铺归属")
    product_id: Mapped[str | None] = mapped_column(String(64), comment="商品 id")
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"))
    metric_type: Mapped[str | None] = mapped_column(String(32),
        comment="good_review_rate|mid_review_rate|bad_review_rate|return_rate|complaint_rate|topic_share")
    metric_date: Mapped[date | None] = mapped_column(Date)
    value: Mapped[float | None] = mapped_column(Numeric(8, 2), comment="指标值（%）")
    base_count: Mapped[int | None] = mapped_column(BigInteger, comment="分母基数（评价数/订单数/原声数）")
    source: Mapped[str | None] = mapped_column(String(16), default="observation", comment="baseline/observation/manual")

    __table_args__ = (UniqueConstraint("task_id", "metric_type", "metric_date", name="uq_metric_snapshot_task_date"),)
