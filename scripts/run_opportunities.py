"""M2 改进机会评分：对每个主题×品类组合计算 5 因子机会分数，写 opportunities

用法：.venv/Scripts/python -m scripts.run_opportunities
只对投诉原声（is_complaint）参与的主题×品类计算。
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, select

from app.clients.pg_client import eshop_pg_client_manager
from app.core.log import get_logger
from app.models import OpportunityORM, TopicMembershipORM, TopicORM, VoiceORM
from app.services.scoring import (
    CRITICAL_WORDS,
    compute_frequency,
    compute_impact,
    compute_severity,
    compute_solvability,
    compute_trend,
)

log = get_logger("opportunities")


async def run():
    eshop_pg_client_manager.init()
    session_factory = eshop_pg_client_manager.session_factory

    async with session_factory() as s:
        # 投诉原声总数（分母）
        total_complaint = (await s.execute(
            select(VoiceORM.id).where(VoiceORM.is_complaint.is_(True))
        )).scalars().all()
        total_complaint_ids = set(total_complaint)
        log.info("投诉原声总数: %d", len(total_complaint_ids))

        # 取所有主题 + 归属
        topics = (await s.execute(select(TopicORM))).scalars().all()
        memberships = (await s.execute(select(TopicMembershipORM))).scalars().all()
        # topic_id -> [(voice_id, ...)]
        topic_voices: dict[int, list[int]] = {}
        for m in memberships:
            topic_voices.setdefault(m.topic_id, []).append(m.voice_id)
        voice_rows = (await s.execute(select(VoiceORM))).scalars().all()
        voice_by_id = {v.id: v for v in voice_rows}

        batch_id = topics[0].batch_id if topics else "batch"

        opportunities = []
        for topic in topics:
            member_ids = topic_voices.get(topic.id, [])
            # 只保留投诉成员
            complaint_members = [vid for vid in member_ids if vid in total_complaint_ids]
            if not complaint_members:
                continue
            # 按品类聚合
            from collections import defaultdict
            prod_groups: dict[str, list[int]] = defaultdict(list)
            for vid in complaint_members:
                pid = voice_by_id[vid].product_id or "?"
                prod_groups[pid].append(vid)

            total_products = len({v.product_id for v in voice_rows if v.product_id})

            for pid, vids in prod_groups.items():
                count = len(vids)
                # 频次权重
                freq = compute_frequency(count, len(total_complaint_ids))
                # 影响面：criticality=主题 LLM 严重度归一，product_spread=该主题波及产品数/总产品数
                spread = len({voice_by_id[vid].product_id for vid in member_ids if voice_by_id[vid].product_id}) / max(total_products, 1)
                criticality = (topic.severity_llm - 1) / 4.0 if topic.severity_llm else 0.5
                impact = compute_impact(criticality, spread)
                # 严重度：负向占比 + LLM 严重度 + 安全词
                neg_share = sum(1 for vid in vids if (voice_by_id[vid].emotion_final or "") == "negative") / max(count, 1)
                critical_word = any(w in (voice_by_id[vid].content_clean or "") for vid in vids for w in CRITICAL_WORDS)
                severity = compute_severity(neg_share, topic.severity_llm, critical_word)
                # 趋势因子：主题日趋势（仅该品类？用主题整体日趋势简化）
                trend = compute_trend(topic.daily_trend or {})
                # 可解决性：主题分类 + LLM
                solvability = compute_solvability(topic.taxonomy_category, topic.solvability_llm)
                score = round(100 * freq * impact * severity * trend * solvability, 1)

                opportunities.append({
                    "topic_id": topic.id,
                    "product_id": pid,
                    "product_name": voice_by_id[vids[0]].product_title or pid,
                    "batch_id": batch_id,
                    "voice_count": count,
                    "share_pct": round(count / len(total_complaint_ids) * 100, 2),
                    "frequency_score": round(freq, 3),
                    "impact_score": round(impact, 3),
                    "severity_score": round(severity, 3),
                    "trend_score": round(trend, 3),
                    "solvability_score": round(solvability, 3),
                    "opportunity_score": score,
                })

        opportunities.sort(key=lambda x: -x["opportunity_score"])
        for i, o in enumerate(opportunities):
            o["rank"] = i + 1

        # 写库（清旧再插）
        await s.execute(delete(OpportunityORM))
        for o in opportunities:
            s.add(OpportunityORM(**o))
        await s.commit()
        log.info("写入 opportunities=%d 条", len(opportunities))

        print("\n===== 改进机会 Top8 =====")
        for o in opportunities[:8]:
            print(f"  #{o['rank']} {o['product_name'][:20]} | {o['voice_count']}条 | "
                  f"score={o['opportunity_score']} (freq={o['frequency_score']} impact={o['impact_score']} "
                  f"sev={o['severity_score']} trend={o['trend_score']} solv={o['solvability_score']})")

    await eshop_pg_client_manager.close()


if __name__ == "__main__":
    asyncio.run(run())
