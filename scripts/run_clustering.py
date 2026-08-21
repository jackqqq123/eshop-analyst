"""M1 聚类：情感二次打标 → 向量化 → HDBSCAN → 噪声回捞 → c-TF-IDF → LLM 命名 → 写 topics

用法：.venv/Scripts/python -m scripts.run_clustering
幂等：重新聚类会清掉旧 topics/memberships 再插。
"""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, func, select, update

from app.clients.llm_client import LLMClient
from app.clients.pg_client import eshop_pg_client_manager
from app.conf.app_config import app_config
from app.core.log import get_logger
from app.models import TopicMembershipORM, TopicORM, VoiceORM
from app.services.clustering.clusterer import Clusterer
from app.services.clustering.embedder import embed_and_store
from app.services.clustering.keywords import topic_keywords
from app.services.clustering.representative import representative_indices
from app.services.clustering.semantic_dedup import semantic_dedup_marks
from app.services.clustering.topic_namer import name_topic
from app.services.clustering.umap_reduce import reduce_ as umap_reduce
from app.services.clustering.vector_store import get_vector_store
from app.services.emotion import run_emotion_retag

log = get_logger("cluster")

COLLECTION = app_config.qdrant.collection_voice


async def run(use_llm_retag: bool = True):
    eshop_pg_client_manager.init()
    store = get_vector_store()
    if app_config.qdrant.enabled:
        store.init()
    session_factory = eshop_pg_client_manager.session_factory
    llm = LLMClient()

    # ---- 1. 情感二次打标（可选，默认跑）----
    if use_llm_retag:
        async with session_factory() as s:
            stats = await run_emotion_retag(s, llm)
            log.info("情感二次打标: %s", stats)

    # ---- 2. 取最终原声；聚类只针对投诉原声（is_complaint）----
    async with session_factory() as s:
        voices = (await s.execute(
            select(VoiceORM).order_by(VoiceORM.id)
        )).scalars().all()
        batch_id = voices[0].batch_id if voices else "batch"

    # 投诉原声是产品改进核心；中性/正向咨询类聚焦性差，不参与主题聚类
    complaint_voices = [v for v in voices if v.is_complaint]
    log.info("聚类对象: 投诉原声 %d / 全部 %d", len(complaint_voices), len(voices))

    texts = [v.content_clean or v.content or "" for v in complaint_voices]
    voice_ids = [v.id for v in complaint_voices]
    product_map = {v.id: v.product_id for v in complaint_voices}
    emotion_map = {v.id: v.emotion_final for v in complaint_voices}

    # ---- 3. 向量化 + 存储 ----
    X = await embed_and_store(texts, voice_ids, COLLECTION, product_map, emotion_map, store=store)

    # ---- 3.5. 向量库语义去重（真正技术选型：识别「表述不同但意思相同」的重复原声）----
    marks = await semantic_dedup_marks(
        voice_ids, X, COLLECTION,
        threshold=app_config.cluster.dedup_threshold, store=store,
    )
    keep_idx = [i for i, vid in enumerate(voice_ids) if vid not in marks]
    drop_idx = [i for i, vid in enumerate(voice_ids) if vid in marks]
    voices_keep = [complaint_voices[i] for i in keep_idx]
    voice_ids_keep = [voice_ids[i] for i in keep_idx]
    texts_keep = [texts[i] for i in keep_idx]
    X_keep = X[keep_idx]
    log.info("语义去重后参与聚类: %d/%d 条（剔除语义重复 %d 条）", len(voice_ids_keep), len(voice_ids), len(drop_idx))

    # ---- 4. UMAP 降维 + HDBSCAN 聚类 + 参数扫描 + 噪声回捞 ----
    X_low = umap_reduce(X_keep)
    # 投诉样本少，min_cluster_size 用更小网格；UMAP 低维空间用 Euclid（降维输入用 cosine）
    clusterer = Clusterer(
        min_cluster_size=app_config.cluster.min_cluster_size,
        min_samples=app_config.cluster.min_samples,
        epsilon=app_config.cluster.cluster_selection_epsilon,
        metric="euclidean",
    )
    grid = {
        "min_cluster_size": [6, 8, 12],
        "min_samples": [2, 3, 5],
    }
    params, result = clusterer.sweep(
        X_low,
        grid=grid,
        min_clusters=app_config.cluster.min_clusters,
        max_clusters=app_config.cluster.max_clusters,
        max_noise_ratio=app_config.cluster.max_noise_ratio,
    )
    labels, n_rematched = clusterer.rematch_noise(
        X_keep, result.labels, threshold=app_config.cluster.rematch_threshold
    )
    log.info("聚类: params=%s sil=%.3f noise=%.2f clusters=%d rematch=%d (UMAP 降维后)",
             params, result.silhouette, result.noise_ratio, result.n_clusters, n_rematched)

    # ---- 5. c-TF-IDF 主题词 + 代表原声（Qdrant 召回）+ LLM 命名 ----
    cluster_ids = sorted(set(int(l) for l in labels if l >= 0))
    docs_by_cluster: dict[int, list[str]] = {c: [] for c in cluster_ids}
    for v, lab in zip(voices_keep, labels):
        if lab >= 0:
            docs_by_cluster[int(lab)].append(v.content_clean or v.content or "")
    kw_by_cluster = topic_keywords(docs_by_cluster, top_k=10)

    topics = []
    for c in cluster_ids:
        members = [v for v, lab in zip(voices_keep, labels) if int(lab) == c]
        reps = await representative_indices(X_keep, labels, c, texts_keep, voice_ids_keep,
                                            COLLECTION, store=store, top_k=5)
        rep_voice_ids = [voice_ids_keep[idx] for idx, _ in reps]
        rep_scores = {voice_ids_keep[idx]: score for idx, score in reps}
        rep_texts = [texts_keep[idx] for idx, _ in reps]
        kw = kw_by_cluster.get(c, [])
        kw_words = [k["word"] for k in kw]
        # LLM 命名（用代表原声所在产品标题）
        prod_titles = list({v.product_title for v in members if v.product_title})[:3]
        named = name_topic(llm, prod_titles, kw_words, rep_texts)

        # 元数据
        count = len(members)
        share = count / len(voices_keep) * 100 if voices_keep else 0
        sent_dist = {"positive": 0, "neutral": 0, "negative": 0}
        for v in members:
            e = v.emotion_final or "neutral"
            sent_dist[e] = sent_dist.get(e, 0) + 1
        daily = {}
        for v in members:
            d = str(v.voice_date.date()) if v.voice_date else "?"
            daily[d] = daily.get(d, 0) + 1
        prod_dist = {}
        for v in members:
            pid = v.product_id or "?"
            prod_dist[pid] = prod_dist.get(pid, 0) + 1

        topics.append({
            "cluster_id": c,
            "member_ids": [v.id for v in members],
            "rep_voice_ids": rep_voice_ids,
            "rep_scores": rep_scores,
            "name": named["name"],
            "description": named["description"],
            "category": named["category"],
            "severity_llm": named["severity"],
            "solvability_llm": named["solvability"],
            "keywords": kw,
            "voice_count": count,
            "share_pct": round(share, 2),
            "sentiment_dist": sent_dist,
            "daily_trend": daily,
            "product_dist": prod_dist,
            "product_titles": prod_titles,
        })

    topics.sort(key=lambda t: -t["voice_count"])

    # ---- 6. 写库（清旧再插）----
    async with session_factory() as s:
        await s.execute(delete(TopicMembershipORM))
        await s.execute(delete(TopicORM))
        for t in topics:
            rep_list = []
            for vid in t["rep_voice_ids"]:
                rep_list.append({
                    "voice_id": vid,
                    "text": next((texts[i] for i, x in enumerate(voice_ids) if x == vid), ""),
                    "score": t["rep_scores"].get(vid, 0),
                })
            topic = TopicORM(
                batch_id=batch_id,
                topic_no=t["cluster_id"],
                name=t["name"],
                description=t["description"],
                taxonomy_category=t["category"],
                keywords=t["keywords"],
                representative_text=rep_list,
                voice_count=t["voice_count"],
                share_pct=t["share_pct"],
                sentiment_dist=t["sentiment_dist"],
                daily_trend=t["daily_trend"],
                product_dist=t["product_dist"],
                severity_llm=t["severity_llm"],
                solvability_llm=t["solvability_llm"],
                status="pending",
            )
            s.add(topic)
            await s.flush()
            for vid in t["member_ids"]:
                s.add(TopicMembershipORM(
                    topic_id=topic.id,
                    voice_id=vid,
                    prob=t["rep_scores"].get(vid, 0) or 0,
                    is_representative=vid in t["rep_voice_ids"],
                    source_label="cluster",
                ))
        await s.commit()
        log.info("写入 topics=%d 条（batch=%s）", len(topics), batch_id)

    # 持久化 Qdrant 语义去重标记（is_duplicate / dup_of_voice_id）
    if marks:
        async with session_factory() as s:
            for vid, dup_of in marks.items():
                await s.execute(
                    update(VoiceORM)
                    .where(VoiceORM.id == vid)
                    .values(is_duplicate=True, dup_of_voice_id=dup_of)
                )
            await s.commit()
        log.info("已标记语义重复原声 %d 条（is_duplicate=True）", len(marks))

    # 打印结果
    print("\n===== 聚类主题 Top10 =====")
    for t in topics[:10]:
        print(f"  [{t['category']}] {t['name']}  {t['voice_count']}条/{t['share_pct']}%  "
              f"严重度{t['severity_llm']} 关键词: {'/'.join(k['word'] for k in t['keywords'][:4])}")

    await store.close()
    await eshop_pg_client_manager.close()


if __name__ == "__main__":
    asyncio.run(run(use_llm_retag=True))
