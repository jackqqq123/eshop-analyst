"""c-TF-IDF 主题关键词：每簇拼文档 → jieba 分词 → TfidfVectorizer → Top10 词"""

import re

import jieba
from sklearn.feature_extraction.text import TfidfVectorizer

# 自定义词典：产品/部件词优先分词
_CUSTOM_WORDS = [
    "小熊", "养生壶", "电饭煲", "破壁机", "抽水器", "洗衣机", "豆浆机",
    "壶盖", "内胆", "涂层", "锅巴", "柴火饭", "指示灯", "充电", "316",
    "不锈钢", "塑胶味", "烧焦味", "卡桶", "密封", "漏水", "异味",
    "蒸笼", "煮粥", "保温", "预约", "内裤", "袜子", "婴儿",
]


def _init_jieba():
    for w in _CUSTOM_WORDS:
        jieba.add_word(w)


def jieba_tokenize(text: str) -> list[str]:
    _init_jieba()
    # 只保留中文/字母数字词，过滤单字停用
    words = [w for w in jieba.cut(text) if re.fullmatch(r"[一-鿿A-Za-z0-9]{2,}", w)]
    STOP = set("""
        这个 那个 什么 怎么 为什么 一下 一个 一种 可以 能不能 多少 多久
        没有 不会 不是 还是 已经 现在 就是 这样 那样 我们 你们 他们 自己
        东西 问题 情况 时候 之后 之前 感觉 有点 一点 一下 起来 出来
        请问 亲 谢谢 知道 直接 如果 但是 而且 因为 所以 然后 或者 还是
        真的 特别 非常 很 都 也 又 再 大概 应该 可能 得 了 着 吗 呢 吧 啊
        这种 这么 这么 那个 那些 这些 按键 开关 机器 产品 客服 咨询 回复
        您好 你好 今天 昨天 明天 一下 帮忙 谢谢 请问 使用 用了 用过 买到
        收到 收到货 家里 我家 有人 有人说 别人 大家 我自己 之前 之前买
        现在这个 现在 后来 一直 每次 有时候 经常 天天 每天 次 台 个 款
        不太 不行 不了 不好 没有什么 怎么感觉 是不是 为啥 为啥子 呀 唉 哎
    """.split())
    return [w for w in words if w not in STOP and len(w) <= 8]


def topic_keywords(docs_by_cluster: dict[int, list[str]], top_k: int = 10) -> dict[int, list[dict]]:
    """c-TF-IDF：每个簇拼一篇文档，计算主题词。

    docs_by_cluster: {cluster_id: [文本...]}
    返回 {cluster_id: [{"word","weight"}]}，weight 为该簇该词 c-TF-IDF 在 top_k 内 max 归一。
    """
    _init_jieba()
    ids = sorted(docs_by_cluster.keys())
    corpus = [" ".join(jieba_tokenize(" ".join(docs))) for docs in (docs_by_cluster[c] for c in ids)]
    vectorizer = TfidfVectorizer(tokenizer=jieba_tokenize, min_df=2, max_features=2000)
    tfidf = vectorizer.fit_transform(corpus)
    feature_names = vectorizer.get_feature_names_out()
    out = {}
    for i, c in enumerate(ids):
        row = tfidf.getrow(i).toarray()[0]
        idx = row.argsort()[::-1][:top_k]
        top = [(feature_names[j], float(row[j])) for j in idx if row[j] > 0]
        if not top:
            out[c] = []
            continue
        max_w = top[0][1]
        out[c] = [{"word": w, "weight": round(wt / max_w, 3)} for w, wt in top]
    return out
