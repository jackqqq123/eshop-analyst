/** 问题挖掘页：聚类问题卡网格 + 筛选（店铺/产品/时间维度，localStorage）+ 商品分布跳转商品页（V2-M2 F7） */

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronDown, ExternalLink } from "lucide-react";
import { api } from "../lib/api";
import type { Topic } from "../types/api";
import { Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";
import { getFilterPrefs, setFilterPrefs } from "../lib/filterPrefs";
import FilterBar from "../components/filters/FilterBar";
import { COLORS, SENTIMENT, normalizeSentiment } from "../lib/chartColors";

const CATEGORY_TONE: Record<string, "blue" | "red" | "green" | "amber" | "gray"> = {
  售后: "red",
  品质: "amber",
  体验: "blue",
  物流: "gray",
  功能: "green",
};

export default function Topics() {
  const [topics, setTopics] = useState<Topic[]>([]);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const storeId = useStoreId();

  // 筛选偏好（localStorage 回访保留）
  const [productId, setProductId] = useState("");
  const [windowKey, setWindowKey] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");

  useEffect(() => {
    const prefs = getFilterPrefs();
    setProductId(prefs.product_id || "");
    setWindowKey(prefs.window || "");
    setStart(prefs.start || "");
    setEnd(prefs.end || "");
  }, []);

  useEffect(() => {
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const params: Record<string, string> = { store_id: storeId };
        if (productId) params.product_id = productId;
        if (windowKey) params.window = windowKey;
        if (windowKey === "custom" && start) params.start = start;
        if (windowKey === "custom" && end) params.end = end;
        const res = await api.topics(params);
        // 无时间窗返回数组（向后兼容），有时间窗返回 {topics, window}
        setTopics(Array.isArray(res) ? (res as Topic[]) : ((res as any).topics as Topic[]));
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    })();
  }, [storeId, productId, windowKey, start, end]);

  const persist = (p: { product_id?: string; window?: string; start?: string; end?: string }) => {
    setFilterPrefs({ ...getFilterPrefs(), ...p });
  };
  const changeProduct = (v: string) => {
    setProductId(v);
    persist({ product_id: v });
  };
  const changeWindow = (v: string) => {
    setWindowKey(v);
    persist({ window: v });
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="问题挖掘" subtitle="聚类问题：声量占比 / 情感构成 / 关键词" />

      <FilterBar
        storeId={storeId}
        productId={productId}
        onProductId={changeProduct}
        window={windowKey}
        onWindow={changeWindow}
        start={start}
        end={end}
        onStart={(v) => {
          setStart(v);
          persist({ start: v });
        }}
        onEnd={(v) => {
          setEnd(v);
          persist({ end: v });
        }}
      />

      {topics.length === 0 ? (
        <AsyncState msg="暂无主题，请先运行聚类引擎" />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3 px-4 lg:px-6 pt-5 pb-6 items-start">
          {topics.map((t) => {
            const expanded = expandedId === t.id;
            return (
              <div
                key={t.id}
                className={`bg-card border rounded p-4 transition-colors cursor-pointer ${
                  expanded ? "border-primary col-span-3" : "border-border topic-card"
                }`}
                onClick={() => setExpandedId(expanded ? null : t.id)}
              >
                {/* 卡片头部 */}
                <div className="flex items-start gap-2">
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-ink text-[14px] truncate">{t.name}</span>
                      <Badge tone={CATEGORY_TONE[t.category] || "gray"}>{t.category}</Badge>
                      {t.status === "confirmed" && <Badge tone="green">已确认</Badge>}
                    </div>
                    {t.description && <div className="text-[12px] text-ink-3 mt-1 truncate">{t.description}</div>}
                  </div>
                  <ChevronDown size={16} className={`shrink-0 text-ink-3 transition-transform ${expanded ? "rotate-180" : ""}`} />
                </div>

                {/* 声量指标 + 情感色带 */}
                <div className="flex items-center gap-3 mt-3">
                  <div>
                    <div className="text-[18px] font-bold text-ink leading-none">{t.voice_count}</div>
                    <div className="text-[11px] text-ink-3 mt-0.5">声量 · {t.share_pct}%</div>
                  </div>
                  <div className="flex-1">
                    <SentimentBand dist={t.sentiment_dist} />
                    <div className="flex gap-3 mt-1">
                      {SENTIMENT.map((m) => {
                        const s = normalizeSentiment(t.sentiment_dist);
                        return (
                          <span key={m.key} className="text-[11px]" style={{ color: m.color }}>
                            {m.label} {s[m.key as "positive" | "neutral" | "negative"]}
                          </span>
                        );
                      })}
                    </div>
                  </div>
                </div>

                {/* 关键词 tags */}
                <div className="flex flex-wrap gap-1.5 mt-3">
                  {(t.keywords || []).slice(0, 6).map((k) => (
                    <span
                      key={k.word}
                      className="px-2 py-0.5 rounded-md bg-bg border border-border text-[11px] text-ink-2"
                      title={`权重 ${k.weight}`}
                    >
                      {k.word}
                    </span>
                  ))}
                </div>

                {/* 展开详情 */}
                {expanded && <ExpandedDetail topic={t} />}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

/** 情感色带：正向/中性/负向 三段堆叠 */
function SentimentBand({ dist }: { dist: Record<string, number> }) {
  const s = normalizeSentiment(dist);
  const total = s.positive + s.neutral + s.negative || 1;
  return (
    <div className="bar-track">
      <div className="flex h-full w-full">
        <div className="bar-fill" style={{ width: `${(s.positive / total) * 100}%`, background: COLORS.pos }} />
        <div className="bar-fill" style={{ width: `${(s.neutral / total) * 100}%`, background: COLORS.neutral }} />
        <div className="bar-fill" style={{ width: `${(s.negative / total) * 100}%`, background: COLORS.neg }} />
      </div>
    </div>
  );
}

function ExpandedDetail({ topic }: { topic: Topic }) {
  const voices = topic.representative_text || [];
  const keywords = topic.keywords || [];
  const maxWeight = Math.max(1, ...keywords.map((k) => k.weight || 0));
  const products = Object.entries(topic.product_dist || {}).sort((a, b) => b[1] - a[1]);
  const maxCount = Math.max(1, ...products.map((p) => p[1]));

  return (
    <div className="mt-4 border-t border-border pt-4" onClick={(e) => e.stopPropagation()}>
      <div className="grid grid-cols-3 gap-4">
        {/* 代表原声 */}
        <div>
          <div className="text-[12px] font-semibold text-ink mb-2">代表原声（{voices.length}）</div>
          {voices.length === 0 ? (
            <div className="text-[12px] text-ink-3">暂无代表原声</div>
          ) : (
            <div className="space-y-2">
              {voices.slice(0, 6).map((v, i) => (
                <div key={v.voice_id ?? i} className="bg-bg border border-border rounded p-2.5">
                  <div className="text-[12px] text-ink leading-snug line-clamp-3">{v.text}</div>
                  <div className="text-[11px] text-ink-3 mt-1">
                    相关度 <span className="text-primary font-semibold">{v.score}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* 关键词权重 */}
        <div>
          <div className="text-[12px] font-semibold text-ink mb-2">关键词权重</div>
          {keywords.length === 0 ? (
            <div className="text-[12px] text-ink-3">暂无关键词</div>
          ) : (
            <div className="space-y-2">
              {keywords.map((k) => (
                <div key={k.word} className="flex items-center gap-2">
                  <span className="w-20 text-[12px] text-ink-2 truncate">{k.word}</span>
                  <div className="bar-track flex-1">
                    <div
                      className="bar-fill"
                      style={{ width: `${(k.weight / maxWeight) * 100}%`, background: COLORS.primary }}
                    />
                  </div>
                  <span className="w-8 text-right text-[11px] text-ink-3">{k.weight}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* 商品分布（可点击跳转商品页） */}
        <div>
          <div className="text-[12px] font-semibold text-ink mb-2">商品分布</div>
          {products.length === 0 ? (
            <div className="text-[12px] text-ink-3">暂无商品分布</div>
          ) : (
            <div className="space-y-2">
              {products.slice(0, 8).map(([pid, count]) => (
                <Link
                  key={pid}
                  to={`/products/${encodeURIComponent(pid)}`}
                  className="flex items-center gap-2 group"
                  title={`查看商品 ${pid}`}
                >
                  <span className="w-24 text-[12px] text-ink-2 truncate group-hover:text-primary">
                    商品 {pid}
                  </span>
                  <div className="bar-track flex-1">
                    <div
                      className="bar-fill"
                      style={{ width: `${(count / maxCount) * 100}%`, background: COLORS.neutral }}
                    />
                  </div>
                  <span className="w-8 text-right text-[11px] text-ink-3">{count}</span>
                  <ExternalLink size={12} className="text-ink-3 opacity-0 group-hover:opacity-100 shrink-0" />
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
      <div className="flex items-center gap-2 mt-4 text-[11px] text-ink-3">
        <span>严重度 {topic.severity_llm ?? "-"}</span>
        <span className="w-px h-3 bg-border inline-block" />
        <span>可解决性 {topic.solvability_llm ?? "-"}</span>
        <span className="ml-auto text-primary">点击折叠收起</span>
      </div>
    </div>
  );
}
