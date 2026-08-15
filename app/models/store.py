"""店铺实体 / 店铺成员 / 店铺名归并缓存 ORM（V2-M1 F1）"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class StoreORM(Base):
    """stores：店铺实体（手工创建，或导入时按店铺名自动归并建店）"""

    __tablename__ = "stores"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    store_id: Mapped[str] = mapped_column(String(64), unique=True, comment="店铺唯一标识（核心店名）")
    store_name: Mapped[str] = mapped_column(String(128), comment="展示店名")
    platform: Mapped[str | None] = mapped_column(
        String(16), default="other", comment="tmall/jd/douyin/other"
    )
    owner: Mapped[str | None] = mapped_column(String(64), comment="负责人")
    status: Mapped[str | None] = mapped_column(
        String(16), default="active", comment="active/disabled"
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (Index("ix_stores_status", "status"),)


class StoreMemberORM(Base):
    """store_members：店铺成员/角色（一人可绑多店）"""

    __tablename__ = "store_members"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"))
    user_id: Mapped[str] = mapped_column(String(64), comment="用户标识")
    display_name: Mapped[str | None] = mapped_column(String(64), comment="显示名")
    role: Mapped[str | None] = mapped_column(
        String(32), default="operator",
        comment="product_manager/department_manager/store_manager/operator",
    )
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("store_id", "user_id", name="uq_store_member"),
        Index("ix_store_member_user", "user_id"),
    )


class StoreAliasORM(Base):
    """store_aliases：店铺名归并缓存（导入时按核心店名匹配，未确认写入待人工确认）"""

    __tablename__ = "store_aliases"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"))
    alias: Mapped[str] = mapped_column(String(128), unique=True, comment="原始店铺名")
    source: Mapped[str | None] = mapped_column(String(32), default="auto_import", comment="来源")
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False, comment="是否人工确认")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (Index("ix_store_alias_confirmed", "confirmed"),)
