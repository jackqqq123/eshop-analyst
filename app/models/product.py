"""商品页 ORM（V2-M2 F5，数据导入后自动生成 + 人工补充字段）"""

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Index,
    JSON,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class ProductORM(Base):
    """products：商品页实体（常规字段自动填充，specs/owner/notes 人工可编辑）"""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(String(64), unique=True, comment="商品id（与 voices/orders.product_id 对齐）")
    store_id: Mapped[str | None] = mapped_column(String(64), comment="店铺归属（按原始店铺名归并）")
    product_title: Mapped[str | None] = mapped_column(String(512), comment="商品标题（自动）")
    image_url: Mapped[str | None] = mapped_column(String(512), comment="商品主图链接（自动，订单导出主图）")
    product_url: Mapped[str | None] = mapped_column(String(512), comment="商品链接（自动，含 item.htm?id=）")
    price_min: Mapped[float | None] = mapped_column(Numeric(12, 2), comment="单价区间下限（自动，orders.unit_price min）")
    price_max: Mapped[float | None] = mapped_column(Numeric(12, 2), comment="单价区间上限（自动，orders.unit_price max）")
    sales_count: Mapped[int | None] = mapped_column(BigInteger, comment="销量（自动，orders 子订单行数）")
    good_review_rate: Mapped[float | None] = mapped_column(Numeric(5, 2), comment="好评率%（自动，voices.star_rating 4-5 星/评价类）")
    return_rate: Mapped[float | None] = mapped_column(Numeric(5, 2), comment="退货率%（自动，refunded/orders）")
    stats_start: Mapped[date | None] = mapped_column(Date, comment="统计跨度起（自动，最早订单/原声日期）")
    stats_end: Mapped[date | None] = mapped_column(Date, comment="统计跨度止（自动，最新订单/原声日期）")
    # 人工补充字段
    specs: Mapped[dict | None] = mapped_column(JSON, comment="规格/定位等补充字段 JSON")
    owner: Mapped[str | None] = mapped_column(String(64), comment="负责人（人工）")
    notes: Mapped[str | None] = mapped_column(Text, comment="备注（人工）")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_products_store", "store_id"),
        Index("ix_products_title", "product_title"),
    )
