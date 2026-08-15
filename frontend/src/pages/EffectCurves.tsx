/** 效果曲线页（V2-M3 F9）：按产品筛选 + 时间维度（1m/7d/custom）+ 多指标时序曲线
 * - 好评率/中评率/差评率/退货率/投诉声量占比 时序曲线
 * - 闭环任务落地日竖线（landmarks）+ 观察窗判定徽标（effect_verdict）
 * - 时效验证配置：选择任务 → 落地日/观察窗/验证指标 → POST verify
 * - localStorage 持久化 产品/时间维度 筛选偏好
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Loader2, RefreshCw } from "lucide-react";
import type * as echarts from "echarts";
import { api } from "../lib/api";
import type { ClosedLoopEffect, MetricsTrend, TrendLandmark } from "../types/api";
import { Card } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import EChart from "../components/charts/EChart";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";
import { COLORS, dayLabel } from "../lib/chartColors";
import { getFilterPrefs, setFilterPrefs } from "../lib/filterPrefs";

const METRICS = [
  { key: "good_review_rate", label: "好评率", color: COLORS.pos },
  { key: "mid_review_rate", label: "中评率", color: COLORS.amber },
  { key: "bad_review_rate", label: "差评率", color: COLORS.neg },
  { key: "return_rate", label: "退货率", color: COLORS.primary },
  { key: "complaint_rate", label: "投诉声量占比", color: "#8B5CF6" },
];

const WINDOWS = [
  { value: "", label: "全部时间" },
  { value: "1m", label: "近 1 月" },
  { value: "7d", label: "近 7 天" },
  { value: "custom", label: "自定义" },
];

const VERDICT_META: Record<string, { label: string; cls: string }> = {
  pending: { label: "待验证", cls: "bg-slate-100 text-ink-3" },
  observing: { label: "观察中", cls: "bg-amber-100 text-[#B45309]" },
  effective: { label: "已见效", cls: "bg-pos-soft text-[#16A34A]" },
  ineffective: { label: "未见效", cls: "bg-neg-soft text-neg" },
};

const inputCls =
  "h-8 px-2 rounded border border-border bg-bg text-[12px] text-ink focus:outline-none focus:border-primary";

export default function EffectCurves() {
  const storeId = useStoreId();
  const [searchParams] = useSearchParams();
  const prefs = useMemo(() => getFilterPrefs(), []);

  const [products, setProducts] = useState<{ product_id: string; product_title: string | null }[]>([]);
  const [productId, setProductId] = useState(searchParams.get("product_id") || prefs.product_id || "");
  const [window, setWindow] = useState(prefs.window || "1m");
  const [start, setStart] = useState(prefs.start || "");
  const [end, setEnd] = useState(prefs.end || "");

  const [trends, setTrends] = useState<MetricsTrend[]>([]);
  const [tasks, setTasks] = useState<ClosedLoopEffect[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const persist = (pid: string, w: string, s: string, e: string) => {
    setFilterPrefs({ product_id: pid, window: w, start: s, end: e });
  };

  const changeProduct = (v: string) => {
    setProductId(v);
    persist(v, window, start, end);
  };
  const changeWindow = (v: string) => {
    setWindow(v);
    persist(productId, v, start, end);
  };
  const changeStart = (v: string) => {
    setStart(v);
    persist(productId, window, v, end);
  };
  const changeEnd = (v: string) => {
    setEnd(v);
    persist(productId, window, start, v);
  };

  const loadTrends = useCallback(async () => {
    if (!productId) {
      setTrends([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const params: Record<string, string> = { product_id: productId, window };
      if (window === "custom") {
        if (start) params.start = start;
        if (end) params.end = end;
      }
      const rows = await Promise.all(
        METRICS.map((m) => api.metricsTrend({ ...params, metric_type: m.key })),
      );
      setTrends(rows as MetricsTrend[]);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [productId, window, start, end]);

  const loadTasks = useCallback(async () => {
    try {
      const rows = (await api.closedLoopEffects(storeId)) as ClosedLoopEffect[];
      setTasks(rows);
    } catch {
      /* ignore */
    }
  }, [storeId]);

  useEffect(() => {
    (async () => {
      try {
        const rows = (await api.products({ store_id: storeId })) as { product_id: string; product_title: string | null }[];
        setProducts(rows);
      } catch {
        setProducts([]);
      }
    })();
    loadTasks();
  }, [storeId, loadTasks]);

  useEffect(() => {
    loadTrends();
  }, [loadTrends]);

  const landmarks: TrendLandmark[] = useMemo(() => trends[0]?.landmarks || [], [trends]);
  // V2-M4 M5 数据来源标注：auto=真实数据自动计算 / na=窗口内无数据
  const dataSource: "auto" | "na" | "demo" | undefined = useMemo(
    () => trends.find((t) => t.data_source)?.data_source,
    [trends],
  );
  const allDates = useMemo(() => {
    const set = new Set<string>();
    for (const t of trends) for (const p of t.points) set.add(p.date);
    for (const lm of landmarks) set.add(lm.date);
    return Array.from(set).sort();
  }, [trends, landmarks]);

  const productTasks = useMemo(
    () => tasks.filter((t) => t.product_id === productId),
    [tasks, productId],
  );

  return (
    <div>
      <Topbar title="效果曲线" subtitle="产品指标时序 + 措施落地时间线 + 观察窗判定" />

      <div className="px-6 pt-4 flex flex-wrap items-center gap-2">
        <select className={inputCls} value={productId} onChange={(e) => changeProduct(e.target.value)} title="按产品筛选">
          <option value="">全部商品</option>
          {products.map((p) => (
            <option key={p.product_id} value={p.product_id}>{p.product_title || p.product_id}</option>
          ))}
        </select>
        <select className={inputCls} value={window} onChange={(e) => changeWindow(e.target.value)} title="时间维度">
          {WINDOWS.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
        {window === "custom" && (
          <>
            <input type="date" className={inputCls} value={start} onChange={(e) => changeStart(e.target.value)} />
            <span className="text-[11px] text-ink-3">至</span>
            <input type="date" className={inputCls} value={end} onChange={(e) => changeEnd(e.target.value)} />
          </>
        )}
        <button
          onClick={loadTrends}
          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:border-primary"
        >
          <RefreshCw size={12} /> 刷新
        </button>
      </div>

      <div className="px-6 pt-4 pb-6 space-y-3">
        {!productId ? (
          <AsyncState msg="请选择产品查看效果曲线" />
        ) : loading ? (
          <AsyncState msg="加载中…" />
        ) : error ? (
          <AsyncState msg={error} error />
        ) : (
          <>
            {/* 落地线 + 判定 */}
            <Card title="措施落地时间线与观察窗判定" hint="闭环任务落地日竖线 · 判定徽标">
              {landmarks.length === 0 ? (
                <div className="text-[12px] text-ink-3 py-2">该产品暂无已配置时效验证的闭环任务</div>
              ) : (
                <div className="space-y-2">
                  {landmarks.map((lm) => (
                    <div key={lm.task_id} className="flex items-center gap-2 text-[12px]">
                      <span className="font-medium text-ink">{lm.task_title}</span>
                      <span className="text-ink-3">落地 {dayLabel(lm.date)}</span>
                      <span className="text-ink-3">指标 {lm.effect_metric}</span>
                      <span className="text-ink-3">观察窗 {lm.effect_window_days} 天</span>
                      {lm.baseline != null && <span className="text-ink-3">基线 {lm.baseline}%</span>}
                      <VerdictBadge v={lm.effect_verdict} />
                    </div>
                  ))}
                </div>
              )}
            </Card>

            {/* 多指标曲线 */}
            <Card
              title="指标时序曲线"
              hint={
                <span className="inline-flex items-center gap-1.5">
                  {dataSource === "na" && <span className="px-1.5 py-0.5 rounded-full bg-slate-100 text-ink-3 text-[10px]">na · 窗口内无数据</span>}
                  {dataSource === "auto" && <span className="px-1.5 py-0.5 rounded-full bg-pos-soft text-[#16A34A] text-[10px]">auto · 真实数据</span>}
                  {dataSource === "demo" && <span className="px-1.5 py-0.5 rounded-full bg-amber-100 text-[#B45309] text-[10px]">demo · 演示数据</span>}
                  叠加落地竖线（虚线）
                </span>
              }
            >
              <EChart height={340} option={multiLine(trends, landmarks, allDates)} />
            </Card>

            {/* 时效验证配置 */}
            <Card title="时效验证配置" hint="为闭环任务设置 落地日 / 观察窗 / 验证指标">
              <VerifyForm tasks={productTasks} productId={productId} onDone={loadTrends} />
            </Card>
          </>
        )}
      </div>
    </div>
  );
}

/* ==================== 时效验证配置表单 ==================== */

function VerifyForm({
  tasks,
  productId,
  onDone,
}: {
  tasks: ClosedLoopEffect[];
  productId: string;
  onDone: () => void;
}) {
  const [taskId, setTaskId] = useState<number | "">("");
  const [landedDate, setLandedDate] = useState("");
  const [windowDays, setWindowDays] = useState(14);
  const [metric, setMetric] = useState("complaint_rate");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const availTasks = tasks.filter((t) => !t.measure_landed_date);

  const submit = async () => {
    if (!taskId) {
      setErr("请选择任务");
      return;
    }
    if (!landedDate) {
      setErr("请选择落地日");
      return;
    }
    setSaving(true);
    setErr(null);
    try {
      await api.verifyTask(taskId, {
        measure_landed_date: landedDate,
        effect_window_days: windowDays,
        effect_metric: metric,
      });
      setTaskId("");
      setLandedDate("");
      onDone();
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="flex items-end gap-3 flex-wrap">
      <div>
        <div className="text-[11px] font-semibold text-ink-2 mb-1">闭环任务</div>
        <select
          className={inputCls}
          value={taskId}
          onChange={(e) => setTaskId(e.target.value ? Number(e.target.value) : "")}
        >
          <option value="">选择任务…</option>
          {(availTasks.length ? availTasks : tasks).map((t) => (
            <option key={t.task_id} value={t.task_id}>
              {t.task_title}{t.measure_landed_date ? `（已配置 ${t.measure_landed_date}）` : ""}
            </option>
          ))}
        </select>
      </div>
      <div>
        <div className="text-[11px] font-semibold text-ink-2 mb-1">落地日</div>
        <input type="date" className={inputCls} value={landedDate} onChange={(e) => setLandedDate(e.target.value)} />
      </div>
      <div>
        <div className="text-[11px] font-semibold text-ink-2 mb-1">观察窗</div>
        <select className={inputCls} value={windowDays} onChange={(e) => setWindowDays(Number(e.target.value))}>
          <option value={7}>7 天</option>
          <option value={14}>14 天</option>
          <option value={30}>30 天</option>
        </select>
      </div>
      <div>
        <div className="text-[11px] font-semibold text-ink-2 mb-1">验证指标</div>
        <select className={inputCls} value={metric} onChange={(e) => setMetric(e.target.value)}>
          <option value="complaint_rate">投诉声量占比</option>
          <option value="return_rate">退货率</option>
          <option value="good_review_rate">好评率</option>
          <option value="topic_share">主题声量占比</option>
        </select>
      </div>
      <button
        onClick={submit}
        disabled={saving}
        className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-primary text-white text-[12px] hover:bg-primary-hover disabled:opacity-60"
      >
        {saving && <Loader2 size={13} className="animate-spin" />}
        生成基线并启动观察
      </button>
      {err && <div className="text-[12px] text-neg w-full">{err}</div>}
      {availTasks.length === 0 && tasks.length > 0 && (
        <div className="text-[11px] text-ink-3 w-full">该产品任务均已配置时效验证；如需调整请直接调用 verify 接口覆盖。</div>
      )}
      {productId && tasks.length === 0 && (
        <div className="text-[11px] text-ink-3 w-full">该产品暂无闭环任务</div>
      )}
    </div>
  );
}

/* ==================== 多指标曲线 ==================== */

function multiLine(trends: MetricsTrend[], landmarks: TrendLandmark[], allDates: string[]): echarts.EChartsOption {
  const dateIndex = (d: string) => allDates.indexOf(d);

  const series = METRICS.map((m) => {
    const t = trends.find((x) => x.metric === m.key);
    const byDate = new Map<string, number | null>();
    for (const p of t?.points || []) byDate.set(p.date, p.value);
    return {
      name: m.label,
      type: "line" as const,
      data: allDates.map((d) => (byDate.has(d) ? byDate.get(d) : null)),
      smooth: true,
      connectNulls: false,
      symbol: "circle",
      symbolSize: 4,
      lineStyle: { width: 2, color: m.color },
      itemStyle: { color: m.color },
    };
  });

  // 落地线竖线
  const markLineData = landmarks.map((lm) => ({
    xAxis: dateIndex(lm.date),
    silent: true,
    lineStyle: { color: COLORS.amber, type: "dashed", width: 1.5 },
    label: {
      formatter: `落地 ${dayLabel(lm.date)}`,
      color: COLORS.amber,
      fontSize: 10,
      position: "end",
    },
  }));

  if (series.length > 0 && markLineData.length > 0) {
    (series[0] as any).markLine = { silent: true, symbol: "none", data: markLineData };
  }

  return {
    tooltip: { trigger: "axis", valueFormatter: (v: any) => (v == null ? "-" : `${v}%`) },
    legend: { bottom: 0, icon: "roundRect", textStyle: { fontSize: 11, color: COLORS.text2 } },
    grid: { left: 8, right: 16, top: 20, bottom: 8, containLabel: true },
    xAxis: {
      type: "category",
      data: allDates.map(dayLabel),
      boundaryGap: false,
      axisLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: COLORS.text2, fontSize: 11, formatter: "{value}%" },
      splitLine: { lineStyle: { color: COLORS.grid } },
    },
    series,
  };
}

function VerdictBadge({ v }: { v: string | null | undefined }) {
  const meta = VERDICT_META[v || "pending"] || VERDICT_META.pending;
  return <span className={`px-2 py-0.5 rounded-full text-[11px] whitespace-nowrap ${meta.cls}`}>{meta.label}</span>;
}
