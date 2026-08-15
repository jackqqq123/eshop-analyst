"""opportunities 路由：改进机会列表 / 详情（V2-M2 F7 扩展：退货率维度 + 筛选）"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import OpportunityORM, SuggestionORM, TopicMembershipORM, TopicORM, VoiceORM
from app.services.store_scope import store_topic_ids
from app.services.window import data_reference_date, dt_end, dt_start, resolve_window

router = APIRouter(prefix="/api", tags=["opportunities"])


def _to_dict(o, topic_name=None, suggestion_id=None, suggestion_status=None):
    return {
        "id": o.id,
        "topic_id": o.topic_id,
        "product_id": o.product_id,
        "product_name": o.product_name,
        "topic_name": topic_name or "",
        "voice_count": o.voice_count,
        "share_pct": float(o.share_pct or 0),
        "frequency_score": float(o.frequency_score or 0),
        "impact_score": float(o.impact_score or 0),
        "severity_score": float(o.severity_score or 0),
        "trend_score": float(o.trend_score or 0),
        "solvability_score": float(o.solvability_score or 0),
        "exposure_score": float(o.exposure_score or 0),
        "return_rate_score": float(o.return_rate_score) if o.return_rate_score is not None else None,
        "opportunity_type": o.opportunity_type,
        "opportunity_score": float(o.opportunity_score or 0),
        "rank": o.rank,
        "status": o.status,
        # V2-M6 机会跟踪：关联建议（opportunity_id 关联；无则 None，前端显示「跟踪」按钮）
        "suggestion_id": suggestion_id,
        "suggestion_status": suggestion_status,
    }


async def _window_topic_ids(session, store_id, product_id, start, end) -> set[int] | None:
    """时间窗内有原声的主题 id 集合；无时间窗返回 None（不筛选）"""
    stmt = select(TopicMembershipORM.topic_id).join(VoiceORM, VoiceORM.id == TopicMembershipORM.voice_id)
    conds = []
    if store_id:
        conds.append(VoiceORM.store_id == store_id)
    if product_id:
        conds.append(VoiceORM.product_id == product_id)
    if start:
        conds.append(VoiceORM.voice_date >= dt_start(start))
    if end:
        conds.append(VoiceORM.voice_date <= dt_end(end))
    if conds:
        stmt = stmt.where(*conds)
    rows = await session.execute(stmt.distinct())
    return {r[0] for r in rows}


@router.get("/opportunities")
async def list_opportunities(
    product_id: Optional[str] = None,
    store_id: Optional[str] = None,
    window: Optional[str] = Query(None, pattern="^(1m|7d|custom)$"),
    start: Optional[str] = None,
    end: Optional[str] = None,
    type: Optional[str] = Query(None, alias="opportunity_type"),
    limit: int = Query(50, ge=1, le=200),
):
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(OpportunityORM).order_by(OpportunityORM.opportunity_score.desc()).limit(limit)
        if product_id:
            stmt = stmt.where(OpportunityORM.product_id == product_id)
        if store_id:
            ids = await store_topic_ids(session, store_id)
            if not ids:
                return []
            stmt = stmt.where(OpportunityORM.topic_id.in_(ids))
        w = resolve_window(window, start, end, await data_reference_date(session))
        if w:
            wids = await _window_topic_ids(session, store_id, product_id, w[0], w[1])
            if not wids:
                return []
            stmt = stmt.where(OpportunityORM.topic_id.in_(wids))
        if type:
            stmt = stmt.where(OpportunityORM.opportunity_type == type)
        rows = (await session.execute(stmt)).scalars().all()
        topic_ids = {o.topic_id for o in rows if o.topic_id}
        topics = {t.id: t for t in (await session.execute(
            select(TopicORM).where(TopicORM.id.in_(topic_ids)) if topic_ids else select(TopicORM).where(False)
        )).scalars().all()} if topic_ids else {}
        # 机会跟踪：拉取关联建议（opportunity_id 关联），供前端显示状态/打开模态框
        opp_ids = [o.id for o in rows]
        sug_by_opp = {}
        if opp_ids:
            sug_rows = (await session.execute(
                select(SuggestionORM).where(SuggestionORM.opportunity_id.in_(opp_ids))
            )).scalars().all()
            sug_by_opp = {s.opportunity_id: s for s in sug_rows if s.opportunity_id}
    return [
        _to_dict(
            o,
            topics.get(o.topic_id).name if o.topic_id in topics else None,
            suggestion_id=sug_by_opp[o.id].id if o.id in sug_by_opp else None,
            suggestion_status=sug_by_opp[o.id].status if o.id in sug_by_opp else None,
        )
        for o in rows
    ]


@router.get("/opportunities/{oid}")
async def get_opportunity(oid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        o = (await session.execute(
            select(OpportunityORM).where(OpportunityORM.id == oid)
        )).scalar_one_or_none()
        if not o:
            return {"detail": "not found"}
        topic = None
        if o.topic_id:
            topic = (await session.execute(
                select(TopicORM).where(TopicORM.id == o.topic_id)
            )).scalar_one_or_none()
    d = _to_dict(o, topic.name if topic else None)
    if topic:
        d["topic"] = {
            "name": topic.name,
            "description": topic.description,
            "category": topic.taxonomy_category,
            "keywords": topic.keywords,
            "representative_text": topic.representative_text,
        }
    return d


def _track_priority(score: float) -> str:
    """机会分 → 跟踪草稿建议优先级（与 priority_from_score 口径一致）"""
    if score >= 70:
        return "P0"
    if score >= 40:
        return "P1"
    return "P2"


@router.post("/opportunities/{oid}/track")
async def track_opportunity(oid: int):
    """为改进机会创建跟踪草稿建议（机会明细「跟踪」按钮）。

    - 本地确定性生成（不调 LLM，避免点一次等一次外部 API），source=manual
    - 若该机会已有关联建议则不重复创建，返回已存在的
    - 写入后进入改进跟踪列表（suggestions）
    """
    from datetime import datetime

    async with eshop_pg_client_manager.session_factory() as session:
        o = (await session.execute(
            select(OpportunityORM).where(OpportunityORM.id == oid)
        )).scalar_one_or_none()
        if not o:
            raise HTTPException(404, "机会不存在")

        # 已跟踪：返回已存在建议
        existing = (await session.execute(
            select(SuggestionORM).where(SuggestionORM.opportunity_id == o.id)
        )).scalar_one_or_none()
        if existing:
            return {
                "created": False,
                "suggestion_id": existing.id,
                "suggestion_status": existing.status,
            }

        topic = None
        if o.topic_id:
            topic = (await session.execute(
                select(TopicORM).where(TopicORM.id == o.topic_id)
            )).scalar_one_or_none()

        topic_name = topic.name if topic else "待归因主题"
        reps = (topic.representative_text or [])[:5] if topic else []
        evidence_voice_ids = [r.get("voice_id") for r in reps if r.get("voice_id")]
        evidence_texts = [{"voice_id": r.get("voice_id"), "text": r.get("text", "")} for r in reps if r.get("voice_id")]
        kws = "、".join(k.get("word", "") for k in (topic.keywords or []) if topic) or ""
        score = float(o.opportunity_score or 0)
        priority = _track_priority(score)

        sug = SuggestionORM(
            opportunity_id=o.id,
            topic_id=o.topic_id,
            product_id=o.product_id,
            title=f"【跟踪】{topic_name}",
            problem_desc=f"聚类发现「{topic_name}」相关改进机会（机会分 {score:.1f}）。" + (f"关键词：{kws}。" if kws else ""),
            root_cause_hypothesis="【假设】待结合代表原声进一步确认根因",
            measures=["待补充具体改进措施"],
            expected_benefit="待评估（机会分量化后补充预期收益）",
            evidence_voice_ids=evidence_voice_ids,
            evidence_texts=evidence_texts,
            involved_departments=["品控", "研发"],
            priority=priority,
            status="draft",
            source="manual",
            is_human_edited=True,
            edited_at=datetime.now(),
        )
        session.add(sug)
        await session.commit()
        await session.refresh(sug)

        return {
            "created": True,
            "suggestion_id": sug.id,
            "suggestion_status": sug.status,
        }
