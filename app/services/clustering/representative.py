"""代表原声选择：每簇取质心余弦最高且多样的 Top5"""

import numpy as np

from app.services.clustering.clusterer import centroid


def representative_indices(X: np.ndarray, labels: np.ndarray, cluster_id: int,
                           texts: list[str], top_k: int = 5,
                           min_len: int = 8, max_len: int = 160) -> list[tuple[int, float]]:
    """返回 [(voice_idx, score)]：该簇质心余弦最高的 top_k 条，带多样性约束（长度区间 + 去重）"""
    members = np.where(labels == cluster_id)[0]
    if len(members) == 0:
        return []
    cen = centroid(X, labels, cluster_id)
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    sims = Xn[members] @ cen
    order = np.argsort(-sims)
    picked = []
    seen_texts = set()
    for idx in order:
        v = int(members[idx])
        t = texts[v]
        if not (min_len <= len(t) <= max_len):
            continue
        if t in seen_texts:
            continue
        seen_texts.add(t)
        picked.append((v, float(sims[idx])))
        if len(picked) >= top_k:
            break
    return picked
