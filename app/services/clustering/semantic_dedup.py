"""Qdrant 语义去重：识别「表述不同但意思相同」的重复原声

在 MD5 精确去重（dedup_key，做为 DB 唯一完整性键）之上，用向量检索（VectorStore，Qdrant 引擎）
做语义级去重：对每条原声，在向量库中检索此前已保留的既有原声（id 更小），相似度 ≥ dedup_threshold
即视为语义重复 → 标记 is_duplicate=True + dup_of_voice_id（第一次出现者）。

保留「第一次出现」（id 最小者）；语义重复的不进入聚类，避免重复声量放大。
"""

import numpy as np

from app.core.log import get_logger
from app.services.clustering.vector_store import VectorStore, get_vector_store

log = get_logger("semantic_dedup")


async def semantic_dedup_marks(
    voice_ids: list[int],
    X: np.ndarray,
    collection: str,
    threshold: float = 0.55,
    store: VectorStore | None = None,
) -> dict[int, int]:
    """对已嵌入的 voice_ids 做向量库语义去重，返回 {voice_id: dup_of_voice_id}

    前置：所有 voice_ids 的向量已写入 `collection`（embed_and_store 已完成）。

    规则：按 voice_id 升序处理；对每条检索近邻，只在「此前已保留（id 更小且非重复）」
    中找最高相似度候选；≥ threshold 则标记为重复于该候选。id 最小者总是保留。
    """
    store = store or get_vector_store()
    marks: dict[int, int] = {}
    kept_processed: set[int] = set()
    n_dups = 0
    for vid, vec in zip(voice_ids, X):
        hits = await store.search(collection, vec.tolist(), limit=20, score_threshold=threshold)
        best_dup: int | None = None
        best_score = 0.0
        for pid, score, _payload in hits:
            pid = int(pid)
            if pid == vid or pid not in kept_processed:
                continue  # 排除自身；只与更早保留的原声比较（保留第一次出现）
            if score >= best_score:
                best_dup, best_score = pid, float(score)
        if best_dup is not None and best_score >= threshold:
            marks[vid] = best_dup
            n_dups += 1
            log.debug("语义去重: voice#%d dup of #%d (score=%.3f)", vid, best_dup, best_score)
        else:
            kept_processed.add(vid)
    log.info("向量库语义去重: %d/%d 条标记为重复（threshold=%.2f）", n_dups, len(voice_ids), threshold)
    return marks