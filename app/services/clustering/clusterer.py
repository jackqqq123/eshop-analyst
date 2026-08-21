"""HDBSCAN 聚类封装：参数扫描 + 噪声回捞

自研简化 BERTopic：bge 向量 → sklearn HDBSCAN → 噪声回捞 → c-TF-IDF 主题词 → LLM 命名。
"""

from dataclasses import dataclass

import numpy as np
from sklearn.cluster import HDBSCAN
from sklearn.metrics import silhouette_score


@dataclass
class ClusterResult:
    labels: np.ndarray          # (N,) 每点簇标签，-1=噪声
    rematch_labels: np.ndarray  # 噪声回捞后的标签（-1 仍为未归类）
    silhouette: float
    noise_ratio: float
    n_clusters: int
    params: dict


class Clusterer:
    """HDBSCAN 聚类器（metric 可配：直接 512 维用 cosine，UMAP 降维后用 euclidean）"""

    def __init__(self, min_cluster_size=12, min_samples=5, epsilon=0.15, metric="euclidean"):
        self.min_cluster_size = min_cluster_size
        self.min_samples = min_samples
        self.epsilon = epsilon
        self.metric = metric

    def fit(self, X: np.ndarray) -> np.ndarray:
        model = HDBSCAN(
            metric=self.metric,
            min_cluster_size=self.min_cluster_size,
            min_samples=self.min_samples,
            cluster_selection_method="eom",
            cluster_selection_epsilon=self.epsilon,
        ).fit(X)
        return model.labels_

    @staticmethod
    def evaluate(X: np.ndarray, labels: np.ndarray, metric: str = "euclidean") -> tuple[float, float, int]:
        non_noise = labels >= 0
        sil = 0.0
        if non_noise.sum() > 1 and len(set(labels[non_noise])) > 1:
            try:
                sil = silhouette_score(X[non_noise], labels[non_noise], metric=metric)
            except Exception:
                sil = 0.0
        noise_ratio = float((labels == -1).mean())
        n_clusters = int(len(set(labels[labels >= 0])))
        return sil, noise_ratio, n_clusters

    def sweep(self, X: np.ndarray, grid=None,
              min_clusters=8, max_clusters=25, max_noise_ratio=0.4) -> tuple[dict, ClusterResult]:
        """参数扫描，选 轮廓系数 - 0.3*噪声率 最优，且簇数/噪声率约束内"""
        grid = grid or {
            "min_cluster_size": [8, 12, 18],
            "min_samples": [3, 5, 8],
        }
        best_score = -1
        best = None
        for mcs in grid["min_cluster_size"]:
            for ms in grid["min_samples"]:
                if ms >= mcs:
                    continue
                self.min_cluster_size = mcs
                self.min_samples = ms
                labels = self.fit(X)
                sil, noise, n_clu = self.evaluate(X, labels, metric=self.metric)
                if n_clu < min_clusters or n_clu > max_clusters or noise > max_noise_ratio:
                    continue
                score = sil - 0.3 * noise
                if score > best_score:
                    best_score = score
                    best = (labels, sil, noise, n_clu, {"min_cluster_size": mcs, "min_samples": ms})
        if best is None:
            # 无参数达标则回退默认
            self.min_cluster_size = 12
            self.min_samples = 5
            labels = self.fit(X)
            sil, noise, n_clu = self.evaluate(X, labels, metric=self.metric)
            best = (labels, sil, noise, n_clu, {"min_cluster_size": 12, "min_samples": 5})
        labels, sil, noise, n_clu, params = best
        self.min_cluster_size = params["min_cluster_size"]
        self.min_samples = params["min_samples"]
        return params, ClusterResult(
            labels=labels,
            rematch_labels=labels.copy(),
            silhouette=sil,
            noise_ratio=noise,
            n_clusters=n_clu,
            params=params,
        )

    def rematch_noise(self, X: np.ndarray, labels: np.ndarray,
                      threshold: float = 0.55) -> tuple[np.ndarray, int]:
        """噪声点回捞：与簇质心（向量均值）余弦 ≥ threshold 则归簇"""
        Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
        new_labels = labels.copy()
        n_rematched = 0
        cluster_ids = sorted(set(int(l) for l in labels if l >= 0))
        if not cluster_ids:
            return new_labels, 0
        centroids = {}
        for c in cluster_ids:
            members = Xn[labels == c]
            centroids[c] = members.mean(axis=0)
        noise_idx = np.where(labels == -1)[0]
        for i in noise_idx:
            sims = {c: float(Xn[i] @ centroids[c]) for c in cluster_ids}
            best_c = max(sims, key=sims.get)
            if sims[best_c] >= threshold:
                new_labels[i] = best_c
                n_rematched += 1
        return new_labels, n_rematched


def centroid(X: np.ndarray, labels: np.ndarray, cluster_id: int) -> np.ndarray:
    """某簇的向量质心（L2 归一）"""
    members = X[labels == cluster_id]
    c = members.mean(axis=0)
    return c / (np.linalg.norm(c) + 1e-9)
