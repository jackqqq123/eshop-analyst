"""Qdrant 客户端（AsyncQdrantClient + query_points 新 API）"""

from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models as qm

from app.conf.app_config import QdrantConfig, app_config


class QdrantClientManager:
    def __init__(self, config: QdrantConfig):
        self.config = config
        self.client: AsyncQdrantClient | None = None

    def init(self):
        if self.config.mode == "embedded":
            # 内嵌 Qdrant 引擎（同款 Rust 向量引擎，无独立 server）：本地回归/单机用
            self.client = AsyncQdrantClient(
                path=self.config.path or ":memory:", timeout=30
            )
        else:
            self.client = AsyncQdrantClient(
                host=self.config.host, port=self.config.port, timeout=30
            )

    async def close(self):
        if self.client:
            await self.client.close()

    async def ensure_collection(self, collection: str):
        if not await self.client.collection_exists(collection):
            await self.client.create_collection(
                collection_name=collection,
                vectors_config=qm.VectorParams(
                    size=self.config.embedding_size, distance=qm.Distance.COSINE
                ),
            )

    async def upsert_points(self, collection: str, ids, embeddings, payloads, batch_size=20):
        points = [
            qm.PointStruct(id=int(i), vector=emb, payload=pl)
            for i, emb, pl in zip(ids, embeddings, payloads)
        ]
        for k in range(0, len(points), batch_size):
            await self.client.upsert(
                collection_name=collection, points=points[k : k + batch_size]
            )

    async def search(self, collection: str, embedding, limit=20, score_threshold=None):
        kw = dict(collection_name=collection, query=embedding, limit=limit)
        if score_threshold is not None:
            kw["score_threshold"] = score_threshold
        res = await self.client.query_points(**kw)
        return [(p.id, p.score, p.payload) for p in res.points]

    async def scroll_all(self, collection: str, limit=1000):
        """全量拉取某 collection 的点（聚类时读全量向量）"""
        pts, _ = await self.client.scroll(collection_name=collection, limit=limit)
        return [(p.id, p.vector, p.payload) for p in pts]


qdrant_client_manager = QdrantClientManager(app_config.qdrant)
