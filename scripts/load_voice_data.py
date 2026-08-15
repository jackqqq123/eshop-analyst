"""M0 数据接入：读 CSV → 清洗 → 去重 → 写 sources/voices

用法：.venv/Scripts/python -m scripts.load_voice_data
幂等：每次生成新 batch_id，同源先清再插。
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.core.log import get_logger
from app.models import SourceORM, VoiceORM
from app.services.ingestion.cleaning import clean_content, dedup_key
from app.services.ingestion.csv_reader import CsvVoiceReader

log = get_logger("load")

DESIGN_DIR = Path(__file__).resolve().parents[1] / "design"

SOURCES = [
    {
        "file": "小熊电器_赛题资料_咨询原声示例 - 原声洞察_原声明细.csv",
        "source_key": "tmall_cs_zixun",
        "source_type": "cs_chat",
        "display_name": "咨询原声（天猫）",
    },
    {
        "file": "小熊电器_赛题资料_问大家原声示例 - 原声洞察_原声明细.csv",
        "source_key": "tmall_wendajia",
        "source_type": "qa",
        "display_name": "问大家（天猫）",
    },
]


def _severity(emotion: str) -> int:
    """情感严重度排序：negative=0 < neutral=1 < positive=2（越小越优先保留）"""
    return {"negative": 0, "neutral": 1, "positive": 2}.get(emotion, 1)


async def load():
    batch_id = f"batch-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    eshop_pg_client_manager.init()
    grand_total = 0
    grand_kept = 0

    async with eshop_pg_client_manager.session_factory() as session:
        for src in SOURCES:
            reader = CsvVoiceReader(
                DESIGN_DIR / src["file"],
                source_key=src["source_key"],
                source_type=src["source_type"],
                display_name=src["display_name"],
            )
            # 同源先清旧批次（幂等重导）
            old_count = (await session.execute(
                select(func.count()).select_from(VoiceORM).where(VoiceORM.source_key == src["source_key"])
            )).scalar() or 0
            if old_count:
                await session.execute(delete(VoiceORM).where(VoiceORM.source_key == src["source_key"]))
                await session.execute(delete(SourceORM).where(SourceORM.source_key == src["source_key"]))

            session.add(SourceORM(
                source_key=src["source_key"],
                source_type=src["source_type"],
                display_name=src["display_name"],
                batch_id=batch_id,
                file_name=src["file"],
                row_count=reader.row_count,
                status="imported",
            ))

            seen: dict[str, dict] = {}
            for raw in reader.read(batch_id):
                if not raw.content:
                    continue
                cl = clean_content(raw.content)
                key = dedup_key(raw.content)
                emotion_final = cl.emotion_rule
                record = {
                    "external_id": raw.external_id,
                    "source_key": raw.source_key,
                    "batch_id": batch_id,
                    "channel": raw.channel,
                    "emotion_raw": raw.emotion_raw,
                    "emotion_rule": cl.emotion_rule,
                    "emotion_llm": None,
                    "emotion_final": emotion_final,  # M0 先取规则；M1 二次打标更新
                    "is_complaint": emotion_final == "negative",  # 与最终情感一致
                    "voice_type": raw.voice_type,
                    "voice_date": raw.voice_date,
                    "content": raw.content,
                    "content_clean": cl.content_clean,
                    "sentences": cl.sentences,
                    "shop_name": raw.shop_name,
                    "product_id": raw.product_id,
                    "product_title": raw.product_title,
                    "product_url": raw.product_url,
                    "dedup_key": key,
                    "raw_json": raw.raw_json,
                }
                best = seen.get(key)
                if best is None or _severity(record["emotion_final"]) < _severity(best["emotion_final"]):
                    seen[key] = record

            rows = list(seen.values())
            session.add_all([VoiceORM(**r) for r in rows])
            log.info("源 %s: 原始 %d → 去重后 %d", src["source_key"], reader.row_count, len(rows))
            grand_total += reader.row_count
            grand_kept += len(rows)

        await session.commit()

        # 汇总
        voices = (await session.execute(select(VoiceORM))).scalars().all()
        neg = sum(1 for v in voices if v.emotion_final == "negative")
        neu = sum(1 for v in voices if v.emotion_final == "neutral")
        pos = sum(1 for v in voices if v.emotion_final == "positive")
        complaint = sum(1 for v in voices if v.is_complaint)
        dup_count = grand_total - len(voices)
        log.info("batch=%s voices=%d (raw=%d, dedup=%d)", batch_id, len(voices), grand_total, dup_count)
        log.info("emotion: neg %d / neu %d / pos %d ; rule_complaint %d", neg, neu, pos, complaint)

    await eshop_pg_client_manager.close()


if __name__ == "__main__":
    asyncio.run(load())
