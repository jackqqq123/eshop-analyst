/** 概览页：KPI + Top10 反馈类型 + 品类声量 + 情感分布 + 每日趋势 */

import { useEffect, useState } from "react";
import type * as echarts from "echarts";
import { Mic2, AlertTriangle, Percent, Tags, Lightbulb, BadgeCheck } from "lucide-react";
import { api } from "../lib/api";
import type { Overview as OverviewData, MetricsOverview } from "../types/api";
import { Card, KpiCard, Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import EChart from "../components/charts/EChart";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";
import { COLORS, CATEGORY, SENTIMENT, normalizeSentiment, dayLabel } from "../lib/chartColors";

interface TopItem {
  id: number;
  name: string;
  category: string;
  count: number;
  share: number;
}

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

  if (loading) return <AsyncState msg="加载中…" />;
  if (error || !data) return <AsyncState msg={error || "暂无数据"} error />;

  const closedRate =
    data.closed_loop_total > 0
      ? ((data.closed_loop_done / data.closed_loop_total) * 100).toFixed(1)
      : "0.0";

  // 评价类维度（好评率/中评率/差评率）是否有数据；无数据时整卡隐藏，只留退货率
  const hasReview = metrics?.review.good_rate != null;

  return (
    <div>
      <Topbar title="客户原声概览" subtitle="跨渠道客户反馈声量 / 投诉 / 主题分布一览" />

      {/* KPI 行：来源徽标标识数据口径 */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 px-4 lg:px-6 pt-5">
        <KpiCard label="总原声" value={data.total.toLocaleString()} sub="全部渠道原声数" tone="blue" icon={<Mic2 size={13} />} />
        <KpiCard label="投诉数" value={data.complaint_count.toLocaleString()} sub="问题类原声" tone="neg" icon={<AlertTriangle size={13} />} />
        <KpiCard label="投诉占比" value={`${data.complaint_share}%`} sub="投诉 / 总原声" icon={<Percent size={13} />} />
        <KpiCard label="主题数" value={data.topics_count} sub="聚类主题" tone="brand" icon={<Tags size={13} />} />
        <KpiCard label="改进建议" value={data.suggestions_count} sub="LLM 生成建议" tone="pos" icon={<Lightbulb size={13} />} />
        <KpiCard
          label="闭环完成率"
          value={`${closedRate}%`}
          sub={`${data.closed_loop_done} / ${data.closed_loop_total} 任务完成`}
          icon={<BadgeCheck size={13} />}
        />
      </div>

      {/* V2-M2 F6 体验度量 KPI（评价维度无数据时隐藏，仅保留退货率） */}
      <div className={`grid ${hasReview ? "grid-cols-2 md:grid-cols-5" : "grid-cols-2"} gap-3 px-4 lg:px-6 pt-3`}>
        {hasReview && (
          <>
            <KpiCard
              label="好评率"
              value={metrics && metrics.review.good_rate != null ? `${metrics.review.good_rate}%` : "暂无评价数据"}
              sub={metrics?.source === "na" ? "未导入评价评分" : `评价 ${metrics?.review.rated_count ?? 0} 条`}
              tone={metrics?.review.good_rate != null ? "pos" : "default"}
            />
            <KpiCard
              label="中评率"
              value={metrics && metrics.review.mid_rate != null ? `${metrics.review.mid_rate}%` : "-"}
              sub="3 星"
            />
            <KpiCard
              label="差评率"
              value={metrics && metrics.review.bad_rate != null ? `${metrics.review.bad_rate}%` : "-"}
              sub="1-2 星"
              tone="neg"
            />
          </>
        )}
        <KpiCard
          label="退货率"
          value={metrics?.return_rate != null ? `${metrics.return_rate}%` : "-"}
          sub={`退款成功 ${metrics?.refunded_count ?? 0} / ${metrics?.order_total ?? 0}`}
          tone={metrics?.return_rate != null && metrics.return_rate > 10 ? "neg" : "default"}
        />
        <KpiCard
          label="退货率（含退款中）"
          value={metrics?.return_rate_with_pending != null ? `${metrics.return_rate_with_pending}%` : "-"}
          sub={`含退款中 ${metrics?.pending_refund_count ?? 0} 单`}
        />
      </div>

      {/* 数据来源徽标（数据诚实约束） */}
      <div className="flex flex-wrap items-center gap-2 px-4 lg:px-6 pt-3">
        <Badge tone="blue">真实 · 原声/订单</Badge>
        <Badge tone="amber">演示 · 效果曲线</Badge>
        <span className="text-[11px] text-ink-3">口径：退货率 = 退款成功 / 订单总数</span>
      </div>

      {/* Top10 + 品类声量 */}
      <div className="grid grid-cols-12 gap-3 px-4 lg:px-6 pt-3">
        <div className="col-span-12 lg:col-span-8">
          <Card title="Top10 反馈类型" hint="按声量降序">
            <EChart height={340} option={top10Option(top)} />
          </Card>
        </div>
        <div className="col-span-12 lg:col-span-4">
          <Card title="品类声量分布" hint="各品类原声占比">
            <EChart height={340} option={productDonut(data.per_product)} />
          </Card>
        </div>
      </div>

      {/* 情感分布 + 每日趋势 */}
      <div className="grid grid-cols-12 gap-3 px-4 lg:px-6 pt-3 pb-6">
        <div className="col-span-12 lg:col-span-4">
          <Card title="情感分布" hint="正 / 中 / 负">
            <EChart height={300} option={sentimentOption(data.sentiment_dist)} />
          </Card>
        </div>
        <div className="col-span-12 lg:col-span-8">
          <Card title="每日声量趋势" hint="近 14 天">
            <EChart height={300} option={trendOption(data.daily_trend)} />
          </Card>
        </div>
      </div>
    </div>
  );
}

function top10Option(top: TopItem[]): echarts.EChartsOption {
  return {
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      formatter: (p: any) => {
        const i = p?.[0]?.dataIndex ?? 0;
        const t = top[i];
        return `${t?.name ?? ""}<br/>声量：<b>${t?.count ?? 0}</b>（${t?.share ?? 0}%）`;
      },
    },
    grid: { left: 8, right: 48, top: 8, bottom: 8, containLabel: true },
    xAxis: {
      type: "value",
      splitLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "category",
      data: top.map((t) => t.name),
      inverse: true,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: COLORS.text, fontSize: 12, width: 90, overflow: "truncate" },
    },
    series: [
      {
        type: "bar",
        data: top.map((t) => t.count),
        barWidth: 12,
        itemStyle: { color: COLORS.primary, borderRadius: [0, 3, 3, 0] },
        label: {
          show: true,
          position: "right",
          color: COLORS.text2,
          fontSize: 11,
          formatter: "{c}",
        },
      },
    ],
  };
}

function productDonut(
  rows: { product_id: string; product_title: string; count: number }[]
): echarts.EChartsOption {
  const short = (s: string) => (s.length > 12 ? `${s.slice(0, 12)}…` : s);
  const toItems = (r: { product_id: string; product_title: string; count: number }[]) =>
    r.map((x) => ({
      name: short(x.product_title || x.product_id),
      full: x.product_title || x.product_id,
      value: x.count,
    }));
  const main = toItems(rows.slice(0, 5));
  const rest = rows.slice(5).reduce((s, r) => s + r.count, 0);
  const items =
    rest > 0 ? [...main, { name: "其他", full: "其他品类", value: rest }] : main;
  return {
    tooltip: {
      trigger: "item",
      formatter: (p: any) => `${p?.data?.full ?? p?.name ?? ""}<br/>${p?.data?.value ?? 0} 条（${p?.percent ?? 0}%）`,
    },
    legend: { bottom: 0, type: "scroll", icon: "circle", textStyle: { fontSize: 11, color: COLORS.text2 } },
    series: [
      {
        type: "pie",
        radius: ["52%", "74%"],
        center: ["50%", "46%"],
        avoidLabelOverlap: true,
        minAngle: 3,
        itemStyle: { borderColor: "#fff", borderWidth: 2 },
        label: { show: false },
        emphasis: { label: { show: true, fontSize: 12, color: COLORS.text, formatter: "{b}" } },
        data: items.map((it, i) => ({
          name: it.name,
          full: it.full,
          value: it.value,
          itemStyle: { color: i < CATEGORY.length ? CATEGORY[i] : COLORS.neutral },
        })),
      },
    ],
  };
}

function sentimentOption(dist: Record<string, number>): echarts.EChartsOption {
  const s = normalizeSentiment(dist);
  const rows = SENTIMENT.map((m) => ({ name: m.label, value: s[m.key as "positive" | "neutral" | "negative"], color: m.color }));
  return {
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, formatter: "{b}：{c} 条" },
    grid: { left: 8, right: 24, top: 8, bottom: 8, containLabel: true },
    xAxis: {
      type: "value",
      splitLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "category",
      data: rows.map((r) => r.name),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: COLORS.text, fontSize: 12 },
    },
    series: [
      {
        type: "bar",
        data: rows.map((r) => ({ value: r.value, itemStyle: { color: r.color, borderRadius: [0, 3, 3, 0] } })),
        barWidth: 16,
        label: { show: true, position: "right", color: COLORS.text2, fontSize: 11, formatter: "{c}" },
      },
    ],
  };
}

function trendOption(trend: Record<string, number>): echarts.EChartsOption {
  const days = Object.entries(trend)
    .sort((a, b) => (a[0] < b[0] ? -1 : 1))
    .slice(-14);
  return {
    tooltip: {
      trigger: "axis",
      formatter: (p: any) => `${p?.[0]?.axisValue ?? ""}<br/>声量：<b>${p?.[0]?.value ?? 0}</b>`,
    },
    grid: { left: 8, right: 16, top: 16, bottom: 8, containLabel: true },
    xAxis: {
      type: "category",
      data: days.map((d) => dayLabel(d[0])),
      boundaryGap: false,
      axisLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "value",
      splitLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    series: [
      {
        type: "line",
        data: days.map((d) => d[1]),
        smooth: true,
        symbol: "circle",
        symbolSize: 6,
        lineStyle: { color: COLORS.primary, width: 2 },
        itemStyle: { color: COLORS.primary },
        areaStyle: { color: "rgba(37,99,235,0.12)" },
      },
    ],
  };
}
