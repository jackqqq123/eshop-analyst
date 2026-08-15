"""M4 demo_seed：注入演示用闭环任务 + 改进后指标，验证 PDCA 闭环效果曲线

用法：.venv/Scripts/python -m scripts.demo_seed
幂等：先清 closed_loop_tasks / task_metrics 再插演示数据。
"""

import asyncio
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import ClosedLoopTaskORM, SuggestionORM, TaskMetricORM, TopicORM
from app.core.log import get_logger

log = get_logger("demo_seed")

# 演示闭环任务：suggestion → task → 效果时序（改进后投诉占比下降）
DEMO_TASKS = [
    {
        "match_title": "壶盖解体",  # 按建议标题关键词匹配
        "task_title": "养生壶盖结构加强迭代",
        "owner": "李工", "department": "结构研发", "due_date_days": 10,
        "status": "verified",
        "baseline": {"metric": "壶盖解体投诉占比", "baseline": 13.3, "target": 6.0},
        "metrics": [  # (天前, share_pct, delta)
            (8, 13.3, 0.0), (6, 11.8, -1.5), (4, 10.2, -3.1), (2, 8.9, -4.4),
        ],
    },
    {
        "match_title": "退货退款",
        "task_title": "退货退款流程客服话术优化",
        "owner": "陈姐", "department": "客服运营", "due_date_days": 5,
        "status": "in_progress",
        "baseline": {"metric": "退货退款咨询占比", "baseline": 11.75, "target": 8.0},
        "metrics": [
            (6, 11.75, 0.0), (3, 10.9, -0.85),
        ],
    },
    {
        "match_title": "充电",  # 抽水器充电
        "task_title": "抽水器充电电路可靠性优化",
        "owner": "张工", "department": "硬件研发", "due_date_days": 15,
        "status": "open",
        "baseline": {"metric": "充电故障投诉占比", "baseline": 13.53, "target": 7.0},
        "metrics": [
            (5, 13.53, 0.0),
        ],
    },
]


def _match_suggestion(kw: str, suggestions: list) -> tuple:
    """B4 按 match_title 关键词匹配建议标题，避免按 id 顺序错配。

    优先完整短语（"壶盖解体"→标题含"壶盖解体"），其次 2 字前缀片段
    （"壶盖解体"→含"壶盖"、"退货退款"→含"退货"）。返回 (suggestion, 是否前缀兜底)。
    """
    if not kw:
        return None, False
    for cand in suggestions:
        if kw in (cand.title or ""):
            return cand, False
    prefix = kw[:2]
    if len(prefix) >= 2:
        for cand in suggestions:
            if prefix in (cand.title or ""):
                return cand, True
    return None, False


async def run():
    eshop_pg_client_manager.init()
    session_factory = eshop_pg_client_manager.session_factory
    today = date.today()

    async with session_factory() as s:
        # 清旧
        await s.execute(delete(TaskMetricORM))
        await s.execute(delete(ClosedLoopTaskORM))

        suggestions = (await s.execute(select(SuggestionORM))).scalars().all()
        topics = (await s.execute(select(TopicORM))).scalars().all()

        created = 0
        ordered_sugs = sorted(suggestions, key=lambda x: x.id)
        for demo in DEMO_TASKS:
            kw = demo["match_title"]
            # B4: 按 DEMO_TASKS[].match_title 在建议标题关键词匹配（如"壶盖解体"→标题含"壶盖"），
            #     不再按建议 id 顺序取前 N 条；匹配不到告警并跳过，不静默错配。
            sug, prefix_fallback = _match_suggestion(kw, ordered_sugs)
            if sug is None:
                log.warning("B4 未找到标题含「%s」的建议，跳过任务「%s」", kw, demo["task_title"])
                continue
            if prefix_fallback:
                log.info("B4 标题无完整「%s」，用前缀「%s」匹配到建议 #%d「%s」",
                         kw, kw[:2], sug.id, sug.title)
            # B2: 把闭环基线同步写入建议量化目标（从 X% 降到 Y%），闭环曲线可对照验收
            sug.quantified_target = demo["baseline"]
            log.info("B2 同步量化目标到建议 #%d「%s」: %s", sug.id, sug.title, demo["baseline"])
            task = ClosedLoopTaskORM(
                suggestion_id=sug.id,
                task_title=demo["task_title"],
                owner=demo["owner"],
                department=demo["department"],
                due_date=today + timedelta(days=demo["due_date_days"]),
                status=demo["status"],
                baseline_metric=demo["baseline"],
            )
            s.add(task)
            await s.flush()
            for days_ago, share, delta in demo["metrics"]:
                s.add(TaskMetricORM(
                    task_id=task.id,
                    topic_id=sug.topic_id,
                    product_id=sug.product_id,
                    metric_date=today - timedelta(days=days_ago),
                    share_pct=share,
                    delta=delta,
                    source="manual",
                ))
            created += 1

        await s.commit()
        log.info("demo_seed 完成，创建闭环任务 %d 条", created)

        # 打印效果
        effects = (await s.execute(select(ClosedLoopTaskORM))).scalars().all()
        print("\n===== 闭环任务效果 =====")
        for t in effects:
            ms = (await s.execute(
                select(TaskMetricORM).where(TaskMetricORM.task_id == t.id).order_by(TaskMetricORM.metric_date)
            )).scalars().all()
            shares = [float(m.share_pct) for m in ms if m.share_pct]
            trend = f"{shares[0]:.2f}% → {shares[-1]:.2f}%" if len(shares) >= 2 else "—"
            print(f"  [{t.status}] {t.task_title} | {trend} | baseline={t.baseline_metric}")

    await eshop_pg_client_manager.close()


if __name__ == "__main__":
    asyncio.run(run())
