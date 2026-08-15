"""V2-M1 店铺归并回填：对现有 voices 按 shop_name 归并写 store_id（幂等）

用法：.venv/Scripts/python -m scripts.merge_stores
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import VoiceORM
from app.services.store_merge import resolve_store


async def main():
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.session_factory() as session:
        voices = (await session.execute(select(VoiceORM))).scalars().all()
        updated = 0
        skipped = 0
        for v in voices:
            if not v.shop_name:
                skipped += 1
                continue
            if v.store_id:
                skipped += 1
                continue
            store = await resolve_store(session, v.shop_name, platform="tmall", source="backfill_v2_m1")
            if store:
                v.store_id = store.store_id
                updated += 1
        await session.commit()

        from app.models import StoreORM, StoreAliasORM
        stores = (await session.execute(select(StoreORM))).scalars().all()
        aliases = (await session.execute(select(StoreAliasORM))).scalars().all()
        print(f"[merge_stores] voices 更新 {updated}，跳过 {skipped}")
        print(f"[merge_stores] stores={len(stores)} aliases={len(aliases)}")
        for s in stores:
            print(f"  store: {s.store_id} | {s.store_name} | platform={s.platform}")
    await eshop_pg_client_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
