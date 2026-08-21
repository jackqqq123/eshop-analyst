"""eshop-analyst 主配置

定义 conf/app_config.yaml 在程序中的结构化配置对象。项目启动后一次性完成
配置文件加载和类型化转换，其他模块导入 app_config 即可按属性读取配置。

敏感项（API Key）经 ${oc.env:...} 从根 .env 注入，不落盘明文到 YAML。
"""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from omegaconf import OmegaConf

# 本地 Embedding 模型加载前必须禁用 HF xet 并走镜像，否则会 hang。
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")


@dataclass
class DBConfig:
    """数仓库连接配置（type=postgres / sqlite）

    - postgres：使用 host/port/user/password/database，走 asyncpg
    - sqlite：使用 path（默认 data/eshop.db），host 等字段忽略
    """

    type: str = "sqlite"
    host: str = "127.0.0.1"
    port: int = 5432
    user: str = "postgres"
    password: str | None = ""
    database: str = "eshop"
    path: str = "data/eshop.db"


@dataclass
class QdrantConfig:
    """Qdrant 连接与向量维度配置

    - mode=server（默认）：连 Qdrant server（host/port）
    - mode=embedded：使用内嵌 Qdrant 引擎（path，无独立 server，供本地回归/单机）
    """

    host: str
    port: int
    embedding_size: int
    collection_voice: str
    enabled: bool = True
    mode: str = "server"
    path: str = "data/qdrant_embedded"


@dataclass
class EmbeddingConfig:
    """Embedding 服务配置：provider=local / api"""

    provider: str
    base_url: str
    model: str
    api_key: str


@dataclass
class ESConfig:
    """Elasticsearch 配置"""

    host: str
    port: int
    index_name: str


@dataclass
class LLMConfig:
    """大模型调用配置（OpenAI 兼容，运行期可由设置界面覆盖）"""

    provider: str
    model_name: str
    api_key: str
    base_url: str


@dataclass
class ClusterConfig:
    """HDBSCAN 聚类引擎参数"""

    min_cluster_size: int
    min_samples: int
    cluster_selection_epsilon: float
    rematch_threshold: float
    dedup_threshold: float
    min_clusters: int
    max_clusters: int
    max_noise_ratio: float


@dataclass
class UMAPConfig:
    """UMAP 降维参数（聚类前把 bge 512 维降到低维）"""

    n_components: int
    n_neighbors: int
    min_dist: float
    metric: str
    random_state: int


@dataclass
class ConsoleConfig:
    enable: bool
    level: str


@dataclass
class LoggingConfig:
    console: ConsoleConfig


@dataclass
class AppConfig:
    """项目级总配置入口"""

    logging: LoggingConfig
    db_eshop: DBConfig
    qdrant: QdrantConfig
    embedding: EmbeddingConfig
    es: ESConfig
    llm: LLMConfig
    cluster: ClusterConfig
    umap: UMAPConfig


# 项目根目录（app/conf/app_config.py -> 项目根）
project_root = Path(__file__).parents[2]

# 先读 .env（含 GIT_REMOTE_URL、HF 镜像、LLM key 等）
load_dotenv(project_root / ".env")

config_file = project_root / "conf" / "app_config.yaml"
context = OmegaConf.load(config_file)
schema = OmegaConf.structured(AppConfig)
app_config: AppConfig = OmegaConf.to_object(OmegaConf.merge(schema, context))
