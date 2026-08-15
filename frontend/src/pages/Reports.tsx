/** 报告中心页：报告列表 + 生成表单 + 预览（narrative + 图表）+ 导出 */

import { useEffect, useState } from "react";
import type * as echarts from "echarts";
import { FileText, Download, Loader2, RefreshCw } from "lucide-react";
import { api, exportUrl } from "../lib/api";
import type { ReportDetail, ReportItem } from "../types/api";
import { Card, Badge, PriorityTag, StatusTag } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import EChart from "../components/charts/EChart";
import Topbar from "../components/layout/Topbar";
import { COLORS, CATEGORY, normalizeSentiment } from "../lib/chartColors";

const REPORT_TYPE_LABEL: Record<string, string> = {
  weekly: "周报",
  monthly: "月报",
};

export default function Reports() {
  const [list, setList] = useState<ReportItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [reportType, setReportType] = useState("weekly");
  const [title, setTitle] = useState("");
  const [periodStart, setPeriodStart] = useState("");
  const [periodEnd, setPeriodEnd] = useState("");
  const [generating, setGenerating] = useState(false);

  const [detail, setDetail] = useState<ReportDetail | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const loadList = async () => {
    setLoading(true);
    try {
      const rows = await api.reports();
      setList(rows as ReportItem[]);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadList();
  }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    try {
      const body: Record<string, string> = { report_type: reportType };
      if (title.trim()) body.title = title.trim();
      if (periodStart) body.period_start = periodStart;
      if (periodEnd) body.period_end = periodEnd;
      const d = await api.generateReport(body);
      setDetail(d as ReportDetail);
      await loadList();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setGenerating(false);
    }
  };

  const handleOpen = async (id: number) => {
    setLoadingDetail(true);
    try {
      const d = await api.report(id);
      setDetail(d as ReportDetail);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoadingDetail(false);
    }
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="报告中心" subtitle="自动生成周报 / 月报，支持 PPT / PDF 导出" />

      <div className="px-6 pt-5 pb-6 space-y-3">
        {/* 生成表单 */}
        <Card title="生成新报告">
          <div className="flex items-end gap-3">
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">报告类型</div>
              <select
                value={reportType}
                onChange={(e) => setReportType(e.target.value)}
                className="border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary"
              >
                <option value="weekly">周报</option>
                <option value="monthly">月报</option>
              </select>
            </div>
            <div className="flex-1">
              <div className="text-[11px] font-semibold text-ink-2 mb-1">报告标题（可选）</div>
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="留空则自动生成"
                className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary"
              />
            </div>
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">开始日期</div>
              <input
                type="date"
                value={periodStart}
                onChange={(e) => setPeriodStart(e.target.value)}
                className="border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary"
              />
            </div>
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">结束日期</div>
              <input
                type="date"
                value={periodEnd}
                onChange={(e) => setPeriodEnd(e.target.value)}
                className="border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary"
              />
            </div>
            <button
              onClick={handleGenerate}
              disabled={generating}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded bg-primary text-white text-[12px] hover:bg-primary-hover disabled:opacity-60"
            >
              {generating ? <Loader2 size={14} className="animate-spin" /> : <RefreshCw size={14} />}
              生成报告
            </button>
          </div>
          <div className="text-[11px] text-ink-3 mt-2">AI 撰写叙事 + 聚合数据，生成后可导出 PPT / PDF。</div>
        </Card>

        {/* 报告列表 */}
        <Card title="历史报告" hint={`共 ${list.length} 份`}>
          {list.length === 0 ? (
            <div className="py-8 text-center text-[12px] text-ink-3">暂无报告，请先生成</div>
          ) : (
            <div className="space-y-1.5">
              {list.map((r) => (
                <div
                  key={r.id}
                  className={`flex items-center gap-3 px-3 py-2 rounded border cursor-pointer hover:border-primary ${
                    detail?.id === r.id ? "border-primary bg-primary-soft" : "border-border"
                  }`}
                  onClick={() => handleOpen(r.id)}
                >
                  <FileText size={15} className="text-primary shrink-0" />
                  <div className="min-w-0 flex-1">
                    <div className="text-[12px] text-ink font-medium truncate">{r.title}</div>
                    <div className="text-[11px] text-ink-3">
                      {REPORT_TYPE_LABEL[r.report_type] || r.report_type} · {r.period_start} ~ {r.period_end}
                    </div>
                  </div>
                  <StatusTag s={r.status} />
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* 预览 */}
        {detail && (
          <Card title={detail.title} hint={`报告 #${detail.id}`}>
            {loadingDetail ? (
              <div className="py-8 text-center text-[12px] text-ink-3">加载中…</div>
            ) : (
              <div className="space-y-4">
                {/* 导出 */}
                <div className="flex items-center gap-2">
                  <span className="text-[12px] text-ink-2">导出：</span>
                  <a
                    href={exportUrl(detail.id, "pptx")}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:border-primary hover:text-primary"
                  >
                    <Download size={13} />
                    PPT
                  </a>
                  <a
                    href={exportUrl(detail.id, "pdf")}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:border-primary hover:text-primary"
                  >
                    <Download size={13} />
                    PDF
                  </a>
                </div>

                {/* 叙事 */}
                <div className="bg-bg border border-border rounded p-4">
                  <div className="text-[11px] font-semibold text-ink-3 mb-1.5">AI 叙事摘要</div>
                  <div className="text-[13px] text-ink leading-relaxed whitespace-pre-wrap">{detail.narrative}</div>
                </div>

                <ReportBody detail={detail} />
              </div>
            )}
          </Card>
        )}
      </div>
    </div>
  );
}

function ReportBody({ detail }: { detail: ReportDetail }) {
  const d = detail.data;
  return (
    <div className="grid grid-cols-2 gap-4">
      {/* 品类声量 */}
      <Card title="品类声量" hint={`总原声 ${d.total_voices}`}>
        <EChart height={220} option={perProductBar(d.per_product)} />
      </Card>

      {/* 主题排行 */}
      <Card title="Top 主题" hint="按声量排序">
        {d.top_topics.length === 0 ? (
          <div className="py-8 text-center text-[12px] text-ink-3">无主题数据</div>
        ) : (
          <div className="space-y-2.5">
            {d.top_topics.map((t) => {
              const s = normalizeSentiment(t.sentiment_dist);
              const total = s.positive + s.neutral + s.negative || 1;
              return (
                <div key={t.name}>
                  <div className="flex items-center gap-2">
                    <span className="text-[12px] text-ink truncate">{t.name}</span>
                    <Badge tone="gray">{t.category}</Badge>
                    <span className="ml-auto text-[11px] text-ink-3">
                      {t.voice_count} · {t.share_pct}%
                    </span>
                  </div>
                  <div className="flex h-[6px] rounded overflow-hidden mt-1">
                    <div style={{ width: `${(s.positive / total) * 100}%`, background: COLORS.pos }} />
                    <div style={{ width: `${(s.neutral / total) * 100}%`, background: COLORS.neutral }} />
                    <div style={{ width: `${(s.negative / total) * 100}%`, background: COLORS.neg }} />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Card>

      {/* 建议摘要 */}
      <Card title="改进建议摘要" hint="本次报告建议">
        {d.suggestions.length === 0 ? (
          <div className="py-8 text-center text-[12px] text-ink-3">无建议数据</div>
        ) : (
          <div className="space-y-2">
            {d.suggestions.slice(0, 6).map((s, i) => (
              <div key={i} className="flex items-start gap-2 border-b border-border/60 pb-2">
                <div className="min-w-0 flex-1">
                  <div className="text-[12px] text-ink truncate">{s.title}</div>
                  <div className="text-[11px] text-ink-3 truncate mt-0.5">{(s.measures || []).join("；")}</div>
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  <PriorityTag p={s.priority} />
                  <StatusTag s={s.status} />
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      {/* 体验指标（V2-M4 M5） */}
      <Card title="体验指标" hint="好评率 / 退货率（双轨度量）">
        {!d.experience_metrics ? (
          <div className="py-8 text-center text-[12px] text-ink-3">该报告无体验指标</div>
        ) : (
          <div className="space-y-3">
            <div className="bg-bg border border-border rounded p-3">
              <div className="text-[11px] font-semibold text-ink-2 mb-1.5">好评率（评价类原声 4-5 星）</div>
              {d.experience_metrics.rated_count === 0 ? (
                <div className="text-[12px] text-ink-3">暂无评价数据</div>
              ) : (
                <>
                  <div className="flex items-baseline gap-3">
                    <span className="text-[24px] font-bold text-pos">
                      {d.experience_metrics.good_review_rate != null ? `${d.experience_metrics.good_review_rate}%` : "-"}
                    </span>
                    <span className="text-[11px] text-ink-3">
                      样本 {d.experience_metrics.rated_count} · 中评 {d.experience_metrics.mid_review_rate ?? "-"}% · 差评 {d.experience_metrics.bad_review_rate ?? "-"}%
                    </span>
                  </div>
                </>
              )}
            </div>
            <div className="bg-bg border border-border rounded p-3">
              <div className="text-[11px] font-semibold text-ink-2 mb-1.5">退货率（订单 refunded/total）</div>
              {d.experience_metrics.order_total === 0 ? (
                <div className="text-[12px] text-ink-3">暂无订单数据</div>
              ) : (
                <>
                  <div className="flex items-baseline gap-3">
                    <span className="text-[24px] font-bold text-neg">
                      {d.experience_metrics.return_rate != null ? `${d.experience_metrics.return_rate}%` : "-"}
                    </span>
                    <span className="text-[11px] text-ink-3">
                      {d.experience_metrics.refunded_count}/{d.experience_metrics.order_total} 单 · 含退款中 {d.experience_metrics.return_rate_with_pending ?? "-"}%
                    </span>
                  </div>
                </>
              )}
            </div>
          </div>
        )}
      </Card>

      {/* 闭环效果 */}
      <Card title="闭环效果" hint="各任务相对基线变化">
        <div className="flex flex-wrap gap-1.5 mb-3">
          {Object.entries(d.closed_loop.status_counts).map(([k, v]) => (
            <Badge key={k} tone={k === "done" || k === "verified" ? "green" : "gray"}>
              {statusLabel(k)} {v}
            </Badge>
          ))}
        </div>
        {d.closed_loop.task_effects.length === 0 ? (
          <div className="py-8 text-center text-[12px] text-ink-3">暂无任务效果数据</div>
        ) : (
          <div className="space-y-2">
            {d.closed_loop.task_effects.map((t, i) => (
              <div key={i} className="flex items-center gap-2 text-[12px]">
                <span className="text-ink-2 truncate">{t.task_title}</span>
                <StatusTag s={t.status} />
                <span
                  className={`ml-auto font-semibold ${
                    (t.delta ?? 0) >= 0 ? "text-pos" : "text-neg"
                  }`}
                >
                  {(t.delta ?? 0) >= 0 ? "+" : ""}
                  {t.delta ?? "-"}%点
                </span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

function statusLabel(s: string): string {
  const map: Record<string, string> = {
    open: "待处理",
    in_progress: "进行中",
    done: "已完成",
    verified: "已验证",
    cancelled: "已取消",
    draft: "草稿",
  };
  return map[s] || s;
}

function perProductBar(
  rows: { product_id: string; product_title: string; count: number }[]
): echarts.EChartsOption {
  return {
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, formatter: "{b}<br/>{c} 条" },
    grid: { left: 8, right: 24, top: 8, bottom: 8, containLabel: true },
    xAxis: {
      type: "value",
      splitLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "category",
      data: rows.map((r) => r.product_title || r.product_id).reverse(),
      inverse: true,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: COLORS.text, fontSize: 11, width: 90, overflow: "truncate" },
    },
    series: [
      {
        type: "bar",
        data: rows
          .map((r, i) => ({ value: r.count, itemStyle: { color: CATEGORY[i % CATEGORY.length], borderRadius: [0, 3, 3, 0] } }))
          .reverse(),
        barWidth: 12,
        label: { show: true, position: "right", color: COLORS.text2, fontSize: 11, formatter: "{c}" },
      },
    ],
  };
}
