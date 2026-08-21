"""客户原声明细主表 ORM"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Index,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class VoiceORM(Base):
    """voices：去重后客户原声明细（多源统一 schema）"""

    __tablename__ = "voices"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    external_id: Mapped[str | None] = mapped_column(String(128), comment="源原声id/会话id")
    source_key: Mapped[str | None] = mapped_column(String(64), comment="来源源标识")
    batch_id: Mapped[str | None] = mapped_column(String(64), comment="批次")
    channel: Mapped[str | None] = mapped_column(String(32), comment="渠道，如天猫/京东")
    emotion_raw: Mapped[str | None] = mapped_column(String(16), comment="原始情感标签")
    emotion_rule: Mapped[str | None] = mapped_column(String(16), comment="规则判定")
    emotion_llm: Mapped[str | None] = mapped_column(String(16), comment="LLM 判定")
    emotion_final: Mapped[str] = mapped_column(String(16), default="neutral", comment="最终情感")
    is_complaint: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否投诉/问题原声")
    voice_type: Mapped[str | None] = mapped_column(String(32), comment="原声类型 咨询/问大家/评价")
    star_rating: Mapped[int | None] = mapped_column(Integer, comment="评价星级 1-5（评价类原声；咨询/问大家为 NULL，V2-M2 F6）")
    voice_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), comment="原声时间")
    content: Mapped[str | None] = mapped_column(Text, comment="原始全文")
    content_clean: Mapped[str | None] = mapped_column(Text, comment="清洗后关键句拼接")
    sentences: Mapped[list | None] = mapped_column(JSON, comment="切句 [{'i','text','is_issue'}]")
    shop_name: Mapped[str | None] = mapped_column(String(128))
    store_id: Mapped[str | None] = mapped_column(String(64), comment="店铺归属（V2-M1 F1，按原始店铺名归并）")
    order_no: Mapped[str | None] = mapped_column(String(64), comment="订单号/退货单号（M2 调整二关联）")
    product_id: Mapped[str | None] = mapped_column(String(64), comment="商品id")
    product_title: Mapped[str | None] = mapped_column(String(512), comment="商品标题")
    product_url: Mapped[str | None] = mapped_column(String(512))
    dedup_key: Mapped[str | None] = mapped_column(String(64), unique=True, comment="规范化后 MD5，精确去重（DB 唯一完整性键）")
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False, comment="Qdrant 语义去重：与本库既有原声语义重复（表述不同但意思相同）")
    dup_of_voice_id: Mapped[int | None] = mapped_column(BigIntPK, nullable=True, comment="语义去重命中重复的原声 id（代表句/第一次出现者）")
    raw_json: Mapped[dict | None] = mapped_column(JSON, comment="源行完整快照")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_voices_product_date", "product_id", "voice_date"),
        Index("ix_voices_emotion", "emotion_final"),
        Index("ix_voices_batch", "batch_id"),
        Index("ix_voices_complaint", "is_complaint"),
    )
