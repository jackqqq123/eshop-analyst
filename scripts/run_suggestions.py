"""M2 LLM 改进建议生成：对机会（或 Top N）生成结构化建议，写 suggestions

用法：.venv/Scripts/python -m scripts.run_suggestions [--limit N]
"""

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, select

from app.clients.llm_client import LLMClient
from app.clients.pg_client import eshop_pg_client_manager
from app.core.log import get_logger
from app.models import OpportunityORM, SuggestionORM, TopicORM, VoiceORM
from app.services.suggestion_gen import generate_suggestion

log = get_logger("suggestions")


async def run(limit: int = 10):
    eshop_pg_client_manager.init()
    session_factory = eshop_pg_client_manager.session_factory
    llm = LLMClient()

    async with session_factory() as s:
        opps = (await s.execute(
            select(OpportunityORM).order_by(OpportunityORM.opportunity_score.desc()).limit(limit)
        )).scalars().all()
        topics = {t.id: t for t in (await s.execute(select(TopicORM))).scalars().all()}

        # 清旧（同机会已生成则覆盖）
        await s.execute(delete(SuggestionORM))

        count = 0
        for opp in opps:
            topic = topics.get(opp.topic_id)
            if not topic:
                continue
            # B1 证据原声：从 topic.representative_text[:5] 携带 voice_id + text + channel（不再只传 text 列表）
            rep_objs = (topic.representative_text or [])[:5]
            reps = [r.get("text", "") for r in rep_objs]
            evidence_voice_ids = [r.get("voice_id") for r in rep_objs if r.get("voice_id")]
            v_ids = [r["voice_id"] for r in rep_objs if r.get("voice_id")]
            voice_map = {}
            if v_ids:
                voice_map = {
                    v.id: v
                    for v in (await s.execute(
                        select(VoiceORM).where(VoiceORM.id.in_(v_ids))
                    )).scalars().all()
                }
            evidence_texts = [
                {
                    "voice_id": r.get("voice_id"),
                    "text": r.get("text", ""),
                    "channel": voice_map[r["voice_id"]].channel if voice_map.get(r.get("voice_id")) else None,
                }
                for r in rep_objs if r.get("voice_id")
            ]
            result = generate_suggestion(llm, {
                "product_name": opp.product_name,
                "frequency_score": float(opp.frequency_score or 0),
                "impact_score": float(opp.impact_score or 0),
                "severity_score": float(opp.severity_score or 0),
                "trend_score": float(opp.trend_score or 0),
                "solvability_score": float(opp.solvability_score or 0),
                "opportunity_score": float(opp.opportunity_score or 0),
            }, {
                "name": topic.name,
                "category": topic.taxonomy_category,
                "keywords": topic.keywords,
                "share_pct": float(topic.share_pct or 0),
            }, reps)

            s.add(SuggestionORM(
                opportunity_id=opp.id,
                topic_id=topic.id,
                product_id=opp.product_id,
                title=result["title"],
                problem_desc=result["problem_desc"],
                root_cause_hypothesis=result["root_cause_hypothesis"],
                measures=result["measures"],
                expected_benefit=result["expected_benefit"],
                evidence_voice_ids=evidence_voice_ids,
                evidence_texts=evidence_texts,
                involved_departments=result["involved_departments"],
                priority=result["priority"],
                status="draft",
                source="ai",
                ai_raw=result["ai_raw"],
                is_human_edited=False,
            ))
            count += 1
            log.info("建议 #%d: [%s] %s", count, result["priority"], result["title"])

        await s.commit()
        log.info("写入 suggestions=%d 条", count)

    await eshop_pg_client_manager.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    asyncio.run(run(args.limit))
