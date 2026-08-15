"""F11 优先级回填：对现有建议计算 priority_score/priority_basis（幂等，可重复跑）

公式与 app/services/priority.py 一致：0.3×机会分 + 0.25×趋势恶化 + 0.2×退货率
+ 0.15×好评率影响 + 0.1×可解决性 → P0/P1/P2。

用法：.venv/Scripts/python -m scripts.run_priorities
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.clients.pg_client import eshop_pg_client_manager
from app.services.priority import score_all_suggestions


async def run():
    eshop_pg_client_manager.init()
    session_factory = eshop_pg_client_manager.session_factory
    async with session_factory() as s:
        count = await score_all_suggestions(s)
    await eshop_pg_client_manager.close()
    print(f"[run_priorities] 已回填建议优先级 {count} 条")


if __name__ == "__main__":
    asyncio.run(run())
