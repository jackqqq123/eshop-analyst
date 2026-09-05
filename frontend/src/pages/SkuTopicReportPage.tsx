/** SKU×主题 退货归因报表页（V2-M5）

把订单退货数据（SKU 粒度，orders 真实）与主题声量（商品粒度，原声真实）
跨源并列归因，回答「哪个颜色款退货率异常、对应哪些问题主题」。

口径说明（数据诚实，项目硬约束）：
- 退货率来自订单，按「颜色分类」精确统计；
- 主题声量来自原声（无颜色字段），按商品归属展示；
- 两者跨源并列，不做颜色级声量推断。
*/

import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { SkuTopicReport } from "../types/api";
import { Card, KpiCard } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";
import EChart from "../components/charts/EChart";
import FilterBar from "../components/filters/FilterBar";
import { useStoreId } from "../lib/storeFilter";
import { getFilterPrefs, setFilterPrefs } from "../lib/filterPrefs";
import { COLORS, CATEGORY } from "../lib/chartColors";

/** 商品标题截短为「品类名」：取核心词前缀，避免 y 轴过长 */
function shortTitle(t: string, pid: string): string {
  if (!t) return pid;
  return t.replace(/^小熊/, "").slice(0, 14);
}

export default function SkuTopicReportPage() {
  const storeId = useStoreId();
  const [productId, setProductId] = useState("");
  const [windowKey, setWindowKey] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [data, setData] = useState<SkuTopicReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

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
        const res = await api.skuTopicReport(params);
        setData(res as SkuTopicReport);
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

  return (
    <div>
      <Topbar title="退货归因" subtitle="颜色款退货率 × 问题主题声量 跨源归因" />

      <FilterBar
        storeId={storeId}
        productId={productId}
        onProductId={(v) => {
          setProductId(v);
          persist({ product_id: v });
        }}
        window={windowKey}
        onWindow={(v) => {
          setWindowKey(v);
          persist({ window: v });
        }}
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

      {loading ? (
        <AsyncState msg="加载中…" />
      ) : error ? (
        <AsyncState msg={error} error />
      ) : !data || data.products.length === 0 ? (
        <AsyncState msg="暂无数据，请调整筛选条件或先导入订单/原声" />
      ) : (
        <ReportBody data={data} />
      )}
    </div>
  );
}

function ReportBody({ data }: { data: SkuTopicReport }) {
  const { overall, topics, products } = data;

  // SKU 行 = 各商品下所有有订单的颜色（复合标签「短商品名 · 颜色」）
  const skuRows = products.flatMap((p) =>
    p.skus.map((sku) => ({
      label: `${shortTitle(p.product_title, p.product_id)} · ${sku.sku_name}`,
      product: p,
      sku,
    }))
  );

  // ---- ECharts option 构建 ----
  const topicIds = topics.map((t) => t.id);
  const cells: { voice: number; rate: number | null; refunded: number; orders: number; topic: string; sku: string }[] = [];
  const cellData: [number, number, number][] = [];
  skuRows.forEach((r, ri) => {
    topics.forEach((t, ti) => {
      const rate = r.sku.return_rate;
      const voice = r.product.topic_voices[String(t.id)] || 0;
      cellData.push([ti, ri, rate ?? -1]);
      cells.push({
        voice,
        rate,
        refunded: r.sku.refunded,
        orders: r.sku.order_count,
        topic: t.name,
        sku: r.sku.sku_name,
      });
    });
  });

  const maxRate = Math.max(1, ...skuRows.map((r) => r.sku.return_rate ?? 0));
  const heatmapOption = {
    tooltip: {
      trigger: "item" as const,
      formatter: (p: any) => {
        const c = cells[p.dataIndex];
        if (!c) return "";
        return `<b>${c.sku}</b><br/>主题「${c.topic}」<br/>` +
          `商品声量：<b>${c.voice}</b> 条<br/>` +
          `SKU 退货率：<b>${c.rate ?? "-"}%</b>（退款 ${c.refunded}/${c.orders}）`;
      },
    },
    grid: { left: 160, right: 24, top: 40, bottom: 44 },
    xAxis: {
      type: "category" as const,
      data: topics.map((t) => t.name),
      axisLabel: { rotate: 30, color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "category" as const,
      data: skuRows.map((r) => r.label),
      axisLabel: { color: COLORS.text, fontSize: 11, width: 130, overflow: "truncate" as const },
    },
    visualMap: {
      min: 0,
      max: maxRate,
      calculable: false,
      orient: "horizontal" as const,
      left: "center",
      bottom: 0,
      itemWidth: 12,
      textStyle: { color: COLORS.text2, fontSize: 10 },
      inRange: { color: ["#2A241C", "#4a3a1f", "#F0A24A", "#E06A54"] },
    },
    series: [
      {
        type: "heatmap" as const,
        data: cellData,
        label: {
          show: true,
          fontSize: 10,
          color: COLORS.text,
          formatter: (p: any) => (cells[p.dataIndex]?.voice ? String(cells[p.dataIndex].voice) : ""),
        },
        itemStyle: { borderColor: "rgba(22,19,15,0.9)", borderWidth: 1 },
      },
    ],
  };

  // SKU 退货率条形图（overall 参考线 + 超均值标红）
  const barOption = {
    tooltip: {
      trigger: "item" as const,
      formatter: (p: any) => {
        const r = skuRows[p.dataIndex];
        return `<b>${r.sku.sku_name}</b>（${shortTitle(r.product.product_title, r.product.product_id)}）<br/>` +
          `退货率：<b>${r.sku.return_rate ?? "-"}%</b><br/>退款 ${r.sku.refunded}/${r.sku.order_count} 单`;
      },
    },
    grid: { left: 70, right: 56, top: 8, bottom: 24 },
    xAxis: {
      type: "value" as const,
      axisLabel: { color: COLORS.text3, fontSize: 10, formatter: "{value}%" },
      splitLine: { lineStyle: { color: COLORS.grid } },
    },
    yAxis: {
      type: "category" as const,
      data: skuRows.map((r) => r.sku.sku_name),
      axisLabel: { color: COLORS.text, fontSize: 11 },
    },
    series: [
      {
        type: "bar" as const,
        data: skuRows.map((r) => ({
          value: r.sku.return_rate,
          itemStyle: {
            color: (r.sku.return_rate ?? 0) > (overall.return_rate ?? 0) ? COLORS.neg : COLORS.primary,
          },
        })),
        barWidth: 12,
        label: {
          show: true,
          position: "right" as const,
          fontSize: 10,
          color: COLORS.text2,
          formatter: (p: any) =>
            `${skuRows[p.dataIndex].sku.refunded}/${skuRows[p.dataIndex].sku.order_count}`,
        },
        markLine: {
          silent: true,
          symbol: "none" as const,
          data: [{ xAxis: overall.return_rate ?? 0 }],
          lineStyle: { color: COLORS.text3, type: "dashed" as const },
          label: {
            formatter: `整体 ${overall.return_rate ?? "-"}%`,
            color: COLORS.text2,
            fontSize: 10,
            position: "insideEndTop" as const,
          },
        },
      },
    ],
  };

  // 商品×主题 声量堆叠条形图
  const stackOption = {
    tooltip: {
      trigger: "axis" as const,
      axisPointer: { type: "shadow" as const },
    },
    legend: {
      data: topics.map((t) => t.name),
      bottom: 0,
      textStyle: { color: COLORS.text2, fontSize: 11 },
      itemWidth: 12,
      itemHeight: 8,
    },
    grid: { left: 70, right: 24, top: 16, bottom: 48 },
    xAxis: {
      type: "value" as const,
      axisLabel: { color: COLORS.text3, fontSize: 10 },
      splitLine: { lineStyle: { color: COLORS.grid } },
    },
    yAxis: {
      type: "category" as const,
      data: products.map((p) => shortTitle(p.product_title, p.product_id)),
      axisLabel: { color: COLORS.text, fontSize: 11 },
    },
    series: topics.map((t, i) => ({
      name: t.name,
      type: "bar" as const,
      stack: "topic",
      data: products.map((p) => p.topic_voices[String(t.id)] || 0),
      itemStyle: { color: CATEGORY[i % CATEGORY.length] },
      barWidth: 14,
    })),
  };

  return (
    <div className="px-6 pt-5 pb-6 space-y-3">
      {/* KPI 行 */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <KpiCard
          label="整体退货率"
          value={`${overall.return_rate ?? "-"}%`}
          sub={`退款成功 ${overall.refunded}/${overall.order_total} 单`}
          tone={overall.return_rate !== null && overall.return_rate > 10 ? "neg" : "default"}
        />
        <KpiCard
          label="含退款中退货率"
          value={`${overall.return_rate_with_pending ?? "-"}%`}
          sub={`退款中 ${overall.pending} 单`}
        />
        <KpiCard
          label="主题原声"
          value={overall.membership_total}
          sub={`投诉原声 ${overall.complaint_count} 条`}
        />
        <KpiCard label="有订单 SKU 数" value={overall.sku_with_orders} sub="颜色分类 × 商品" />
      </div>

      {/* 热力矩阵 + SKU 退货率条形图 */}
      <div className="grid grid-cols-12 gap-3 items-stretch">
        <div className="col-span-12 xl:col-span-8">
          <Card title="SKU×主题 热力矩阵" hint="行=颜色款 · 列=问题主题 · 底色=该SKU退货率 · 数字=商品级声量">
            <EChart option={heatmapOption} height={330} />
          </Card>
        </div>
        <div className="col-span-12 xl:col-span-4">
          <Card title="SKU 退货率" hint="虚线=整体退货率 · 红=超均值">
            <EChart option={barOption} height={330} />
          </Card>
        </div>
      </div>

      {/* 商品×主题 声量堆叠 */}
      <Card title="商品×主题 声量构成" hint="原声按商品归属（无颜色字段）">
        <EChart option={stackOption} height={Math.max(220, products.length * 56 + 90)} />
      </Card>

      {/* 口径说明（数据诚实） */}
      <div className="bg-bg border border-border rounded p-3 text-[11px] text-ink-2 leading-relaxed">
        <span className="font-semibold text-ink">口径说明：</span>
        退货率来自订单（按颜色分类精确统计）；主题声量来自原声（原声无颜色字段，按商品归属展示）。
        两者跨源并列，不做颜色级声量推断。数据来源：订单/原声均为真实导入数据。
      </div>
    </div>
  );
}
