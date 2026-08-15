"""dataflow 路由：数据处理过程可视化（V2-M1 F3/F10）

聚合各管线节点最新批次状态：
数据接入 → 清洗去重 → 情感打标 → 主题聚类 → 机会评分 → 建议生成 → 闭环验证
数据来源：sources / voices / topics / opportunities / suggestions / closed_loop_tasks
"""

from fastapi import APIRouter
from sqlalchemy import func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import (
    ClosedLoopTaskORM,
    OpportunityORM,
    SourceORM,
    SuggestionORM,
    TopicORM,
    VoiceORM,
)

router = APIRouter(prefix="/api", tags=["dataflow"])


@router.get("/dataflow")
async def dataflow():
    async with eshop_pg_client_manager.session_factory() as session:
        # 数据接入：最新批次
        latest_source = (await session.execute(
            select(SourceORM).order_by(SourceORM.created_at.desc()).limit(1)
        )).scalar_one_or_none()
        sources_count = (await session.execute(
            select(func.count()).select_from(SourceORM)
        )).scalar() or 0

        # 清洗去重：voices 总数
        voices_total = (await session.execute(
            select(func.count()).select_from(VoiceORM)
        )).scalar() or 0
        # 情感打标：二次打标（emotion_llm 非空计数）
        emotion_llm = (await session.execute(
            select(func.count()).select_from(VoiceORM).where(VoiceORM.emotion_llm.isnot(None))
        )).scalar() or 0

        # 主题聚类
        topics_total = (await session.execute(
            select(func.count()).select_from(TopicORM)
        )).scalar() or 0
        topics_covered = (await session.execute(
            select(func.count()).select_from(TopicORM).where(TopicORM.voice_count.isnot(None))
        )).scalar() or 0

        # 机会评分
        opp_total = (await session.execute(
            select(func.count()).select_from(OpportunityORM)
        )).scalar() or 0
        opp_scored = (await session.execute(
            select(func.count()).select_from(OpportunityORM).where(
                OpportunityORM.opportunity_score.isnot(None)
            )
        )).scalar() or 0

        # 建议生成
        sug_total = (await session.execute(
            select(func.count()).select_from(SuggestionORM)
        )).scalar() or 0

        # 闭环验证
        task_total = (await session.execute(
            select(func.count()).select_from(ClosedLoopTaskORM)
        )).scalar() or 0
        task_done = (await session.execute(
            select(func.count()).select_from(ClosedLoopTaskORM).where(
                ClosedLoopTaskORM.status.in_(["done", "verified"])
            )
        )).scalar() or 0

    return {
        "updated_at": None,
        "nodes": [
            {
                "key": "ingest",
                "name": "数据接入",
                "status": "done" if sources_count else "idle",
                "batch_id": latest_source.batch_id if latest_source else None,
                "batch_time": latest_source.created_at.isoformat() if latest_source else None,
                "count": sources_count,
                "detail": f"{sources_count} 个来源批次",
            },
            {
                "key": "clean",
                "name": "清洗去重",
                "status": "done" if voices_total else "idle",
                "count": voices_total,
                "detail": f"{voices_total} 条去重原声",
            },
            {
                "key": "emotion",
                "name": "情感打标",
                "status": "done" if emotion_llm else ("done" if voices_total else "idle"),
                "count": emotion_llm or voices_total,
                "detail": f"LLM 二次打标 {emotion_llm} 条（规则 {voices_total} 条）",
            },
            {
                "key": "cluster",
                "name": "主题聚类",
                "status": "done" if topics_total else "idle",
                "count": topics_total,
                "detail": f"{topics_total} 个主题（{topics_covered} 个已覆盖声量）",
            },
            {
                "key": "opportunity",
                "name": "机会评分",
                "status": "done" if opp_total else "idle",
                "count": opp_total,
                "detail": f"{opp_total} 条改进机会（{opp_scored} 条已评分）",
            },
            {
                "key": "suggestion",
                "name": "建议生成",
                "status": "done" if sug_total else "idle",
                "count": sug_total,
                "detail": f"{sug_total} 条改进建议",
            },
            {
                "key": "closed_loop",
                "name": "闭环验证",
                "status": "done" if task_done else ("idle" if not task_total else "running"),
                "count": task_total,
                "detail": f"{task_done}/{task_total} 任务完成",
            },
        ],
    }
