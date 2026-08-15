"""Embedding 客户端（本地 bge-small-zh-v1.5 / API 兜底）"""

import asyncio

from app.conf.app_config import EmbeddingConfig, app_config

_QUERY_INSTRUCTION = "为这个句子生成表示以用于检索相关文章："


class _LocalEmbeddings:
    """sentence-transformers 本地模型（asyncio.to_thread 包成 async）"""

    def __init__(self, model_name: str):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model_name)

    def embed(self, texts: list[str]) -> list[list[float]]:
        vecs = self.model.encode(texts, normalize_embeddings=True)
        return [v.tolist() for v in vecs]


class EmbeddingClient:
    """Embedding 封装：文档不加指令前缀，query 检索加 BGE 检索前缀"""

    def __init__(self, config: EmbeddingConfig):
        self.config = config
        self._local: _LocalEmbeddings | None = None

    def ensure(self):
        if self.config.provider == "local" and self._local is None:
            self._local = _LocalEmbeddings(self.config.model)
        elif self.config.provider == "local":
            return

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        self.ensure()
        return await asyncio.to_thread(self._local.embed, texts)

    async def aembed_query(self, text: str) -> list[float]:
        self.ensure()
        vs = await asyncio.to_thread(self._local.embed, [f"{_QUERY_INSTRUCTION}{text}"])
        return vs[0]


embedding_client = EmbeddingClient(app_config.embedding)
