"""向量化：bge-small-zh-v1.5 批量嵌入 + npy 缓存 + 向量存储（VectorStore 接口）"""

import asyncio, json
from pathlib import Path

import numpy as np

from app.clients.embedding_client import embedding_client
from app.conf.app_config import app_config
from app.core.log import get_logger
from app.services.clustering.vector_store import VectorStore, get_vector_store

log = get_logger("embedder")

DATA_DIR = Path(__file__).resolve().parents[3] / "data"


async def embed_and_store(texts: list[str], voice_ids: list[int], collection: str,
                          product_map: dict[int, str] | None = None,
                          emotion_map: dict[int, str] | None = None,
                          store: VectorStore | None = None) -> np.ndarray:
    """对原声文本批量嵌入，写入向量存储（VectorStore）+ npy 缓存。返回 (N, dim) float32 数组。"""
    store = store or get_vector_store()
    # 分批嵌入
    batch_size = 32
    all_vecs: list[np.ndarray] = []
    for i in range(0, len(texts), batch_size):
        chunk = texts[i : i + batch_size]
        vecs = await embedding_client.aembed_documents(chunk)
        all_vecs.append(np.array(vecs, dtype=np.float32))
    X = np.vstack(all_vecs)

    # 向量存储（Qdrant embedded/server）upsert
    await store.ensure_collection(collection)
    payloads = [
        {
            "voice_id": vid,
            "product_id": (product_map or {}).get(vid),
            "emotion": (emotion_map or {}).get(vid),
        }
        for vid in voice_ids
    ]
    try:
        await store.upsert_points(
            collection, voice_ids, X.tolist(), payloads, batch_size=64
        )
    except Exception as e:
        # 写库失败不阻断（语义去重/召回在缺失时由上层保证降级提示）
        log.warning("向向量库写入失败，仅保留 npy 缓存: %s", e)

    # npy 缓存
    emb_dir = DATA_DIR / "embeddings"
    emb_dir.mkdir(parents=True, exist_ok=True)
    np.save(emb_dir / "voice_emb.npy", X)
    (emb_dir / "voice_ids.json").write_text(
        json.dumps(voice_ids, ensure_ascii=False), encoding="utf-8"
    )
    log.info("已嵌入 %d 条原声 -> %s (dim=%d)", len(texts), collection, X.shape[1])
    return X
