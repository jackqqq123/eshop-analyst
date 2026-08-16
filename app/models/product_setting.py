"""产品统计时间跨度配置 ORM（V2-M4 F2）"""

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class ProductSettingORM(Base):
    """product_settings：每产品统计跨度配置（F2 产品统计时间跨度）

    - product_id 唯一；store_id 店铺归属
    - stats_start_date：统计起点（默认上架/首次数据日）
    - stats_window_days：统计窗口天数（30/90/自定义）
    - use_custom_window：是否用自定义窗口覆盖全局默认
    - notes：备注
    """

    __tablename__ = "product_settings"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    product_id: Mapped[str] = mapped_column(String(64), unique=True, comment="商品 id（与 products/orders.product_id 对齐）")
    store_id: Mapped[str | None] = mapped_column(String(64), comment="店铺归属")
    stats_start_date: Mapped[date | None] = mapped_column(Date, comment="统计起点")
    stats_window_days: Mapped[int | None] = mapped_column(Integer, default=30, comment="统计窗口天数")
    use_custom_window: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否启用自定义窗口")
    notes: Mapped[str | None] = mapped_column(Text, comment="备注")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (Index("ix_product_settings_store", "store_id"),)
