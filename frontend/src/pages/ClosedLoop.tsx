/** 闭环跟踪页：任务看板（按状态分列）+ 效果曲线（标注 baseline / target） */

import { useEffect, useMemo, useState } from "react";
import type * as echarts from "echarts";
import { ChevronRight } from "lucide-react";
import { api } from "../lib/api";
import type { ClosedLoopEffect } from "../types/api";
import { Card, StatusTag } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import EChart from "../components/charts/EChart";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";
import { COLORS, dayLabel } from "../lib/chartColors";

const COLS = [
  { key: "open", label: "待处理" },
  { key: "in_progress", label: "进行中" },
  { key: "done", label: "已完成" },
  { key: "verified", label: "已验证" },
  { key: "cancelled", label: "已取消" },
];

export default function ClosedLoop() {
  const [effects, setEffects] = useState<ClosedLoopEffect[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [movingId, setMovingId] = useState<number | null>(null);
  const storeId = useStoreId();

  const load = async () => {
    setLoading(true);
    try {
      const rows = await api.closedLoopEffects(storeId);
      setEffects(rows as ClosedLoopEffect[]);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [storeId]);

  const withMetrics = useMemo(() => effects.filter((e) => (e.metrics || []).length > 0), [effects]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const selected = withMetrics.find((e) => e.task_id === selectedId) || withMetrics[0] || null;

  const handleAdvance = async (e: ClosedLoopEffect) => {
    const idx = COLS.findIndex((c) => c.key === e.status);
    if (idx < 0 || idx >= COLS.length - 1) return;
    const next = COLS[idx + 1].key;
    setMovingId(e.task_id);
    try {
      await api.updateTask(e.task_id, { status: next });
      await load();
    } catch (err) {
      alert(err instanceof Error ? err.message : String(err));
    } finally {
      setMovingId(null);
    }
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="闭环跟踪" subtitle="建议 → 任务 → PDCA 状态流转与效果验证" />

      {effects.length === 0 ? (
        <AsyncState msg="暂无闭环任务" />
      ) : (
        <div className="px-6 pt-5 pb-6 space-y-3">
          {/* 看板 */}
          <div className="grid grid-cols-5 gap-3">
            {COLS.map((col) => {
              const items = effects.filter((e) => e.status === col.key);
              return (
                <div key={col.key} className="bg-bg border border-border rounded p-2.5">
                  <div className="flex items-center justify-between px-1 pb-2">
                    <span className="text-[12px] font-semibold text-ink">{col.label}</span>
                    <span className="text-[11px] text-ink-3 bg-card border border-border rounded-full px-1.5">
                      {items.length}
                    </span>
                  </div>
                  <div className="space-y-2">
                    {items.map((t) => (
                      <div key={t.task_id} className="bg-card border border-border rounded p-2.5">
                        <div className="text-[12px] font-medium text-ink leading-snug">{t.task_title}</div>
                        {t.suggestion_title && (
                          <div className="text-[11px] text-ink-3 mt-1 truncate">来自：{t.suggestion_title}</div>
                        )}
                        {t.baseline_metric && t.baseline_metric.metric && (
                          <div className="text-[11px] text-ink-3 mt-1">
                            {t.baseline_metric.metric}：基线 {t.baseline_metric.baseline} → 目标{" "}
                            {t.baseline_metric.target}
                          </div>
                        )}
                        <div className="flex items-center gap-2 mt-2">
                          <span className="text-[11px] text-ink-3">{(t.metrics || []).length} 条效果记录</span>
                          {col.key !== "cancelled" && col.key !== "verified" && (
                            <button
                              onClick={() => handleAdvance(t)}
                              disabled={movingId === t.task_id}
                              className="ml-auto inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-primary-soft text-primary text-[11px] hover:bg-primary hover:text-white disabled:opacity-60"
                              title="推进到下一状态"
                            >
                              {movingId === t.task_id ? "…" : "推进"}
                              <ChevronRight size={11} />
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                    {items.length === 0 && (
                      <div className="py-6 text-center text-[11px] text-ink-3 border border-dashed border-border rounded">
                        空
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* 效果曲线 */}
          <Card
            title="效果曲线"
            hint={
              selected
                ? `${selected.baseline_metric?.metric ?? "声量占比"} · 基线 ${selected.baseline_metric?.baseline ?? "-"} → 目标 ${selected.baseline_metric?.target ?? "-"}`
                : "选择有效果记录的任务"
            }
          >
            <div className="flex items-center gap-2 mb-3">
              <select
                value={selected?.task_id ?? ""}
                onChange={(e) => setSelectedId(Number(e.target.value))}
                className="border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary"
              >
                {(withMetrics.length ? withMetrics : effects).map((t) => (
                  <option key={t.task_id} value={t.task_id}>
                    {t.task_title}
                  </option>
                ))}
              </select>
              {selected && <StatusTag s={selected.status} />}
            </div>
            {!selected ? (
              <div className="py-10 text-center text-[12px] text-ink-3">暂无效果曲线数据</div>
            ) : (
              <EChart height={300} option={effectLine(selected)} />
            )}
          </Card>
        </div>
      )}
    </div>
  );
}

function effectLine(effect: ClosedLoopEffect): echarts.EChartsOption {
  const pts = (effect.metrics || []).filter((m) => m.share_pct != null);
  const baseline = effect.baseline_metric?.baseline;
  const target = effect.baseline_metric?.target;
  const markData: any[] = [];
  if (baseline != null) {
    markData.push({
      yAxis: baseline,
      silent: true,
      lineStyle: { color: COLORS.neg, type: "dashed", width: 1 },
      label: { formatter: `基线 ${baseline}`, color: COLORS.neg, fontSize: 10, position: "start" },
    });
  }
  if (target != null) {
    markData.push({
      yAxis: target,
      silent: true,
      lineStyle: { color: COLORS.pos, type: "dashed", width: 1 },
      label: { formatter: `目标 ${target}`, color: COLORS.pos, fontSize: 10, position: "start" },
    });
  }
  return {
    tooltip: {
      trigger: "axis",
      formatter: (p: any) =>
        `${p?.[0]?.axisValue ?? ""}<br/>占比：<b>${p?.[0]?.value ?? "-"}%</b>` +
        (p?.[0]?.data?.delta != null ? `<br/>Δ：${p[0].data.delta >= 0 ? "+" : ""}${p[0].data.delta}%点` : ""),
    },
    legend: { bottom: 0, icon: "roundRect", textStyle: { fontSize: 11, color: COLORS.text2 } },
    grid: { left: 8, right: 16, top: 16, bottom: 8, containLabel: true },
    xAxis: {
      type: "category",
      data: pts.map((m) => dayLabel(m.date)),
      boundaryGap: false,
      axisLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: COLORS.text2, fontSize: 11, formatter: "{value}%" },
      splitLine: { lineStyle: { color: COLORS.grid } },
    },
    series: [
      {
        name: "实际占比",
        type: "line",
        data: pts.map((m) => ({ value: m.share_pct, delta: m.delta })),
        smooth: true,
        symbol: "circle",
        symbolSize: 7,
        lineStyle: { color: COLORS.primary, width: 2 },
        itemStyle: { color: COLORS.primary },
        areaStyle: { color: "rgba(37,99,235,0.10)" },
        markLine: {
          silent: true,
          symbol: "none",
          data: markData,
          label: { fontSize: 10 },
        },
      },
    ],
  };
}
