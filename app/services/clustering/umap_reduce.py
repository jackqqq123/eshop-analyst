"""UMAP 降维：聚类前把 bge 512 维向量降到低维，语义近邻更稳定

真正技术选型（替代「直接对 512 维 HDBSCAN」降级）：
- UMAP 以 cosine 度量对高维 h-bge 向量降维（n_components 默认 8），产出低维坐标
- HDBSCAN 跑在低维坐标上（Euclidean 合适），语义近邻/代表原声仍在原始高维空间检索
"""

import numpy as np

from app.conf.app_config import app_config
from app.core.log import get_logger

log = get_logger("umap_reduce")


def reduce_(X: np.ndarray) -> np.ndarray:
    """对高维向量 X (N, dim) 做 UMAP 降维，返回 (N, n_components) float32"""
    import umap

    cfg = app_config.umap
    n = X.shape[0]
    n_components = min(cfg.n_components, max(2, n - 1))  # 样本太少时降维目标不能超样本数
    reducer = umap.UMAP(
        n_components=n_components,
        n_neighbors=min(cfg.n_neighbors, max(2, n - 1)),
        min_dist=cfg.min_dist,
        metric=cfg.metric,
        random_state=cfg.random_state,
        n_jobs=1,
    )
    X_low = reducer.fit_transform(X)
    log.info("UMAP 降维: %d→%d 维（metric=%s, n_neighbors=%d, min_dist=%s, random_state=%d）",
             X.shape[1], n_components, cfg.metric, cfg.n_neighbors, cfg.min_dist, cfg.random_state)
    return np.asarray(X_low, dtype=np.float32)