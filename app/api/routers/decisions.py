"""decisions 路由：优先级决策行动清单（V2-M4 F11）

- GET /api/decisions/action-list：按 priority_score 排序的待处理建议行动清单
  - store 过滤（经 store_topic_ids / store_product_ids）
  - 每条返回 建议 + 机会分 + 退货率 + 趋势 + priority_basis
  - 优先级惰性计算（确定性公式，与 scripts/run_priorities.py 一致；未跑脚本也即时可用）
"""

from typing import Optional

from fastapi import APIRouter, Query
from sqlalchemy import or_, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import OpportunityORM, SuggestionORM
from app.services.priority import compute_priority, product_good_review_rate, product_return_rate
from app.services.store_scope import store_product_ids, store_topic_ids

router = APIRouter(prefix="/api", tags=["decisions"])


def _sug_dict(s):
    return {
        "id": s.id,
        "opportunity_id": s.opportunity_id,
        "topic_id": s.topic_id,
        "product_id": s.product_id,
        "title": s.title,
        "problem_desc": s.problem_desc,
        "measures": s.measures or [],
        "expected_benefit": s.expected_benefit,
        "quantified_target": s.quantified_target or {},
        "involved_departments": s.involved_departments or [],
        "priority": s.priority,
        "status": s.status,
        "priority_score": float(s.priority_score) if s.priority_score is not None else None,
        "priority_basis": s.priority_basis or {},
        "oa_ticket_no": s.oa_ticket_no,
        "pushed_at": s.pushed_at.isoformat() if s.pushed_at else None,
    }


@router.get("/decisions/action-list")
async def action_list(
    store_id: Optional[str] = None,
    product_id: Optional[str] = None,
    status: Optional[str] = None,
    only_pushed: Optional[int] = Query(None, ge=0, le=1),
    limit: int = 100,
):
    """优先级行动清单：待处理建议按 priority_score 降序

    only_pushed=1：只返回已推送 OA 工单（oa_ticket_no 非空）的建议。
    """
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(SuggestionORM)
        conds = []
        if product_id:
            conds.append(SuggestionORM.product_id == product_id)
        if status:
            conds.append(SuggestionORM.status == status)
        if only_pushed:
            conds.append(SuggestionORM.oa_ticket_no.isnot(None))
        if store_id:
            ids = await store_topic_ids(session, store_id)
            pids = await store_product_ids(session, store_id)
            if not ids and not pids:
                return []
            sub = []
            if ids:
                sub.append(SuggestionORM.topic_id.in_(ids))
            if pids:
                sub.append(SuggestionORM.product_id.in_(pids))
            conds.append(or_(*sub))
        if conds:
            stmt = stmt.where(*conds)
        sugs = (await session.execute(stmt)).scalars().all()
        if not sugs:
            return []

        opp_ids = {s.opportunity_id for s in sugs if s.opportunity_id}
        opps = {}
        if opp_ids:
            opps = {o.id: o for o in (await session.execute(
                select(OpportunityORM).where(OpportunityORM.id.in_(opp_ids))
            )).scalars().all()}
        # 产品级数据批量预取（避免 N+1）
        rr_cache: dict[str, dict] = {}
        gr_cache: dict[str, dict] = {}
        pids = {s.product_id for s in sugs if s.product_id}
        for pid in pids:
            rr_cache[pid] = await product_return_rate(session, pid)
            gr_cache[pid] = await product_good_review_rate(session, pid)

        items = []
        for s in sugs:
            res = await compute_priority(
                session, s,
                opp=opps.get(s.opportunity_id),
                return_rate=rr_cache.get(s.product_id),
                good_review=gr_cache.get(s.product_id),
            )
            opp = opps.get(s.opportunity_id)
            d = _sug_dict(s)
            d["priority_score"] = res["score"]
            d["priority_basis"] = res["basis"]
            d["priority"] = res["level"]
            d["opportunity_score"] = float(opp.opportunity_score) if opp and opp.opportunity_score is not None else None
            d["return_rate_pct"] = rr_cache.get(s.product_id, {}).get("rate_pct")
            d["trend_score"] = float(opp.trend_score) if opp and opp.trend_score is not None else None
            d["solvability_score"] = float(opp.solvability_score) if opp and opp.solvability_score is not None else None
            items.append(d)

        items.sort(key=lambda x: -(x["priority_score"] or 0))
        return items[:limit]
