"""聚类主题 + 主题归属 ORM"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class TopicORM(Base):
    """topics：聚类主题（LLM 命名，人工可改）"""

    __tablename__ = "topics"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    batch_id: Mapped[str | None] = mapped_column(String(64), comment="批次")
    topic_no: Mapped[int | None] = mapped_column(Integer, comment="HDBSCAN 标签（-1=未归类）")
    name: Mapped[str | None] = mapped_column(String(128), comment="LLM 主题名（人工可改）")
    description: Mapped[str | None] = mapped_column(String(255))
    taxonomy_category: Mapped[str | None] = mapped_column(String(64), comment="预置分类")
    keywords: Mapped[list | None] = mapped_column(JSON, comment="[{'word','weight'}]")
    representative_text: Mapped[list | None] = mapped_column(JSON, comment="[{'voice_id','text','score'}]")
    voice_count: Mapped[int | None] = mapped_column(Integer)
    share_pct: Mapped[float | None] = mapped_column(Numeric(5, 2), comment="声量占比%")
    sentiment_dist: Mapped[dict | None] = mapped_column(JSON, comment="{'positive','neutral','negative'}")
    daily_trend: Mapped[dict | None] = mapped_column(JSON, comment="{'2026-08-01': n}")
    product_dist: Mapped[dict | None] = mapped_column(JSON, comment="{product_id: count}")
    severity_llm: Mapped[int | None] = mapped_column(Integer, comment="LLM 严重度 1-5")
    solvability_llm: Mapped[int | None] = mapped_column(Integer, comment="LLM 可解决性 1-5")
    status: Mapped[str | None] = mapped_column(String(16), default="pending", comment="pending/confirmed/manual")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("ix_topics_batch", "batch_id"),
        Index("ix_topics_category", "taxonomy_category"),
    )


class TopicMembershipORM(Base):
    """topic_memberships：主题 × 原声 归属"""

    __tablename__ = "topic_memberships"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    topic_id: Mapped[int] = mapped_column(ForeignKey("topics.id", ondelete="CASCADE"))
    voice_id: Mapped[int] = mapped_column(ForeignKey("voices.id", ondelete="CASCADE"))
    prob: Mapped[float | None] = mapped_column(Numeric(6, 4), comment="归属强度(质心余弦)")
    is_representative: Mapped[bool] = mapped_column(Boolean, default=False)
    source_label: Mapped[str | None] = mapped_column(String(16), default="cluster", comment="cluster/rematch")

    __table_args__ = (
        UniqueConstraint("topic_id", "voice_id", name="uq_topic_voice"),
        Index("ix_membership_voice", "voice_id"),
    )
