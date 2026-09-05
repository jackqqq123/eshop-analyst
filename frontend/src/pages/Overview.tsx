/** 概览页：方向C「舱」签名屏 —— 指标巨像 + 信号环 + 四周 mini KPI + 主题/情感/声量上浮 sheet */

import { useEffect, useMemo, useState } from "react";
import { Mic2, AlertTriangle, Percent, Tags, Lightbulb, BadgeCheck, ArrowUpRight } from "lucide-react";
import { api } from "../lib/api";
import type { Overview as OverviewData, MetricsOverview } from "../types/api";
import { Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import EChart from "../components/charts/EChart";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";
import { COLORS, normalizeSentiment, dayLabel } from "../lib/chartColors";

interface TopItem {
  id: number;
  name: string;
  category: string;
  count: number;
  share: number;
}

const RING_C = 2 * Math.PI * 112; // 环的周长（r=112）

export default function Overview() {
  const [data, setData] = useState<OverviewData | null>(null);
  const [top, setTop] = useState<TopItem[]>([]);
  const [metrics, setMetrics] = useState<MetricsOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const storeId = useStoreId();

  useEffect(() => {
    (async () => {
      try {
        const [ov, t10, mt] = await Promise.all([
          api.overview(storeId),
          api.top10(storeId),
          api.metricsOverview({ store_id: storeId }),
        ]);
        setData(ov as OverviewData);
        setTop((t10.top as TopItem[]) || []);
        setMetrics(mt as MetricsOverview);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    })();
  }, [storeId]);

  const sentiment = useMemo(() => normalizeSentiment(data?.sentiment_dist), [data?.sentiment_dist]);

  if (loading) return <AsyncState msg="加载中…" />;
  if (error || !data) return <AsyncState msg={error || "暂无数据"} error />;

  const closedRate =
    data.closed_loop_total > 0
      ? ((data.closed_loop_done / data.closed_loop_total) * 100).toFixed(1)
      : "0.0";

  const complaintShare = data.complaint_share || 0;
  const share = Math.min(1, complaintShare / 100);
  const ringOffset = RING_C * (1 - share);
  const hasReview = metrics?.review.good_rate != null;

  // 情感映射到环形副环颜色（按占比）
  const sentTotal = sentiment.positive + sentiment.neutral + sentiment.negative || 1;

  const miniKpis = [
    { label: "总原声", value: data.total.toLocaleString(), sub: "天猫 · 本周", icon: <Mic2 size={15} />, tone: "text-blue" as const, chip: "bg-primary-soft text-primary" },
    { label: "投诉数", value: data.complaint_count.toLocaleString(), sub: "问题类原声", icon: <AlertTriangle size={15} />, tone: "text-neg" as const, chip: "bg-neg-soft text-neg-text" },
    { label: "主题数", value: data.topics_count, sub: "LLM 命名", icon: <Tags size={15} />, tone: "text-primary" as const, chip: "bg-primary-soft text-primary" },
    { label: "改进建议", value: data.suggestions_count, sub: "待评审", icon: <Lightbulb size={15} />, tone: "text-pos" as const, chip: "bg-pos-soft text-pos-text" },
  ];

  return (
    <div className="flex flex-col min-h-[calc(100vh-52px)]">
      <Topbar title="客户原声概览" subtitle="跨渠道客户反馈声量 / 投诉 / 主题分布一览" />

      {/* 主区：中央巨像 + 右侧 mini KPI（水平布局居中的 cockpit） */}
      <div className="flex-1 flex items-center justify-center gap-12 px-6 py-8">
        {/* 指标巨像 + 信号环 */}
        <div className="relative flex flex-col items-center">
          <div className="relative w-[260px] h-[260px] flex items-center justify-center">
            <div className="absolute inset-[-40px] rounded-full bg-[radial-gradient(circle,rgba(240,162,74,0.16),transparent_62%)] blur-md" />
            <svg className="absolute inset-0 w-full h-full" viewBox="0 0 260 260" style={{ transform: "rotate(-90deg)" }}>
              <circle cx="130" cy="130" r="112" fill="none" stroke="rgba(255,255,255,0.07)" strokeWidth="16" />
              <circle
                cx="130" cy="130" r="112" fill="none" stroke={COLORS.primary} strokeWidth="16" strokeLinecap="round"
                strokeDasharray={RING_C} strokeDashoffset={ringOffset}
              />
              <circle cx="130" cy="130" r="112" fill="none" stroke={COLORS.blue} strokeWidth="3" strokeDasharray={RING_C} strokeDashoffset={RING_C * (1 - 0.28)} opacity="0.3" />
            </svg>
            <div className="relative z-10 text-center">
              <div className="text-[11px] tracking-[0.14em] text-ink-3 uppercase mb-1.5">投诉原声</div>
              <div className="text-[64px] font-bold leading-none text-ink num" style={{ letterSpacing: "-0.03em" }}>
                {data.complaint_count.toLocaleString()}
                <span className="text-[17px] font-semibold text-ink-2 ml-1">条</span>
              </div>
              <div className="text-[12.5px] text-primary mt-2">占比 {complaintShare}% · 环比稳定</div>
            </div>
          </div>
          {/* 环下图例 */}
          <div className="mt-4 flex items-center gap-5 text-[11px] text-ink-2">
            <span className="inline-flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-primary" />投诉 {data.complaint_count}</span>
            <span className="inline-flex items-center gap-1.5"><span className="w-2.5 h-2.5 rounded-full bg-blue" />咨询 {data.total - data.complaint_count}</span>
          </div>
        </div>

        {/* 右侧 mini KPI 列 */}
        <div className="flex flex-col gap-4 w-[300px]">
          {miniKpis.map((k) => (
            <div key={k.label} className="flex items-center gap-3 bg-card border border-border rounded-xl px-4 py-3 shadow-lift">
              <span className={`w-9 h-9 rounded-lg flex items-center justify-center shrink-0 ${k.chip}`}>{k.icon}</span>
              <div className="flex-1 min-w-0">
                <div className="text-[11px] text-ink-3">{k.label}</div>
                <div className={`text-[19px] font-bold leading-tight num ${k.tone}`}>{k.value}</div>
              </div>
              <div className="text-[10.5px] text-ink-3 text-right whitespace-nowrap">{k.sub}</div>
            </div>
          ))}
          {/* 闭环完成率 mini */}
          <div className="flex items-center gap-3 bg-card border border-border rounded-xl px-4 py-3 shadow-lift">
            <span className="w-9 h-9 rounded-lg bg-primary-soft text-primary flex items-center justify-center shrink-0"><BadgeCheck size={15} /></span>
            <div className="flex-1 min-w-0">
              <div className="text-[11px] text-ink-3">闭环完成率</div>
              <div className="text-[19px] font-bold leading-tight num text-primary">{closedRate}%</div>
            </div>
            <div className="text-[10.5px] text-ink-3 text-right whitespace-nowrap">{data.closed_loop_done}/{data.closed_loop_total} 任务</div>
          </div>
        </div>
      </div>

      {/* 底部三张上浮 sheet：主题 / 情感 / 声量占比 */}
      <div className="px-6 pb-6 grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* 高频主题 */}
        <div className="bg-card border border-border rounded-2xl p-4 shadow-lift">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-[12.5px] font-semibold text-ink">高频主题</span>
            <Badge tone="amber">按声量</Badge>
            <span className="ml-auto text-[10px] text-ink-3">去重后</span>
          </div>
          <div className="space-y-2">
            {top.slice(0, 5).map((t) => (
              <div key={t.id} className="grid grid-cols-[92px_1fr_24px] items-center gap-3">
                <span className="text-[11.5px] text-ink-2 truncate">{t.name}</span>
                <div className="h-[7px] rounded bg-white/[0.06] overflow-hidden">
                  <div className="h-full rounded bg-primary" style={{ width: `${Math.min(100, (t.count / (top[0]?.count || 1)) * 100)}%` }} />
                </div>
                <span className="text-[11.5px] text-ink-2 text-right num">{t.count}</span>
              </div>
            ))}
          </div>
        </div>

        {/* 情感分布 */}
        <div className="bg-card border border-border rounded-2xl p-4 shadow-lift">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-[12.5px] font-semibold text-ink">情感分布</span>
            <span className="ml-auto text-[10px] text-ink-3">正 / 中 / 负</span>
          </div>
          <div className="space-y-2.5">
            {[
              { key: "positive", label: "正向", n: sentiment.positive, color: COLORS.pos },
              { key: "neutral", label: "中性", n: sentiment.neutral, color: COLORS.neutral },
              { key: "negative", label: "负向", n: sentiment.negative, color: COLORS.neg },
            ].map((s) => (
              <div key={s.key} className="grid grid-cols-[38px_1fr_36px] items-center gap-3">
                <span className="text-[11.5px] text-ink-2">{s.label}</span>
                <div className="h-[11px] rounded bg-white/[0.06] overflow-hidden">
                  <div className="h-full rounded" style={{ width: `${(s.n / sentTotal) * 100}%`, background: s.color }} />
                </div>
                <span className="text-[11.5px] text-ink-2 text-right num">{s.n}</span>
              </div>
            ))}
          </div>
        </div>

        {/* 声量占比 */}
        <div className="bg-card border border-border rounded-2xl p-4 shadow-lift">
          <div className="flex items-center gap-2 mb-3">
            <span className="text-[12.5px] font-semibold text-ink">品类声量</span>
            <span className="ml-auto text-[10px] text-ink-3">各品类占比</span>
          </div>
          <div className="space-y-2">
            {(data.per_product || []).slice(0, 4).map((p, i) => {
              const colors = [COLORS.primary, COLORS.blue, COLORS.pos, COLORS.neg];
              const short = (s: string) => (s.length > 9 ? `${s.slice(0, 9)}…` : s);
              return (
                <div key={p.product_id} className="grid grid-cols-[92px_1fr_30px] items-center gap-3">
                  <span className="text-[11.5px] text-ink-2 truncate">{short(p.product_title || p.product_id)}</span>
                  <div className="h-[7px] rounded bg-white/[0.06] overflow-hidden">
                    <div className="h-full rounded" style={{ width: `${Math.min(100, (p.count / (data.per_product?.[0]?.count || 1)) * 100)}%`, background: colors[i % colors.length] }} />
                  </div>
                  <span className="text-[11.5px] text-ink-2 text-right num">{((p.count / data.total) * 100).toFixed(0)}%</span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* 数据来源徽标（数据诚实约束） */}
      <div className="px-6 pb-6 flex flex-wrap items-center gap-2">
        <Badge tone="blue">真实 · 原声/订单</Badge>
        <Badge tone="amber">演示 · 效果曲线</Badge>
        <span className="text-[11px] text-ink-3">口径：退货率 = 退款成功 / 订单总数</span>
      </div>
    </div>
  );
}
