"""改进机会 ORM（主题 × 产品，5 因子评分）"""

from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class OpportunityORM(Base):
    """opportunities：产品改进机会（按主题×品类聚合，机会分数排序）"""

    __tablename__ = "opportunities"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"))
    product_id: Mapped[str | None] = mapped_column(String(64))
    product_name: Mapped[str | None] = mapped_column(String(255))
    batch_id: Mapped[str | None] = mapped_column(String(64))
    voice_count: Mapped[int | None] = mapped_column(Integer)
    share_pct: Mapped[float | None] = mapped_column(Numeric(5, 2), comment="该主题×产品占投诉声量%")
    # 5 因子（均 0-1）
    frequency_score: Mapped[float | None] = mapped_column(Numeric(4, 3))
    impact_score: Mapped[float | None] = mapped_column(Numeric(4, 3))
    severity_score: Mapped[float | None] = mapped_column(Numeric(4, 3))
    trend_score: Mapped[float | None] = mapped_column(Numeric(4, 3))
    solvability_score: Mapped[float | None] = mapped_column(Numeric(4, 3))
    exposure_score: Mapped[float | None] = mapped_column(Numeric(4, 3), default=0, comment="曝光度因子（M2 设计，无互动数据可置 0）")
    return_rate_score: Mapped[float | None] = mapped_column(Numeric(4, 3), comment="关联商品退货率因子（V2-M2 F7，0-1）")
    opportunity_type: Mapped[str | None] = mapped_column(String(32), comment="机会类型（如 品质/售后/物流/体验/功能，M2 设计）")
    opportunity_score: Mapped[float | None] = mapped_column(Numeric(6, 2), comment="综合 0-100")
    rank: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str | None] = mapped_column(String(16), default="pending")
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("topic_id", "product_id", "batch_id", name="uq_opp_topic_product_batch"),
        Index("ix_opp_score", "opportunity_score"),
    )
