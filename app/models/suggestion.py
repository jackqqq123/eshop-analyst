"""改进建议 ORM（人工可编辑，人工字段优先）"""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.types import BigIntPK


class SuggestionORM(Base):
    """suggestions：LLM 生成的改进建议，支持人工编辑确认"""

    __tablename__ = "suggestions"

    id: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    opportunity_id: Mapped[int | None] = mapped_column(ForeignKey("opportunities.id", ondelete="SET NULL"))
    topic_id: Mapped[int | None] = mapped_column(ForeignKey("topics.id", ondelete="SET NULL"))
    product_id: Mapped[str | None] = mapped_column(String(64))
    title: Mapped[str | None] = mapped_column(String(255))
    problem_desc: Mapped[str | None] = mapped_column(Text)
    root_cause_hypothesis: Mapped[str | None] = mapped_column(Text, comment="根因假设，AI 输出带【假设】标注")
    measures: Mapped[list | None] = mapped_column(JSON, comment="改进措施列表")
    expected_benefit: Mapped[str | None] = mapped_column(Text)
    evidence_voice_ids: Mapped[list | None] = mapped_column(JSON, comment="证据原声 voice_id 列表（B1）")
    evidence_texts: Mapped[list | None] = mapped_column(JSON, comment="[{'voice_id','text','channel'}] 证据原声引用（B1）")
    quantified_target: Mapped[dict | None] = mapped_column(JSON, comment="{'metric','baseline','target'} 量化目标（B2）")
    involved_departments: Mapped[list | None] = mapped_column(JSON, comment="涉及部门")
    priority: Mapped[str | None] = mapped_column(String(8), comment="P0/P1/P2")
    # V2-M4 F11 优先级综合
    priority_score: Mapped[float | None] = mapped_column(Numeric(6, 2), comment="综合优先级分 0-100（F11 公式）")
    priority_basis: Mapped[dict | None] = mapped_column(JSON, comment="优先级因子分项（F11，前端可展开）")
    # V2-M4 F12 OA 对接
    oa_ticket_no: Mapped[str | None] = mapped_column(String(64), comment="OA 工单号（F12 推送后回填）")
    pushed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), comment="OA 推送时间")
    status: Mapped[str | None] = mapped_column(String(16), default="draft",
        comment="draft/reviewed/approved/implemented/closed")
    source: Mapped[str | None] = mapped_column(String(16), default="ai", comment="ai/manual")
    ai_raw: Mapped[dict | None] = mapped_column(JSON, comment="AI 原始输出，审计")
    is_human_edited: Mapped[bool] = mapped_column(Boolean, default=False)
    edited_by: Mapped[str | None] = mapped_column(String(64))
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
