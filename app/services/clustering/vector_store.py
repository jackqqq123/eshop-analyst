"""向量检索抽象（VectorStore）：把聚类管线的向量检索层与具体引擎解耦

真实技术选型：唯一实现的引擎是 **Qdrant**（同款 Rust 向量引擎，含 server / embedded 两模式），
不引入 numpy/内存组装式「降级后端」。抽象的意义：
- 让语义去重 / 代表原声召回 / 向量落库统一依赖一个接口，便于 CLI/部署形态切换（embedded 本地零服务 ↔ server）
- 为将来按 B16 规模化（增量聚类、运行时语义搜索）或换引擎留一个干净接缝

用法：
    from app.services.clustering.vector_store import get_vector_store
    store = get_vector_store()      # 单例，绑定 qdrant_client_manager（配置决定 embedded|server）
    store.init()
    await store.ensure_collection("eshop_voice")
    await store.upsert_points(collection, ids, emb, payloads)
    hits = await store.search(collection, query_vec, limit=20, score_threshold=0.85)
    await store.close()
"""

from abc import ABC, abstractmethod

from app.core.log import get_logger

log = get_logger("vector_store")


class VectorStore(ABC):
    """向量检索接口：集合管理 + 批量写入 + 近邻检索 + 全量拉取"""

    @abstractmethod
    def init(self):
        """初始化引擎连接（server 连实例 / embedded 起内嵌引擎）"""
        ...

    @abstractmethod
    async def ensure_collection(self, collection: str):
        """集合不存在则创建（余弦 512 维）"""
        ...

    @abstractmethod
    async def upsert_points(self, collection: str, ids, embeddings, payloads, batch_size: int = 20):
        """批量写入向量 + 载荷"""
        ...

    @abstractmethod
    async def search(self, collection: str, embedding, limit: int = 20,
                     score_threshold: float | None = None) -> list[tuple]:
        """近邻检索，返回 [(point_id, score, payload)]"""
        ...

    @abstractmethod
    async def scroll_all(self, collection: str, limit: int = 1000) -> list[tuple]:
        """全量拉取集合向量，返回 [(point_id, vector, payload)]"""
        ...

    @abstractmethod
    async def close(self):
        """释放连接（server 断开 / embedded 收尾）"""
        ...


class QdrantVectorStore(VectorStore):
    """Qdrant 实现：包装 app.clients.qdrant_client.qdrant_client_manager

    - 模式由 app_config.qdrant.mode 决定：server（连 Qdrant server，生产/部署）| embedded（内嵌引擎，本地零服务）
    - 所有检索能力（语义去重近邻、代表原声召回）都走真实 Qdrant 引擎，不回落 numpy 降级。
    """

    def __init__(self, manager):
        # manager: app.clients.qdrant_client.QdrantClientManager（单例 qdrant_client_manager）
        self._m = manager

    # ---- 生命周期 ----
    def init(self):
        self._m.init()
        log.info("VectorStore → Qdrant(mode=%s, host=%s:%s)", self._m.config.mode,
                 self._m.config.host, self._m.config.port)

    async def close(self):
        await self._m.close()

    # ---- 集合 ----
    async def ensure_collection(self, collection: str):
        await self._m.ensure_collection(collection)

    # ---- 写入 ----
    async def upsert_points(self, collection: str, ids, embeddings, payloads, batch_size: int = 20):
        await self._m.upsert_points(collection, ids, embeddings, payloads, batch_size=batch_size)

    # ---- 检索 ----
    async def search(self, collection: str, embedding, limit: int = 20,
                     score_threshold: float | None = None) -> list[tuple]:
        return await self._m.search(collection, embedding, limit=limit, score_threshold=score_threshold)

    async def scroll_all(self, collection: str, limit: int = 1000) -> list[tuple]:
        return await self._m.scroll_all(collection, limit=limit)


_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    """返回向量检索单例（惰性创建；绑定 qdrant_client_manager，模式由配置决定）"""
    global _store
    if _store is None:
        from app.clients.qdrant_client import qdrant_client_manager

        _store = QdrantVectorStore(qdrant_client_manager)
    return _store