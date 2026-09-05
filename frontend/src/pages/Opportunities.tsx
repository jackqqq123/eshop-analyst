/** 改进机会页：优先级矩阵散点 + 机会明细表（V2-M2 F7：退货率维度 + 筛选 localStorage + 商品跳转）
 * V2-M6：机会明细加「跟踪」列 —— 无建议显示「跟踪」按钮创建草稿建议；已跟踪显示状态，点击打开状态流转模态框
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Plus, Loader2 } from "lucide-react";
import type * as echarts from "echarts";
import { api } from "../lib/api";
import type { Opportunity, Suggestion } from "../types/api";
import { Card, PriorityTag, StatusTag } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import EChart from "../components/charts/EChart";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";
import { getFilterPrefs, setFilterPrefs } from "../lib/filterPrefs";
import FilterBar from "../components/filters/FilterBar";
import { SuggestionModal } from "./ImprovementTracking";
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

  // V2-M6 跟踪：正在创建的机会 id / 待打开的模态框建议
  const [trackingId, setTrackingId] = useState<number | null>(null);
  const [modalSug, setModalSug] = useState<Suggestion | null>(null);
  const [modalLoading, setModalLoading] = useState(false);

  // 筛选偏好（localStorage 回访保留）
  const [productId, setProductId] = useState("");
  const [windowKey, setWindowKey] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [oppType, setOppType] = useState("");

  useEffect(() => {
    const prefs = getFilterPrefs();
    setProductId(prefs.product_id || "");
    setWindowKey(prefs.window || "");
    setStart(prefs.start || "");
    setEnd(prefs.end || "");
    setOppType(prefs.opportunity_type || "");
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params: Record<string, string> = { store_id: storeId };
      if (productId) params.product_id = productId;
      if (windowKey) params.window = windowKey;
      if (windowKey === "custom" && start) params.start = start;
      if (windowKey === "custom" && end) params.end = end;
      if (oppType) params.opportunity_type = oppType;
      const list = await api.opportunities(params);
      setRows(list as Opportunity[]);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [storeId, productId, windowKey, start, end, oppType]);

  useEffect(() => {
    load();
  }, [load]);

  const types = useMemo(() => Array.from(new Set(rows.map((o) => o.opportunity_type).filter(Boolean) as string[])).sort(), [rows]);

  const persist = (p: Record<string, string>) => {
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

  /** 点击「跟踪」：为机会创建草稿建议 */
  const handleTrack = async (o: Opportunity) => {
    setTrackingId(o.id);
    try {
      const r = await api.trackOpportunity(o.id);
      if (r?.suggestion_id) {
        // 打开模态框
        setModalLoading(true);
        try {
          const sug = await api.suggestion(r.suggestion_id);
          setModalSug(sug as Suggestion);
        } finally {
          setModalLoading(false);
        }
      }
      await load();
    } catch (e) {
      alert(e instanceof Error ? e.message : String(e));
    } finally {
      setTrackingId(null);
    }
  };

  /** 点击已跟踪状态：打开模态框 */
  const handleOpenSuggestion = async (o: Opportunity) => {
    if (!o.suggestion_id) return;
    setModalLoading(true);
    try {
      const sug = await api.suggestion(o.suggestion_id);
      setModalSug(sug as Suggestion);
    } catch (e) {
      alert(e instanceof Error ? e.message : String(e));
    } finally {
      setModalLoading(false);
    }
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="改进机会" subtitle="机会量化：影响面 × 严重度 × 频次 × 可解决性 × 退货率" />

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
        types={types}
        opportunityType={oppType}
        onOpportunityType={(v) => {
          setOppType(v);
          persist({ opportunity_type: v });
        }}
      />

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
                  <th className="py-2 pr-3 font-medium">类型</th>
                  <th className="py-2 pr-3 font-medium text-right">声量</th>
                  <th className="py-2 pr-3 font-medium text-right">影响面</th>
                  <th className="py-2 pr-3 font-medium text-right">严重度</th>
                  <th className="py-2 pr-3 font-medium text-right">频次</th>
                  <th className="py-2 pr-3 font-medium text-right">趋势</th>
                  <th className="py-2 pr-3 font-medium text-right">可解决性</th>
                  <th className="py-2 pr-3 font-medium text-right">退货率因子</th>
                  <th className="py-2 pr-3 font-medium text-right">总分</th>
                  <th className="py-2 font-medium text-center">跟踪</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((o) => (
                  <tr key={o.id} className="border-b border-border/60 hover:bg-bg">
                    <td className="py-2 pr-3">
                      <PriorityTag p={priorityOf(o.rank)} />
                    </td>
                    <td className="py-2 pr-3 max-w-[160px] truncate">
                      {o.product_id ? (
                        <Link to={`/products/${encodeURIComponent(o.product_id)}`} className="text-ink-2 hover:text-primary" title={`查看商品 ${o.product_id}`}>
                          {o.product_name || o.product_id}
                        </Link>
                      ) : (
                        <span className="text-ink-2">{o.product_name || o.product_id}</span>
                      )}
                    </td>
                    <td className="py-2 pr-3 text-ink max-w-[220px] truncate">{o.topic_name}</td>
                    <td className="py-2 pr-3 text-ink-3">{o.opportunity_type || "-"}</td>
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
                    <td className="py-2 pr-3 text-right text-ink-2">
                      {o.return_rate_score == null ? "-" : `${(o.return_rate_score * 100).toFixed(1)}%`}
                    </td>
                    <td className="py-2 text-right font-bold text-primary">{fmt(o.opportunity_score)}</td>
                    <td className="py-2 text-center">
                      {o.suggestion_id ? (
                        <button
                          onClick={() => handleOpenSuggestion(o)}
                          className="inline-flex items-center gap-1 text-primary hover:underline whitespace-nowrap"
                          title="点击打开建议详情 / 状态流转"
                        >
                          <StatusTag s={o.suggestion_status || "draft"} />
                        </button>
                      ) : (
                        <button
                          onClick={() => handleTrack(o)}
                          disabled={trackingId === o.id}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded border border-primary text-primary text-[11px] hover:bg-primary hover:text-primary-ink disabled:opacity-50"
                          title="添加到改进跟踪列表"
                        >
                          {trackingId === o.id ? <Loader2 size={11} className="animate-spin" /> : <Plus size={11} />}
                          跟踪
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>
      )}

      {modalSug && (
        <SuggestionModal
          sug={modalSug}
          onClose={() => setModalSug(null)}
          onSaved={async () => {
            setModalSug(null);
            await load();
          }}
        />
      )}
      {modalLoading && <div className="fixed inset-0 z-50 bg-black/20 flex items-center justify-center"><AsyncState msg="加载建议详情…" /></div>}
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
    itemStyle: { color: solvColor(o.solvability_score), opacity: 0.85, borderColor: "rgba(22,19,15,0.9)", borderWidth: 1 },  }));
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
      inRange: { color: ["#E06A54", "#F0A24A", "#37A083"] },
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
