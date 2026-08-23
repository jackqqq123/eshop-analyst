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

# 管线会触达 LLM 的命令（其余 init/load/opportunities/demo/status/topics 不触达，不提示）
_LLM_COMMANDS = {"run", "cluster", "suggestions"}


def _prompt_llm_setup() -> None:
    """首次运行引导：未配 Key 且未跳过时，交互式询问是否立即配置 LLM API Key。

    - 已有 Key / 已标记跳过 → 静默（每台机器只问一次，标记落本机 conf/llm_settings.json）
    - 非交互终端（管道/CI）→ 静默跳过，不写标记，维持现有受限模式报错、不挂起
    - 保存或跳过 → 都落 onboarded 标记；保存时 Key 写根 .env 并同步进当前进程，后续 LLM 步骤立即可用
    """
    from app.clients.llm_client import (
        load_runtime_llm,
        mark_onboarded,
        needs_llm_setup,
        save_env_llm_key,
    )

    if not needs_llm_setup() or not sys.stdin.isatty():
        return
    cfg = load_runtime_llm()
    print("[llm-setup] 首次运行：检测到尚未配置 LLM API Key。")
    print(f"           当前默认 Provider={cfg.provider} Model={cfg.model_name} "
          f"Base URL={cfg.base_url}")
    print("           LLM 负责：主题命名 / 情感打标 / 改进建议生成 / AI 副驾 / 周报叙述。")
    print("           跳过则进入受限模式：这些功能在真正调用时会提示「未配置」，")
    print("           之后可随时在网页「设置」页或编辑 .env 的 LLM_API_KEY 补上。")
    try:
        resp = input("立即配置 LLM API Key？[y/N] ").strip().lower()
    except EOFError:
        return  # 非交互 EOF：不写标记，下次交互运行仍会问
    if resp in ("y", "yes"):
        try:
            key = input("请输入 API Key: ").strip()
        except EOFError:
            key = ""
        if key:
            if not save_env_llm_key(key):
                print("[llm-setup] 未找到根 .env：Key 仅本次进程生效，重启后需重新填写。")
        else:
            print("[llm-setup] 未填写 Key，进入受限模式。")
    else:
        print("[llm-setup] 已选择受限模式（未配置 LLM API Key）。")
    mark_onboarded()
    print("[llm-setup] 引导完成：如后续需要补配，请在网页「设置」页填写或编辑 .env 的 LLM_API_KEY。")


def main():
    args = build_parser().parse_args()
    _set_backend(args.backend)
    # 首次运行引导：必须在 asyncio.run 之前（事件循环内 input() 会阻塞）
    if args.cmd in _LLM_COMMANDS:
        _prompt_llm_setup()
    from app.conf.app_config import app_config

    print(f"[cli.local] backend={args.backend} | dbt={app_config.db_eshop.type} | "
          f"qdrant_mode={app_config.qdrant.mode}")
    asyncio.run(_HANDLERS[args.cmd](args))


if __name__ == "__main__":
    main()