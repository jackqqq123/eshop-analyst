"""订单数据 ORM（V2-M1 F3/F6，按真实淘宝导出 19 列建模，子订单行粒度）"""

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    Index,
    JSON,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class OrderORM(Base):
    """orders：订单/子订单数据（退货率分母）"""

    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    order_no: Mapped[str | None] = mapped_column(String(64), comment="父订单编号（一个父订单可拆多行子订单）")
    sub_order_no: Mapped[str | None] = mapped_column(String(64), unique=True, comment="子订单编号（每行一个商品，可缺失=允许入库）")
    channel: Mapped[str | None] = mapped_column(String(32), comment="渠道，如 淘宝/天猫")
    store_id: Mapped[str | None] = mapped_column(String(64), comment="店铺归属（按原始店铺名归并）")
    product_id: Mapped[str | None] = mapped_column(String(64), comment="商品id（从 商品链接 item.htm?id= 解析）")
    product_title: Mapped[str | None] = mapped_column(String(512), comment="商品标题")
    sku_name: Mapped[str | None] = mapped_column(String(128), comment="颜色分类/规格名")
    order_date: Mapped[date | None] = mapped_column(Date, comment="下单日期")
    quantity: Mapped[int | None] = mapped_column(BigInteger, comment="数量")
    unit_price: Mapped[float | None] = mapped_column(Numeric(12, 2), comment="单价")
    total_amount: Mapped[float | None] = mapped_column(Numeric(12, 2), comment="订单实付款")
    refund_status: Mapped[str | None] = mapped_column(
        String(16), default="none",
        comment="none/pending/refunded（未退款/退款中/退款成功）",
    )
    order_status: Mapped[str | None] = mapped_column(String(32), comment="交易状态原文（交易成功/交易关闭…）")
    batch_id: Mapped[str | None] = mapped_column(String(64), comment="导入批次")
    source_key: Mapped[str | None] = mapped_column(String(64), comment="来源标识")
    raw_json: Mapped[dict | None] = mapped_column(JSON, comment="源行完整快照")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_orders_store_date", "store_id", "order_date"),
        Index("ix_orders_product", "product_id"),
        Index("ix_orders_refund", "refund_status"),
        Index("ix_orders_order_no", "order_no"),
    )
