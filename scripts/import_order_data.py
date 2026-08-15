"""V2-M1 F3 真实订单导入：data/raw/2026-07.csv + 2026-08.csv → orders（幂等，重复行自动跳过）

用法：.venv/Scripts/python -m scripts.import_order_data
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select

from app.clients.pg_client import eshop_pg_client_manager
from app.models import OrderORM
from app.services.import_service import import_orders, read_table

FILES = ["2026-07.csv", "2026-08.csv"]


async def main():
    raw_dir = Path(__file__).resolve().parents[1] / "data" / "raw"
    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.session_factory() as session:
        total = {"raw": 0, "valid": 0, "error": 0, "inserted": 0, "duplicates": 0}
        for fn in FILES:
            df = read_table((raw_dir / fn).read_bytes(), fn)
            stats = await import_orders(session, df, f"batch-{fn}", f"order_{fn}", fn)
            for k in total:
                total[k] += stats.get(k, 0)
            print(f"[import_order_data] {fn}: raw={stats['raw']} valid={stats['valid']} "
                  f"error={stats['error']} inserted={stats['inserted']} dup={stats['duplicates']}")
            if stats["errors"][:5]:
                for e in stats["errors"][:5]:
                    print("   err:", e)
        await session.commit()
        n = (await session.execute(select(func.count()).select_from(OrderORM))).scalar() or 0
        refunded = (await session.execute(
            select(func.count()).select_from(OrderORM).where(OrderORM.refund_status == "refunded")
        )).scalar() or 0
        print(f"[import_order_data] orders 总数={n} 退款成功={refunded} "
              f"退货率={round(refunded / n * 100, 2) if n else 0}%")
    await eshop_pg_client_manager.close()


if __name__ == "__main__":
    asyncio.run(main())
