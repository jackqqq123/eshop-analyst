"""OA 推送/回调审计日志 ORM（V2-M4 F12）"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    JSON,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class IntegrationLogORM(Base):
    """integrations_logs：OA 推送/回调审计（F12）

    - direction: push（我方推送）/ callback（OA 回调）
    - target: oa / webhook
    - 关联 suggestion_id / task_id（可为空）
    - oa_ticket_no：工单号（幂等去重键）
    - payload：请求/回调负载 JSON
    - status：ok / mock / processed / duplicate / rejected / error
    """

    __tablename__ = "integrations_logs"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    direction: Mapped[str | None] = mapped_column(String(8), comment="push/callback")
    target: Mapped[str | None] = mapped_column(String(16), comment="oa/webhook")
    suggestion_id: Mapped[int | None] = mapped_column(BigInteger, comment="关联建议 id")
    task_id: Mapped[int | None] = mapped_column(BigInteger, comment="关联闭环任务 id")
    oa_ticket_no: Mapped[str | None] = mapped_column(String(64), comment="OA 工单号（幂等键）")
    payload: Mapped[dict | None] = mapped_column(JSON, comment="负载 JSON")
    status: Mapped[str | None] = mapped_column(String(16), comment="ok/mock/processed/duplicate/rejected/error")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
