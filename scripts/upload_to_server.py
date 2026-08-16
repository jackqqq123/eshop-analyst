"""SFTP 上传 eshop-analyst 到服务器 /srv/eshop（paramiko，密码走环境变量）

用法（在项目根执行）：
    SSH_PASSWORD=<password> .venv/Scripts/python scripts/upload_to_server.py

上传内容：
- /srv/eshop/app/  ← app/ conf/ prompts/ cli/ scripts/ requirements*.txt Dockerfile .dockerignore
- /srv/eshop/app/.env  ← 服务器专用 .env（从本地 .env 提取 LLM_API_KEY）
- /srv/eshop/data/eshop.db（本地已构建好的 sqlite 全量数据）
- /srv/eshop/data/raw/*.csv
- /srv/eshop/docker-compose.yml
- /srv/eshop/.env（compose 变量插值用：LLM_API_KEY）

排除：.venv / .git / frontend / design / docs / plans / deploy / data/embeddings / data/clusters / data/exports / 日志
"""

import os
import sys
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[1]
HOST = "8.138.242.82"
USER = "root"
PASSWORD = os.environ.get("SSH_PASSWORD", "")

APP_DST = "/srv/eshop/app"
DATA_DST = "/srv/eshop/data"

# (本地相对路径, 服务器目标目录)
# 每个顶层目录映射到 /srv/eshop/app/<同名子目录>，Docker COPY . . 后即 /app/<子目录>
FILES = [
    ("app", f"{APP_DST}/app"),
    ("conf", f"{APP_DST}/conf"),       # app_config.yaml + prompts/ + llm/oa_settings.json
    ("cli", f"{APP_DST}/cli"),
    ("scripts", f"{APP_DST}/scripts"),
    ("requirements.txt", APP_DST),
    ("requirements-server.txt", APP_DST),
    ("deploy/Dockerfile", APP_DST),
    ("deploy/.dockerignore", APP_DST),
    ("deploy/docker-compose.yml", "/srv/eshop"),
    ("deploy/README.md", "/srv/eshop"),
    ("data/eshop.db", DATA_DST),
    ("data/raw", f"{DATA_DST}/raw"),
]

EXCLUDE_DIRS = {
    ".venv", ".git", ".git.backup-secret-cleanup", ".claude", "__pycache__",
    "node_modules", "dist", "frontend", "design", "docs", "plans", "deploy",
    "embeddings", "clusters", "exports", ".impeccable",
}
EXCLUDE_SUFFIXES = (".pyc", ".log", ".db-journal", ".db-wal", ".db-shm")


def _should_skip(rel: Path) -> bool:
    for part in rel.parts:
        if part in EXCLUDE_DIRS:
            return True
    if rel.suffix in EXCLUDE_SUFFIXES:
        return True
    return False


def _mkdirs(sftp, path: str):
    parts = path.split("/")
    cur = ""
    for p in parts:
        cur = f"{cur}/{p}"
        try:
            sftp.stat(cur)
        except FileNotFoundError:
            sftp.mkdir(cur)


def upload_dir(sftp, local: Path, remote_root: str):
    _mkdirs(sftp, remote_root)  # 顶层目标目录先建（首文件可能是顶层文件，排序早于子目录）
    count = 0
    for f in sorted(local.rglob("*")):
        rel = f.relative_to(local)
        if _should_skip(rel):
            continue
        rpath = f"{remote_root}/{rel.as_posix()}"
        if f.is_dir():
            _mkdirs(sftp, rpath)
            continue
        sftp.put(str(f), rpath)
        count += 1
        if count % 50 == 0:
            print(f"  ... {count} files")
    return count


def main():
    if not PASSWORD:
        raise RuntimeError("未设置 SSH_PASSWORD 环境变量（勿在代码中写明文密码）")
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, username=USER, password=PASSWORD, timeout=15)
    sftp = c.open_sftp()
    _mkdirs(sftp, APP_DST)
    _mkdirs(sftp, DATA_DST)
    _mkdirs(sftp, f"{DATA_DST}/raw")
    _mkdirs(sftp, "/srv/eshop/backups")

    for local_rel, dst in FILES:
        src = ROOT / local_rel
        if src.is_dir():
            print(f"[dir ] {local_rel} -> {dst}")
            n = upload_dir(sftp, src, dst)
            print(f"       {n} files")
        else:
            if not src.exists():
                print(f"[skip] {local_rel} 不存在")
                continue
            print(f"[file] {local_rel} -> {dst}")
            sftp.put(str(src), f"{dst}/{src.name}")

    # --- 服务器专用 .env（提取本地 .env 的 LLM_API_KEY）---
    local_env = ROOT / ".env"
    llm_key = ""
    if local_env.exists():
        for line in local_env.read_text(encoding="utf-8").splitlines():
            if line.startswith("LLM_API_KEY="):
                llm_key = line.split("=", 1)[1].strip()
    if llm_key:
        env_content = f"LLM_API_KEY={llm_key}\n"
        # /srv/eshop/.env（compose 变量插值）
        with sftp.file("/srv/eshop/.env", "w") as f:
            f.write(env_content)
        # /srv/eshop/app/.env（容器内 load_dotenv 读取）
        with sftp.file(f"{APP_DST}/.env", "w") as f:
            f.write(env_content)
        print("[env ] 已写入 /srv/eshop/.env + /srv/eshop/app/.env（LLM_API_KEY）")
    else:
        print("[warn] 本地 .env 无 LLM_API_KEY，服务器 .env 未生成！")
    sftp.close()
    c.close()
    print("上传完成。")


if __name__ == "__main__":
    main()
