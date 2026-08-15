"""closed_loop 路由：闭环任务看板 / 状态流转 / 效果指标 / 时效验证

V2-M3 F9：
- POST /api/closed-loop/tasks/{tid}/verify：配置 落地日/观察窗/验证指标，生成 baseline + 写 metric_snapshots + 启动观察
- GET /api/closed-loop/effects：返回 measure_landed_date/effect_window_days/effect_metric/effect_verdict，读取时惰性刷新判定
"""

from datetime import date, timedelta

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import (
    ClosedLoopTaskORM,
    MetricSnapshotORM,
    ProductORM,
    SuggestionORM,
    TaskMetricORM,
)
from app.services.effect import (
    data_reference_for,
    metric_daily_series,
    metric_value_at,
    refresh_effect_verdict,
    task_product_id,
    task_topic_id,
)
from app.services.store_scope import store_topic_ids

router = APIRouter(prefix="/api", tags=["closed_loop"])

STATUS_FLOW = ["open", "in_progress", "done", "verified", "cancelled"]
EFFECT_METRICS = ["good_review_rate", "return_rate", "complaint_rate", "topic_share"]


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
        # V2-M3 F9 时效验证
        "measure_landed_date": t.measure_landed_date.isoformat() if t.measure_landed_date else None,
        "effect_window_days": t.effect_window_days,
        "effect_metric": t.effect_metric,
        "effect_verdict": t.effect_verdict,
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


class VerifyIn(BaseModel):
    measure_landed_date: str
    effect_window_days: int = 14
    effect_metric: str = "complaint_rate"
    topic_id: int | None = None


class MetricIn(BaseModel):
    metric_date: str
    voice_count: int | None = None
    share_pct: float | None = None
    delta: float | None = None
    source: str | None = "manual"


async def _upsert_snapshot(session, task, store_id, product_id, topic_id, metric_type, d, value, base_count, source):
    existing = (await session.execute(
        select(MetricSnapshotORM).where(
            MetricSnapshotORM.task_id == task.id,
            MetricSnapshotORM.metric_type == metric_type,
            MetricSnapshotORM.metric_date == d,
        )
    )).scalar_one_or_none()
    if existing:
        existing.value = value
        existing.base_count = base_count
        existing.source = source
    else:
        session.add(MetricSnapshotORM(
            task_id=task.id,
            store_id=store_id,
            product_id=product_id,
            topic_id=topic_id,
            metric_type=metric_type,
            metric_date=d,
            value=value,
            base_count=base_count,
            source=source,
        ))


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


@router.post("/closed-loop/tasks/{tid}/verify")
async def verify_task(tid: int, body: VerifyIn):
    """时效验证配置：落地日 + 观察窗 + 验证指标 → 生成 baseline + 写快照 + 启动观察

    - baseline = 落地日前 7 天指标均值（写 metric_snapshots source=baseline）
    - 观察窗内已有数据的日期写 observation 快照
    - effect_verdict 按 基线 vs 当前 判定 pending/observing/effective/ineffective
    """
    if body.effect_metric not in EFFECT_METRICS:
        return {"detail": f"effect_metric 必须是 {EFFECT_METRICS}"}
    try:
        landed = date.fromisoformat(body.measure_landed_date)
    except ValueError:
        return {"detail": "measure_landed_date 格式需为 YYYY-MM-DD"}

    async with eshop_pg_client_manager.session_factory() as session:
        t = (await session.execute(
            select(ClosedLoopTaskORM).where(ClosedLoopTaskORM.id == tid)
        )).scalar_one_or_none()
        if not t:
            return {"detail": "not found"}

        pid = await task_product_id(session, t)
        if not pid:
            return {"detail": "任务未关联建议，无法确定商品"}

        tid_fk = body.topic_id or await task_topic_id(session, t)
        metric = body.effect_metric
        window_days = body.effect_window_days

        # 店铺归属（优先 products 表，其次该商品任意原声）
        store_row = (await session.execute(
            select(ProductORM.store_id).where(ProductORM.product_id == pid)
        )).scalar_one_or_none()
        store_id = store_row if isinstance(store_row, str) else None

        t.measure_landed_date = landed
        t.effect_window_days = window_days
        t.effect_metric = metric

        # 1) 生成 baseline（落地日前 7 天均值，快照落点在落地日前一天避免与观察期同日冲突）
        baseline = await metric_value_at(session, pid, metric, tid_fk, at=landed)
        if baseline and baseline["value"] is not None:
            await _upsert_snapshot(
                session, t, store_id, pid, tid_fk, metric,
                landed - timedelta(days=1), baseline["value"], baseline["base_count"], "baseline",
            )
            t.baseline_metric = {"metric": metric, "baseline": baseline["value"], "target": None}
        else:
            t.baseline_metric = {"metric": metric, "baseline": None, "target": None}

        # 2) 观察窗内已有数据写 observation 快照（落地日 ~ 落地日+窗）
        ref = await data_reference_for(session, metric)
        obs_end = min(ref, landed + timedelta(days=window_days))
        if obs_end >= landed:
            series = await metric_daily_series(session, pid, metric, tid_fk, start=landed, end=obs_end)
            for p in series:
                if p["value"] is None:
                    continue
                await _upsert_snapshot(
                    session, t, store_id, pid, tid_fk, metric,
                    date.fromisoformat(p["date"]), p["value"], p["base_count"], "observation",
                )

        # 3) 启动观察：判定并持久化
        await refresh_effect_verdict(session, t)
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
async def effects(store_id: str | None = None, suggestion_id: int | None = None):
    """各任务效果：baseline/观察窗/判定 + 效果时序（读取时惰性刷新 effect_verdict）"""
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
        if suggestion_id:
            stmt = stmt.where(ClosedLoopTaskORM.suggestion_id == suggestion_id)
        tasks = (await session.execute(stmt)).scalars().all()
        result = []
        for t in tasks:
            # 惰性刷新判定（数据可能后续增长）
            await refresh_effect_verdict(session, t)
            metrics = (await session.execute(
                select(TaskMetricORM).where(TaskMetricORM.task_id == t.id).order_by(TaskMetricORM.metric_date)
            )).scalars().all()
            sug = None
            if t.suggestion_id:
                sug = (await session.execute(
                    select(SuggestionORM).where(SuggestionORM.id == t.suggestion_id)
                )).scalar_one_or_none()
            metrics = [
                {"date": m.metric_date.isoformat(), "share_pct": float(m.share_pct or 0) if m.share_pct else None,
                 "delta": float(m.delta) if m.delta else None, "source": m.source}
                for m in metrics
            ]
            # V2-M4 M5 演示数据标注：manual=demo 手工构造；auto=真实回测
            data_source = "demo" if any(m.get("source") == "manual" for m in metrics) else "auto"
            result.append({
                "task_id": t.id,
                "task_title": t.task_title,
                "status": t.status,
                "baseline_metric": t.baseline_metric or {},
                "suggestion_title": sug.title if sug else None,
                "suggestion_id": sug.id if sug else None,
                "product_id": sug.product_id if sug else None,
                # V2-M3 F9 时效验证
                "measure_landed_date": t.measure_landed_date.isoformat() if t.measure_landed_date else None,
                "effect_window_days": t.effect_window_days,
                "effect_metric": t.effect_metric,
                "effect_verdict": t.effect_verdict,
                "data_source": data_source,
                "metrics": metrics,
            })
        await session.commit()
    return result
