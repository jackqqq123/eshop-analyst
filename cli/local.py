"""CLI 本地部署：一条命令把 M0→M1→M2→M4 分析管线在本地跑通（无需 Docker / 无独立服务）

向量引擎策略（真实技术选型，不引入降级后端）：
- 默认 **嵌入式 Qdrant**（QDRANT_MODE=embedded，进程内起同款 Rust 引擎，零服务依赖）
- `--backend server` 切到既定 Qdrant server（本机/远程 127.0.0.1 或 QDRANT_HOST 指向）
- 语义去重 / 代表原声召回 / 向量落库全部走 VectorStore → Qdrant 引擎，不退回 numpy 组装方案

用法（项目根执行）：
    .venv/Scripts/python -m cli.local run                        # 全量：init→load→cluster→opp→sugg→demo
    .venv/Scripts/python -m cli.local run --skip-load            # 跳过数据接入（数据已导入过）
    .venv/Scripts/python -m cli.local run --skip-llm-retag       # 跳过慢的情感 LLM 二次打标（用库内标签）
    .venv/Scripts/python -m cli.local cluster[|init|load|opportunities|suggestions|demo]   # 单节点
    .venv/Scripts/python -m cli.local status                     # 数据/主题/建议统计
    .venv/Scripts/python -m cli.local topics                     # 打印主题 Top10
    .venv/Scripts/python -m cli.local --backend server run       # 复用已部署 Qdrant server
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def _set_backend(backend: str) -> None:
    """按 --backend 设定 Qdrant 模式：默认 embedded（本地零服务）；server 显式切到既定实例"""
    if backend == "server":
        os.environ["QDRANT_MODE"] = "server"
    else:
        os.environ.setdefault("QDRANT_MODE", "embedded")


# ---------- 子命令 ----------

async def cmd_init(_a):
    from scripts import init_db
    await init_db.main()


async def cmd_load(_a):
    from scripts import load_voice_data
    await load_voice_data.load()


async def cmd_cluster(a):
    from scripts.run_clustering import run
    await run(use_llm_retag=not a.skip_llm_retag)


async def cmd_opportunities(_a):
    from scripts import run_opportunities
    await run_opportunities.run()


async def cmd_suggestions(a):
    from scripts import run_suggestions
    await run_suggestions.run(a.limit)


async def cmd_demo(_a):
    from scripts import demo_seed
    await demo_seed.run()


async def cmd_run(a):
    """M0→M1→M2→M4→闭环：init → load(可跳过) → cluster → opportunities → suggestions → demo"""
    from scripts import init_db

    await init_db.main()
    if not a.skip_load:
        from scripts import load_voice_data
        await load_voice_data.load()
    from scripts.run_clustering import run as run_cluster

    await run_cluster(use_llm_retag=not a.skip_llm_retag)

    from scripts import run_opportunities
    await run_opportunities.run()
    from scripts import run_suggestions
    await run_suggestions.run(a.limit)
    from scripts import demo_seed
    await demo_seed.run()
    print("\n[cli.local] 全链路完成。")


async def cmd_status(_a):
    from sqlalchemy import func, select

    from app.clients.pg_client import eshop_pg_client_manager
    from app.models import OpportunityORM, SuggestionORM, TopicMembershipORM, TopicORM, VoiceORM

    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.session_factory() as s:
        voices = (await s.execute(select(func.count()).select_from(VoiceORM))).scalar() or 0
        dups = (await s.execute(select(func.count()).select_from(VoiceORM)
                                .where(VoiceORM.is_duplicate.is_(True)))).scalar() or 0
        topics = (await s.execute(select(func.count()).select_from(TopicORM))).scalar() or 0
        reps = (await s.execute(select(func.count()).select_from(TopicMembershipORM)
                                .where(TopicMembershipORM.is_representative.is_(True)))).scalar() or 0
        opps = (await s.execute(select(func.count()).select_from(OpportunityORM))).scalar() or 0
        suggs = (await s.execute(select(func.count()).select_from(SuggestionORM))).scalar() or 0
    await eshop_pg_client_manager.close()
    print(f"voices={voices}  is_duplicate={dups}  topics={topics}  representatives={reps}  "
          f"opportunities={opps}  suggestions={suggs}")


async def cmd_topics(_a):
    from sqlalchemy import select

    from app.clients.pg_client import eshop_pg_client_manager
    from app.models import TopicORM

    eshop_pg_client_manager.init()
    async with eshop_pg_client_manager.session_factory() as s:
        rows = (await s.execute(select(TopicORM).order_by(TopicORM.voice_count.desc()).limit(10))).scalars().all()
        for t in rows:
            print(f"  [{t.taxonomy_category}] {t.name}  {t.voice_count}条/{t.share_pct}%  "
                  f"严重度{t.severity_llm} 关键词: {'/'.join((k.get('word') if isinstance(k, dict) else k) for k in (t.keywords or [])[:4])}")
    await eshop_pg_client_manager.close()


# ---------- 解析与分发 ----------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="python -m cli.local",
        description="eshop-analyst CLI 本地部署：默认嵌入式 Qdrant 向量引擎，零服务跑通全链路",
    )
    p.add_argument("--backend", choices=["embedded", "server"], default="embedded",
                   help="向量引擎模式：embedded(默认,进程内 Qdrant 引擎) | server(连已部署 Qdrant)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="建库建表（幂等）")
    sub.add_parser("load", help="导入原声 CSV（需要 design/ 下源文件）")
    pc = sub.add_parser("cluster", help="聚类：嵌入→语义去重→UMAP→HDBSCAN→代表原声→写库")
    pc.add_argument("--skip-llm-retag", action="store_true", help="跳过 LLM 情感二次打标（用库内已有标签）")
    sub.add_parser("opportunities", help="机会评分")
    ps = sub.add_parser("suggestions", help="LLM 改进建议")
    ps.add_argument("--limit", type=int, default=10)
    sub.add_parser("demo", help="闭环演示数据（幂等）")
    pr = sub.add_parser("run", help="全链路：init→load→cluster→opportunities→suggestions→demo")
    pr.add_argument("--skip-load", action="store_true", help="跳过数据接入（数据已导入过）")
    pr.add_argument("--skip-llm-retag", action="store_true")
    pr.add_argument("--limit", type=int, default=10)
    sub.add_parser("status", help="数据/主题/建议统计")
    sub.add_parser("topics", help="主题 Top10")
    return p


_HANDLERS = {
    "init": cmd_init,
    "load": cmd_load,
    "cluster": cmd_cluster,
    "opportunities": cmd_opportunities,
    "suggestions": cmd_suggestions,
    "demo": cmd_demo,
    "run": cmd_run,
    "status": cmd_status,
    "topics": cmd_topics,
}


def main():
    args = build_parser().parse_args()
    _set_backend(args.backend)
    from app.conf.app_config import app_config

    print(f"[cli.local] backend={args.backend} | dbt={app_config.db_eshop.type} | "
          f"qdrant_mode={app_config.qdrant.mode}")
    asyncio.run(_HANDLERS[args.cmd](args))


if __name__ == "__main__":
    main()