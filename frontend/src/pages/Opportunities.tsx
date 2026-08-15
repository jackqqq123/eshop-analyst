/** 改进机会页：优先级矩阵散点 + 机会明细表 */

import { useEffect, useState } from "react";
import type * as echarts from "echarts";
import { api } from "../lib/api";
import type { Opportunity } from "../types/api";
import { Card, PriorityTag } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import EChart from "../components/charts/EChart";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";
import { COLORS, solvColor } from "../lib/chartColors";

function priorityOf(rank: number | null | undefined): "P0" | "P1" | "P2" {
  const r = rank ?? 99;
  if (r <= 3) return "P0";
  if (r <= 8) return "P1";
  return "P2";
}

export default function Opportunities() {
  const [rows, setRows] = useState<Opportunity[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const storeId = useStoreId();

  useEffect(() => {
    (async () => {
      try {
        const list = await api.opportunities(storeId);
        setRows(list as Opportunity[]);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    })();
  }, [storeId]);

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="改进机会" subtitle="机会量化：影响面 × 严重度 × 频次 × 可解决性" />

      {rows.length === 0 ? (
        <AsyncState msg="暂无机会，请先运行机会量化" />
      ) : (
        <div className="px-6 pt-5 pb-6 space-y-3">
          <Card title="优先级矩阵" hint="X=影响面 · Y=严重度 · 气泡=频次 · 颜色=可解决性（绿高红低）">
            <EChart height={360} option={matrixOption(rows)} />
          </Card>

          <Card title="机会明细" hint={`共 ${rows.length} 条，按机会总分降序`}>
            <table className="w-full text-[12px]">
              <thead>
                <tr className="text-left text-[11px] text-ink-3 border-b border-border">
                  <th className="py-2 pr-3 font-medium">优先级</th>
                  <th className="py-2 pr-3 font-medium">产品</th>
                  <th className="py-2 pr-3 font-medium">主题</th>
                  <th className="py-2 pr-3 font-medium text-right">声量</th>
                  <th className="py-2 pr-3 font-medium text-right">影响面</th>
                  <th className="py-2 pr-3 font-medium text-right">严重度</th>
                  <th className="py-2 pr-3 font-medium text-right">频次</th>
                  <th className="py-2 pr-3 font-medium text-right">趋势</th>
                  <th className="py-2 pr-3 font-medium text-right">可解决性</th>
                  <th className="py-2 font-medium text-right">总分</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((o) => (
                  <tr key={o.id} className="border-b border-border/60 hover:bg-bg">
                    <td className="py-2 pr-3">
                      <PriorityTag p={priorityOf(o.rank)} />
                    </td>
                    <td className="py-2 pr-3 text-ink-2 max-w-[160px] truncate">{o.product_name || o.product_id}</td>
                    <td className="py-2 pr-3 text-ink max-w-[220px] truncate">{o.topic_name}</td>
                    <td className="py-2 pr-3 text-right font-semibold text-ink">{o.voice_count}</td>
                    <td className="py-2 pr-3 text-right text-ink-2">{fmt(o.impact_score)}</td>
                    <td className="py-2 pr-3 text-right text-ink-2">{fmt(o.severity_score)}</td>
                    <td className="py-2 pr-3 text-right text-ink-2">{fmt(o.frequency_score)}</td>
                    <td className="py-2 pr-3 text-right text-ink-2">{fmt(o.trend_score)}</td>
                    <td className="py-2 pr-3 text-right">
                      <span style={{ color: solvColor(o.solvability_score) }} className="font-semibold">
                        {fmt(o.solvability_score)}
                      </span>
                    </td>
                    <td className="py-2 text-right font-bold text-primary">{fmt(o.opportunity_score)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>
      )}
    </div>
  );
}

function fmt(v: number | null | undefined): string {
  return v == null ? "-" : Number(v).toFixed(1);
}

function matrixOption(rows: Opportunity[]): echarts.EChartsOption {
  const maxFreq = Math.max(1, ...rows.map((o) => o.frequency_score || 0));
  const data = rows.map((o) => ({
    name: o.topic_name || `#${o.topic_id}`,
    product: o.product_name || o.product_id,
    value: [o.impact_score, o.severity_score, o.frequency_score || 0, o.solvability_score, o.voice_count || 0],
    itemStyle: { color: solvColor(o.solvability_score), opacity: 0.85, borderColor: "#fff", borderWidth: 1 },
  }));
  return {
    tooltip: {
      formatter: (p: any) => {
        const v = p?.value || [];
        return (
          `<b>${p?.data?.name ?? ""}</b><br/>` +
          `产品：${p?.data?.product ?? "-"}<br/>` +
          `影响面：${v[0] ?? "-"} · 严重度：${v[1] ?? "-"}<br/>` +
          `频次：${v[2] ?? "-"} · 可解决性：${v[3] ?? "-"}<br/>` +
          `声量：<b>${v[4] ?? "-"}</b>`
        );
      },
    },
    grid: { left: 8, right: 24, top: 40, bottom: 8, containLabel: true },
    xAxis: {
      type: "value",
      name: "影响面",
      min: (v: any) => Math.max(0, Math.floor(v.min - 0.5)),
      max: (v: any) => Math.ceil(v.max + 0.5),
      nameTextStyle: { color: COLORS.text2, fontSize: 11 },
      splitLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "value",
      name: "严重度",
      min: (v: any) => Math.max(0, Math.floor(v.min - 0.5)),
      max: (v: any) => Math.ceil(v.max + 0.5),
      nameTextStyle: { color: COLORS.text2, fontSize: 11 },
      splitLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    visualMap: {
      min: 1,
      max: 5,
      calculable: false,
      right: 4,
      top: 8,
      itemHeight: 110,
      text: ["可解决性高", "低"],
      textStyle: { color: COLORS.text2, fontSize: 10 },
      inRange: { color: ["#EF4444", "#F59E0B", "#22C55E"] },
    },
    series: [
      {
        type: "scatter",
        data,
        symbolSize: (val: any) => {
          const f = val?.[2] ?? 0;
          return Math.max(10, Math.min(42, 8 + (f / maxFreq) * 30));
        },
        emphasis: { scale: 1.4 },
        label: {
          show: false,
          formatter: (p: any) => p?.data?.name ?? "",
          position: "top",
          fontSize: 10,
          color: COLORS.text2,
        },
      },
    ],
  };
}
