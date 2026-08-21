"""代表原声选择：Qdrant 检索簇质心近邻的 Top5（带多样性约束）

真正技术选型（替代纯 numpy 质心余弦降级）：
- 质心向量仍用 numpy 内存计算（簇内向量均值，见 clusterer.centroid）
- 用 Qdrant search() 在该簇质心处检索最相似原声，返回（voice_idx, score）
- 仅保留该簇成员，套用原有多样性约束（长度区间 + 文本去重）取 Top5

Qdrant 不可用时回退 numpy 质心余弦（健壮性，默认走 Qdrant）。
"""

import numpy as np

from app.core.log import get_logger
from app.services.clustering.clusterer import centroid
from app.services.clustering.vector_store import VectorStore, get_vector_store

log = get_logger("representative")


def _pick_from_scores(members: np.ndarray | list, scores: dict[int, float], texts: list[str],
                      top_k: int, min_len: int, max_len: int) -> list[tuple[int, float]]:
    """按分数降序选 Top_k，带长度区间 + 文本去重多样性约束（只从有分数的成员中选）"""
    members = [int(i) for i in np.asarray(members).ravel()]
    order = sorted(members, key=lambda i: -scores[i] if i in scores else float("-inf"))
    picked: list[tuple[int, float]] = []
    seen_texts: set[str] = set()
    for idx in order:
        if idx not in scores:
            continue
        t = texts[idx]
        if not (min_len <= len(t) <= max_len):
            continue
        if t in seen_texts:
            continue
        seen_texts.add(t)
        picked.append((int(idx), float(scores[idx])))
        if len(picked) >= top_k:
            break
    return picked


def _numpy_score(X: np.ndarray, labels: np.ndarray, cluster_id: int, members: np.ndarray) -> dict[int, float]:
    """回退：簇质心余弦相似度（原实现）"""
    cen = centroid(X, labels, cluster_id)
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    return {int(i): float(Xn[i] @ cen) for i in members}


async def representative_indices(X: np.ndarray, labels: np.ndarray, cluster_id: int,
                                 texts: list[str], voice_ids: list[int], collection: str,
                                 store: VectorStore | None = None,
                                 top_k: int = 5, min_len: int = 8, max_len: int = 160) -> list[tuple[int, float]]:
    """返回 [(voice_idx, score)]：该簇代表原声（向量库近邻，Qdrant 引擎 + 多样性约束）"""
    store = store or get_vector_store()
    members = np.where(labels == cluster_id)[0]
    if len(members) == 0:
        return []
    member_set = set(int(i) for i in members)
    id_to_idx = {int(vid): i for i, vid in enumerate(voice_ids)}
    cen = centroid(X, labels, cluster_id)

    picked: list[tuple[int, float]] = []
    used = False
    try:
        hits = await store.search(collection, cen.tolist(), limit=max(top_k * 8, 40))
        scores: dict[int, float] = {}
        for pid, score, _payload in hits:
            idx = id_to_idx.get(int(pid))
            if idx is not None and idx in member_set:
                scores[idx] = float(score)
        if scores:
            used = True
            picked = _pick_from_scores(list(members), scores, texts, top_k, min_len, max_len)
    except Exception as e:
        log.warning("Qdrant 代表原声召回失败，回退 numpy 质心余弦: %s", e)

    if not used or len(picked) < top_k:
        # 不足（或 Qdrant 不可用）：用 numpy 质心余弦补足
        nap_scores = _numpy_score(X, labels, cluster_id, members)
        picked_rest = _pick_from_scores(list(members), nap_scores, texts, top_k, min_len, max_len)
        picked_ids = {p[0] for p in picked}
        for idx, score in picked_rest:
            if idx not in picked_ids:
                picked.append((idx, score))
            if len(picked) >= top_k:
                break
    return picked[:top_k]