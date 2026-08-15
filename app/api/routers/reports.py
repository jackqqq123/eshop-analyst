"""reports 路由：报告生成 / 列表 / 详情 / 导出 PPT/PDF"""

from datetime import date, timedelta

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import func, select

from app.clients.llm_client import LLMClient
from app.clients.pg_client import eshop_pg_client_manager
from app.models import ReportSnapshotORM, VoiceORM
from app.services.reporting.aggregator import aggregate_report
from app.services.reporting.narrative import generate_narrative
from app.services.reporting.pdf_exporter import export_pdf
from app.services.reporting.pptx_exporter import export_pptx
from app.conf.app_config import app_config
from pathlib import Path

router = APIRouter(prefix="/api", tags=["reports"])

EXPORT_DIR = Path(app_config.project_root if hasattr(app_config, "project_root")
                  else Path(__file__).resolve().parents[3]) / "data" / "exports"


class ReportGenIn(BaseModel):
    report_type: str = "weekly"  # weekly/monthly
    product_id: str | None = None
    period_start: str | None = None
    period_end: str | None = None
    title: str | None = None


async def _data_date_range(session) -> tuple[date | None, date | None]:
    """voices 数据实际日期范围（voice_date MIN/MAX），B3 默认周期与 period_hint 数据源"""
    row = (await session.execute(
        select(func.min(VoiceORM.voice_date), func.max(VoiceORM.voice_date))
    )).one()
    mn, mx = row
    return (mn.date() if mn else None), (mx.date() if mx else None)


async def _default_period(report_type: str, session) -> tuple[date, date]:
    """默认周期取数据实际日期范围；无数据回退今日前推（B3：默认操作不得产出空报告）"""
    mn, mx = await _data_date_range(session)
    if mn and mx:
        return mn, mx
    end = date.today()
    days = 7 if report_type == "weekly" else 30
    return end - timedelta(days=days), end


@router.post("/reports/generate")
async def generate_report(body: ReportGenIn):
    async with eshop_pg_client_manager.session_factory() as session:
        period_start, period_end = await _default_period(body.report_type, session)
        if body.period_start:
            period_start = date.fromisoformat(body.period_start)
        if body.period_end:
            period_end = date.fromisoformat(body.period_end)
        title = body.title or f"小熊电器{'周报' if body.report_type == 'weekly' else '月报'} {period_start.isoformat()}"

        data = await aggregate_report(session, period_start, period_end, body.product_id)
        narrative = generate_narrative(LLMClient(), data, body.report_type)
        snap = ReportSnapshotORM(
            report_type=body.report_type,
            period_start=period_start,
            period_end=period_end,
            product_id=body.product_id,
            title=title,
            data=data,
            narrative=narrative,
            status="done",
        )
        session.add(snap)
        await session.commit()
        await session.refresh(snap)
        rid = snap.id
        data_min, data_max = await _data_date_range(session)

    return {
        **_snap_dict(snap, data, narrative, rid),
        "period_hint": {
            "start": data_min.isoformat() if data_min else None,
            "end": data_max.isoformat() if data_max else None,
        },
    }


def _snap_dict(snap, data, narrative, rid):
    return {
        "id": rid,
        "report_type": snap.report_type,
        "period_start": snap.period_start.isoformat(),
        "period_end": snap.period_end.isoformat(),
        "title": snap.title,
        "narrative": narrative,
        "data": data,
        "status": snap.status,
    }


@router.get("/reports")
async def list_reports():
    async with eshop_pg_client_manager.session_factory() as session:
        rows = (await session.execute(
            select(ReportSnapshotORM).order_by(ReportSnapshotORM.id.desc())
        )).scalars().all()
    return [
        {"id": r.id, "report_type": r.report_type, "title": r.title,
         "period_start": r.period_start.isoformat() if r.period_start else None,
         "period_end": r.period_end.isoformat() if r.period_end else None,
         "status": r.status, "created_at": r.created_at.isoformat() if r.created_at else None}
        for r in rows
    ]


@router.get("/reports/{rid}")
async def get_report(rid: int):
    async with eshop_pg_client_manager.session_factory() as session:
        r = (await session.execute(select(ReportSnapshotORM).where(ReportSnapshotORM.id == rid))).scalar_one_or_none()
        if not r:
            return {"detail": "not found"}
    return _snap_dict(r, r.data, r.narrative, rid)


@router.delete("/reports/{rid}")
async def delete_report(rid: int):
    """删除历史报告（快照记录）"""
    async with eshop_pg_client_manager.session_factory() as session:
        r = (await session.execute(select(ReportSnapshotORM).where(ReportSnapshotORM.id == rid))).scalar_one_or_none()
        if not r:
            raise HTTPException(404, "报告不存在")
        await session.delete(r)
        await session.commit()
    return {"ok": True, "id": rid}


@router.get("/reports/{rid}/export")
async def export_report(rid: int, format: str = "pptx"):
    async with eshop_pg_client_manager.session_factory() as session:
        r = (await session.execute(select(ReportSnapshotORM).where(ReportSnapshotORM.id == rid))).scalar_one_or_none()
        if not r:
            return {"detail": "not found"}
        data = r.data or {}
        title = r.title or "report"

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    if format == "pdf":
        path = export_pdf({"title": title, "narrative": r.narrative}, data, EXPORT_DIR / f"{title}_{rid}.pdf")
        media = "application/pdf"
    else:
        path = export_pptx({"title": title, "narrative": r.narrative}, data, EXPORT_DIR / f"{title}_{rid}.pptx")
        media = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    return FileResponse(path, media_type=media, filename=Path(path).name)
