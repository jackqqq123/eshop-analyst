"""导入模板注册表 ORM（V2-M1 F3，M2 5.1 底座）"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    JSON,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class ImportTemplateORM(Base):
    """import_templates：导入模板（预置 + 用户自定义），column_map 为 源列名→标准字段 映射"""

    __tablename__ = "import_templates"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    template_key: Mapped[str] = mapped_column(String(64), unique=True, comment="模板标识，如 order_taobao/qianniu_review")
    platform: Mapped[str | None] = mapped_column(String(32), comment="平台 淘宝/千牛/京东/抖音/通用")
    content_type: Mapped[str | None] = mapped_column(
        String(32), default="review", comment="order/review/qa/chat/social/refund"
    )
    name: Mapped[str | None] = mapped_column(String(128), comment="模板名")
    column_map: Mapped[dict] = mapped_column(JSON, comment="{'源列名':'标准字段', ...}")
    channel_default: Mapped[str | None] = mapped_column(String(32), comment="渠道默认值")
    voice_type_default: Mapped[str | None] = mapped_column(String(32), comment="原声类型默认值")
    is_preset: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
