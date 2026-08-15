"""closed_loop 路由：闭环任务看板 / 状态流转 / 效果指标"""

from datetime import date

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import ClosedLoopTaskORM, SuggestionORM, TaskMetricORM
from app.services.store_scope import store_topic_ids

router = APIRouter(prefix="/api", tags=["closed_loop"])

STATUS_FLOW = ["open", "in_progress", "done", "verified", "cancelled"]


def _task_dict(t):
    return {
        "id": t.id,
        "suggestion_id": t.suggestion_id,
        "task_title": t.task_title,
        "task_desc": t.task_desc,
        "owner": t.owner,
        "department": t.department,
        "due_date": t.due_date.isoformat() if t.due_date else None,
        "status": t.status,
        "baseline_metric": t.baseline_metric or {},
    }


class TaskIn(BaseModel):
    suggestion_id: int | None = None
    task_title: str
    task_desc: str | None = None
    owner: str | None = None
    department: str | None = None
    due_date: str | None = None
    baseline_metric: dict | None = None


class TaskUpdateIn(BaseModel):
    status: str | None = None
    owner: str | None = None
    department: str | None = None
    due_date: str | None = None


class MetricIn(BaseModel):
    metric_date: str
    voice_count: int | None = None
    share_pct: float | None = None
    delta: float | None = None
    source: str | None = "manual"


@router.get("/closed-loop/tasks")
async def list_tasks(status: str | None = None, store_id: str | None = None):
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(ClosedLoopTaskORM).order_by(ClosedLoopTaskORM.id)
        if status:
            stmt = stmt.where(ClosedLoopTaskORM.status == status)
        if store_id:
            ids = await store_topic_ids(session, store_id)
            if not ids:
                return []
            sug_ids = (await session.execute(
                select(SuggestionORM.id).where(SuggestionORM.topic_id.in_(ids))
            )).scalars().all()
            if not sug_ids:
                return []
            stmt = stmt.where(ClosedLoopTaskORM.suggestion_id.in_(sug_ids))
        rows = (await session.execute(stmt)).scalars().all()
    return [_task_dict(t) for t in rows]


@router.post("/closed-loop/tasks")
async def create_task(body: TaskIn):
    async with eshop_pg_client_manager.session_factory() as session:
        t = ClosedLoopTaskORM(
            suggestion_id=body.suggestion_id,
            task_title=body.task_title,
            task_desc=body.task_desc,
            owner=body.owner,
            department=body.department,
            due_date=date.fromisoformat(body.due_date) if body.due_date else None,
            baseline_metric=body.baseline_metric,
            status="open",
        )
        session.add(t)
        await session.commit()
        await session.refresh(t)
    return _task_dict(t)


@router.patch("/closed-loop/tasks/{tid}")
async def update_task(tid: int, body: TaskUpdateIn):
    async with eshop_pg_client_manager.session_factory() as session:
        t = (await session.execute(
            select(ClosedLoopTaskORM).where(ClosedLoopTaskORM.id == tid)
        )).scalar_one_or_none()
        if not t:
            return {"detail": "not found"}
        if body.status is not None and body.status in STATUS_FLOW:
            t.status = body.status
        if body.owner is not None:
            t.owner = body.owner
        if body.department is not None:
            t.department = body.department
        if body.due_date is not None:
            t.due_date = date.fromisoformat(body.due_date)
        await session.commit()
    return _task_dict(t)


@router.post("/closed-loop/tasks/{tid}/metrics")
async def add_metric(tid: int, body: MetricIn):
    async with eshop_pg_client_manager.session_factory() as session:
        m = TaskMetricORM(
            task_id=tid,
            metric_date=date.fromisoformat(body.metric_date),
            voice_count=body.voice_count,
            share_pct=body.share_pct,
            delta=body.delta,
            source=body.source or "manual",
        )
        session.add(m)
        await session.commit()
        await session.refresh(m)
    return {"id": m.id, "task_id": m.task_id, "metric_date": m.metric_date.isoformat(),
            "share_pct": float(m.share_pct or 0) if m.share_pct else None, "delta": m.delta}


@router.get("/closed-loop/effects")
async def effects(store_id: str | None = None):
    """各任务对应主题 share 变化序列（前端画效果曲线）"""
    async with eshop_pg_client_manager.session_factory() as session:
        stmt = select(ClosedLoopTaskORM)
        if store_id:
            ids = await store_topic_ids(session, store_id)
            if not ids:
                return []
            sug_ids = (await session.execute(
                select(SuggestionORM.id).where(SuggestionORM.topic_id.in_(ids))
            )).scalars().all()
            if not sug_ids:
                return []
            stmt = stmt.where(ClosedLoopTaskORM.suggestion_id.in_(sug_ids))
        tasks = (await session.execute(stmt)).scalars().all()
        result = []
        for t in tasks:
            metrics = (await session.execute(
                select(TaskMetricORM).where(TaskMetricORM.task_id == t.id).order_by(TaskMetricORM.metric_date)
            )).scalars().all()
            sug = None
            if t.suggestion_id:
                sug = (await session.execute(
                    select(SuggestionORM).where(SuggestionORM.id == t.suggestion_id)
                )).scalar_one_or_none()
            result.append({
                "task_id": t.id,
                "task_title": t.task_title,
                "status": t.status,
                "baseline_metric": t.baseline_metric or {},
                "suggestion_title": sug.title if sug else None,
                "metrics": [
                    {"date": m.metric_date.isoformat(), "share_pct": float(m.share_pct or 0) if m.share_pct else None,
                     "delta": float(m.delta) if m.delta else None}
                    for m in metrics
                ],
            })
    return result
