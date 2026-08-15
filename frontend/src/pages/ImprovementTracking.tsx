/** 改进跟踪页（V2-M3 F8）：改进建议 + 闭环跟踪 同一功能两视图
 * - 列表视图：分页/搜索/筛选 + 点击行模态框（详情 + 状态流转 + 编辑）
 * - 流程视图：闭环任务看板（PDCA）+ 效果曲线入口（跳转效果曲线页）
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import type * as echarts from "echarts";
import {
  ChevronLeft, ChevronRight, ClipboardList, ExternalLink, FileText, Loader2,
  Pencil, Play, Search, Sparkles, X,
} from "lucide-react";
import { api } from "../lib/api";
import type { ClosedLoopEffect, Suggestion, SuggestionPage } from "../types/api";
import { Badge, Card, PriorityTag, StatusTag } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import EChart from "../components/charts/EChart";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";
import { COLORS, dayLabel } from "../lib/chartColors";

const SUG_FLOW = ["draft", "reviewed", "approved", "implemented", "closed"];
const PAGE_SIZE = 10;

export default function ImprovementTracking({ defaultView = "list" }: { defaultView?: "list" | "flow" }) {
  const [view, setView] = useState<"list" | "flow">(defaultView);

  return (
    <div>
      <Topbar title="改进跟踪" subtitle="改进建议 + 闭环跟踪 · 同功能两视图（列表 / 流程）" />

      <div className="px-6 pt-4">
        <div className="inline-flex items-center gap-1 bg-bg border border-border rounded p-1">
          <button
            onClick={() => setView("list")}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-[12px] ${
              view === "list" ? "bg-primary text-white" : "text-ink-2 hover:text-primary"
            }`}
          >
            <FileText size={13} /> 列表视图
          </button>
          <button
            onClick={() => setView("flow")}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-[12px] ${
              view === "flow" ? "bg-primary text-white" : "text-ink-2 hover:text-primary"
            }`}
          >
            <ClipboardList size={13} /> 流程视图
          </button>
        </div>
      </div>

      {view === "list" ? <ListView /> : <FlowView />}
    </div>
  );
}

/* ==================== 列表视图 ==================== */

function ListView() {
  const storeId = useStoreId();
  const [rows, setRows] = useState<Suggestion[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const [qInput, setQInput] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [productId, setProductId] = useState("");
  const [products, setProducts] = useState<{ product_id: string; product_title: string | null }[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<Suggestion | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = (await api.suggestions({
        store_id: storeId,
        q,
        status,
        priority,
        product_id: productId,
        page,
        page_size: PAGE_SIZE,
      })) as SuggestionPage;
      setRows(res.items);
      setTotal(res.total);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [storeId, q, status, priority, productId, page]);

  useEffect(() => {
    load();
  }, [load]);

  useEffect(() => {
    (async () => {
      try {
        const rows = (await api.products({ store_id: storeId })) as { product_id: string; product_title: string | null }[];
        setProducts(rows);
      } catch {
        setProducts([]);
      }
    })();
  }, [storeId]);

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));

  const applySearch = () => {
    setPage(1);
    setQ(qInput.trim());
  };

  const resetFilters = () => {
    setQInput("");
    setQ("");
    setStatus("");
    setPriority("");
    setProductId("");
    setPage(1);
  };

  const handleConfirm = async (s: Suggestion) => {
    try {
      await api.confirmSuggestion(s.id);
      await load();
    } catch (e) {
      alert(e instanceof Error ? e.message : String(e));
    }
  };

  const inputCls =
    "h-8 px-2 rounded border border-border bg-bg text-[12px] text-ink focus:outline-none focus:border-primary";

  if (error) return <AsyncState msg={error} error />;

  return (
    <div className="px-6 pt-4 pb-6">
      {/* 筛选栏 */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative">
          <Search size={13} className="absolute left-2 top-1/2 -translate-y-1/2 text-ink-3" />
          <input
            value={qInput}
            onChange={(e) => setQInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && applySearch()}
            placeholder="搜索标题 / 问题描述…"
            className={`${inputCls} pl-7 w-56`}
          />
        </div>
        <select className={inputCls} value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} title="状态筛选">
          <option value="">全部状态</option>
          {SUG_FLOW.map((s) => (
            <option key={s} value={s}>{s}</option>
          ))}
        </select>
        <select className={inputCls} value={priority} onChange={(e) => { setPriority(e.target.value); setPage(1); }} title="优先级筛选">
          <option value="">全部优先级</option>
          <option value="P0">P0</option>
          <option value="P1">P1</option>
          <option value="P2">P2</option>
        </select>
        <select className={inputCls} value={productId} onChange={(e) => { setProductId(e.target.value); setPage(1); }} title="按商品筛选">
          <option value="">全部商品</option>
          {products.map((p) => (
            <option key={p.product_id} value={p.product_id}>{p.product_title || p.product_id}</option>
          ))}
        </select>
        <button onClick={applySearch} className="px-2.5 py-1.5 rounded bg-primary text-white text-[12px] hover:bg-primary-hover">
          搜索
        </button>
        <button onClick={resetFilters} className="px-2.5 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:border-primary">
          重置
        </button>
        <span className="ml-auto text-[11px] text-ink-3">共 {total} 条</span>
      </div>

      {/* 列表 */}
      {loading ? (
        <div className="pt-10"><AsyncState msg="加载中…" /></div>
      ) : rows.length === 0 ? (
        <div className="pt-10"><AsyncState msg="暂无建议，请先运行建议生成" /></div>
      ) : (
        <div className="mt-4 bg-card border border-border rounded">
          <table className="w-full text-[12px]">
            <thead>
              <tr className="text-left text-[11px] text-ink-3 border-b border-border">
                <th className="py-2.5 pl-4 pr-3 font-medium">标题</th>
                <th className="py-2.5 pr-3 font-medium">产品</th>
                <th className="py-2.5 pr-3 font-medium">优先级</th>
                <th className="py-2.5 pr-3 font-medium">状态</th>
                <th className="py-2.5 pr-3 font-medium">来源</th>
                <th className="py-2.5 pr-4 font-medium text-right">操作</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((s) => (
                <tr key={s.id} className="border-b border-border/60 hover:bg-bg">
                  <td className="py-2.5 pl-4 pr-3">
                    <button
                      onClick={() => setEditing(s)}
                      className="text-ink font-medium text-left hover:text-primary hover:underline max-w-[320px] truncate block"
                    >
                      {s.title}
                    </button>
                  </td>
                  <td className="py-2.5 pr-3 text-ink-2 max-w-[120px] truncate">{s.product_id || "-"}</td>
                  <td className="py-2.5 pr-3"><PriorityTag p={s.priority || "P2"} /></td>
                  <td className="py-2.5 pr-3"><StatusTag s={s.status || "draft"} /></td>
                  <td className="py-2.5 pr-3">
                    <Badge tone={s.source === "manual" ? "amber" : "blue"}>
                      {s.source === "manual" ? "人工" : "AI"}
                      {s.is_human_edited && "·已编辑"}
                    </Badge>
                  </td>
                  <td className="py-2.5 pr-4">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        onClick={() => setEditing(s)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded border border-border text-[11px] text-ink-2 hover:border-primary hover:text-primary"
                      >
                        <Pencil size={12} /> 详情
                      </button>
                      <button
                        onClick={() => handleConfirm(s)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded bg-primary text-white text-[11px] hover:bg-primary-hover"
                        title="推进到下一状态"
                      >
                        <Play size={12} /> 流转
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* 分页 */}
      {total > PAGE_SIZE && (
        <div className="flex items-center justify-center gap-3 mt-4">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page <= 1}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:border-primary disabled:opacity-50"
          >
            <ChevronLeft size={13} /> 上一页
          </button>
          <span className="text-[12px] text-ink-2">第 {page} / {totalPages} 页</span>
          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page >= totalPages}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:border-primary disabled:opacity-50"
          >
            下一页 <ChevronRight size={13} />
          </button>
        </div>
      )}

      {editing && (
        <SuggestionModal
          sug={editing}
          onClose={() => setEditing(null)}
          onSaved={async () => {
            setEditing(null);
            await load();
          }}
        />
      )}
    </div>
  );
}

/* ==================== 建议模态框（详情 + 状态流转 + 编辑） ==================== */

function SuggestionModal({
  sug,
  onClose,
  onSaved,
}: {
  sug: Suggestion;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [title, setTitle] = useState(sug.title ?? "");
  const [problemDesc, setProblemDesc] = useState(sug.problem_desc ?? "");
  const [rootCause, setRootCause] = useState(sug.root_cause_hypothesis ?? "");
  const [measures, setMeasures] = useState((sug.measures ?? []).join("\n"));
  const [benefit, setBenefit] = useState(sug.expected_benefit ?? "");
  const [depts, setDepts] = useState((sug.involved_departments ?? []).join("\n"));
  const [priority, setPriority] = useState(sug.priority ?? "P2");
  const [status, setStatus] = useState(sug.status ?? "draft");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const splitLines = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);
  const qt = sug.quantified_target || {};

  const handleSave = async (withStatus: boolean) => {
    setSaving(true);
    setErr(null);
    try {
      const body: any = {
        title: title.trim(),
        problem_desc: problemDesc.trim(),
        root_cause_hypothesis: rootCause.trim(),
        measures: splitLines(measures),
        expected_benefit: benefit.trim(),
        involved_departments: splitLines(depts),
        priority,
      };
      if (withStatus) body.status = status;
      await api.updateSuggestion(sug.id, body);
      onSaved();
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  const handleAdvance = async () => {
    const idx = SUG_FLOW.indexOf(status);
    if (idx < SUG_FLOW.length - 1) {
      await handleSaveWithStatus(SUG_FLOW[idx + 1]);
    }
  };

  const handleSaveWithStatus = async (st: string) => {
    setSaving(true);
    setErr(null);
    try {
      await api.updateSuggestion(sug.id, {
        title: title.trim(),
        problem_desc: problemDesc.trim(),
        root_cause_hypothesis: rootCause.trim(),
        measures: splitLines(measures),
        expected_benefit: benefit.trim(),
        involved_departments: splitLines(depts),
        priority,
        status: st,
      });
      onSaved();
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  const flowIdx = SUG_FLOW.indexOf(status);

  return (
    <div className="fixed inset-0 z-50 bg-black/30 flex items-center justify-center p-6" onClick={onClose}>
      <div
        className="bg-card border border-border rounded-lg shadow-xl w-full max-w-3xl max-h-[92vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 px-5 py-3.5 border-b border-border">
          <Sparkles size={15} className="text-primary" />
          <span className="font-semibold text-ink text-[14px]">建议详情 / 状态流转</span>
          <StatusTag s={status} />
          <Badge tone={sug.source === "manual" ? "amber" : "blue"}>
            {sug.source === "manual" ? "人工编辑" : "AI 生成"}
          </Badge>
          <button onClick={onClose} className="ml-auto text-ink-3 hover:text-ink"><X size={16} /></button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
          {/* 状态流转 */}
          <div className="bg-bg border border-border rounded p-3">
            <div className="text-[11px] font-semibold text-ink-2 mb-2">状态流转（闭环任务自动同步）</div>
            <div className="flex items-center gap-1 flex-wrap">
              {SUG_FLOW.map((s, i) => (
                <button
                  key={s}
                  onClick={() => setStatus(s)}
                  disabled={saving}
                  className={`px-2 py-1 rounded text-[11px] border ${
                    i === flowIdx
                      ? "bg-primary text-white border-primary"
                      : i < flowIdx
                      ? "bg-pos-soft text-[#16A34A] border-pos-soft"
                      : "bg-card border-border text-ink-3 hover:border-primary"
                  }`}
                >
                  {s}
                </button>
              ))}
              <button
                onClick={handleAdvance}
                disabled={saving || flowIdx >= SUG_FLOW.length - 1}
                className="ml-2 inline-flex items-center gap-1 px-2 py-1 rounded bg-primary text-white text-[11px] hover:bg-primary-hover disabled:opacity-50"
              >
                <Play size={11} /> 推进
              </button>
            </div>
          </div>

          {/* 详情：证据原声 / 量化目标 / 优先级依据 */}
          <div className="grid grid-cols-3 gap-3">
            <div className="bg-bg border border-border rounded p-3">
              <div className="text-[11px] font-semibold text-ink-2 mb-1.5">证据原声（{sug.evidence_texts?.length ?? 0}）</div>
              <div className="space-y-1.5 max-h-32 overflow-y-auto">
                {(sug.evidence_texts ?? []).slice(0, 6).map((ev, i) => (
                  <div key={i} className="text-[11px] text-ink-2 leading-snug bg-card border border-border rounded px-2 py-1">
                    <span className="text-ink-3">#{ev.voice_id}</span> {ev.text}
                  </div>
                ))}
                {!sug.evidence_texts?.length && <div className="text-[11px] text-ink-3">无原声引用</div>}
              </div>
            </div>
            <div className="bg-bg border border-border rounded p-3">
              <div className="text-[11px] font-semibold text-ink-2 mb-1.5">量化目标</div>
              <div className="text-[12px] text-ink leading-snug">
                {qt.metric ? (
                  <>
                    <div>指标：{qt.metric}</div>
                    <div>基线：{qt.baseline ?? "-"}</div>
                    <div>目标：{qt.target ?? "-"}</div>
                  </>
                ) : (
                  <span className="text-ink-3">未设置</span>
                )}
              </div>
            </div>
            <div className="bg-bg border border-border rounded p-3">
              <div className="text-[11px] font-semibold text-ink-2 mb-1.5">优先级依据</div>
              <div className="space-y-1">
                <div className="flex items-center gap-1.5"><PriorityTag p={priority || "P2"} /></div>
                {depts.trim() && <div className="text-[11px] text-ink-2">部门：{splitLines(depts).join(" / ")}</div>}
                {benefit.trim() && <div className="text-[11px] text-ink-2 leading-snug">预期收益：{benefit}</div>}
              </div>
            </div>
          </div>

          {/* 编辑表单 */}
          <div className="border-t border-border pt-3.5 space-y-3.5">
            <div className="text-[11px] font-semibold text-ink-2">编辑建议（保存后标记「人工编辑」）</div>
            <Field label="标题">
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary"
              />
            </Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="问题描述（AI）">
                <textarea
                  value={problemDesc}
                  onChange={(e) => setProblemDesc(e.target.value)}
                  rows={3}
                  className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary resize-none"
                />
              </Field>
              <Field label="根因假设（AI）">
                <textarea
                  value={rootCause}
                  onChange={(e) => setRootCause(e.target.value)}
                  rows={3}
                  className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary resize-none"
                />
              </Field>
            </div>
            <Field label="改进措施（每行一条）" ai>
              <textarea
                value={measures}
                onChange={(e) => setMeasures(e.target.value)}
                rows={4}
                className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary resize-none"
              />
            </Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="预期收益（AI）">
                <textarea
                  value={benefit}
                  onChange={(e) => setBenefit(e.target.value)}
                  rows={2}
                  className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary resize-none"
                />
              </Field>
              <Field label="涉及部门（每行一个）" ai>
                <textarea
                  value={depts}
                  onChange={(e) => setDepts(e.target.value)}
                  rows={2}
                  className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary resize-none"
                />
              </Field>
            </div>
            <Field label="优先级">
              <select
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                className="border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary"
              >
                <option value="P0">P0 · 最高</option>
                <option value="P1">P1 · 高</option>
                <option value="P2">P2 · 中</option>
              </select>
            </Field>
            {err && <div className="text-[12px] text-neg">{err}</div>}
          </div>
        </div>

        <div className="flex items-center gap-2 px-5 py-3.5 border-t border-border">
          <button
            onClick={onClose}
            className="px-3 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:bg-bg"
          >
            取消
          </button>
          <button
            onClick={() => handleSave(false)}
            disabled={saving}
            className="ml-auto px-3.5 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:border-primary disabled:opacity-60"
          >
            {saving ? <Loader2 size={13} className="animate-spin inline" /> : "仅保存编辑"}
          </button>
          <button
            onClick={() => handleSave(true)}
            disabled={saving}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-primary text-white text-[12px] hover:bg-primary-hover disabled:opacity-60"
          >
            {saving && <Loader2 size={13} className="animate-spin" />}
            保存并应用状态
          </button>
        </div>
      </div>
    </div>
  );
}

/* ==================== 流程视图（闭环跟踪看板 + 效果曲线入口） ==================== */

const TASK_COLS = [
  { key: "open", label: "待处理" },
  { key: "in_progress", label: "进行中" },
  { key: "done", label: "已完成" },
  { key: "verified", label: "已验证" },
  { key: "cancelled", label: "已取消" },
];

function FlowView() {
  const navigate = useNavigate();
  const [effects, setEffects] = useState<ClosedLoopEffect[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [movingId, setMovingId] = useState<number | null>(null);
  const storeId = useStoreId();

  const load = useCallback(async () => {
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
  }, [storeId]);

  useEffect(() => {
    load();
  }, [load]);

  const withMetrics = useMemo(() => effects.filter((e) => (e.metrics || []).length > 0), [effects]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const selected = withMetrics.find((e) => e.task_id === selectedId) || withMetrics[0] || null;

  const handleAdvance = async (e: ClosedLoopEffect) => {
    const idx = TASK_COLS.findIndex((c) => c.key === e.status);
    if (idx < 0 || idx >= TASK_COLS.length - 1) return;
    const next = TASK_COLS[idx + 1].key;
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
    <div className="px-6 pt-4 pb-6 space-y-3">
      {effects.length === 0 ? (
        <AsyncState msg="暂无闭环任务" />
      ) : (
        <>
          <div className="grid grid-cols-5 gap-3">
            {TASK_COLS.map((col) => {
              const items = effects.filter((e) => e.status === col.key);
              return (
                <div key={col.key} className="bg-bg border border-border rounded p-2.5">
                  <div className="flex items-center justify-between px-1 pb-2">
                    <span className="text-[12px] font-semibold text-ink">{col.label}</span>
                    <span className="text-[11px] text-ink-3 bg-card border border-border rounded-full px-1.5">{items.length}</span>
                  </div>
                  <div className="space-y-2">
                    {items.map((t) => (
                      <div key={t.task_id} className="bg-card border border-border rounded p-2.5">
                        <div className="flex items-start gap-1.5">
                          <div className="text-[12px] font-medium text-ink leading-snug">{t.task_title}</div>
                          {t.effect_verdict && t.effect_verdict !== "pending" && <VerdictBadge v={t.effect_verdict} />}
                        </div>
                        {t.suggestion_title && (
                          <div className="text-[11px] text-ink-3 mt-1 truncate">来自：{t.suggestion_title}</div>
                        )}
                        {t.baseline_metric?.metric && (
                          <div className="text-[11px] text-ink-3 mt-1">
                            {t.baseline_metric.metric}：基线 {t.baseline_metric.baseline ?? "-"} → 目标 {t.baseline_metric.target ?? "-"}
                          </div>
                        )}
                        <div className="flex items-center gap-2 mt-2">
                          <span className="text-[11px] text-ink-3">{(t.metrics || []).length} 条效果记录</span>
                          {t.data_source === "demo" && (
                            <span className="px-1.5 py-0.5 rounded-full bg-amber-100 text-[#B45309] text-[10px]" title="demo 演示数据，非真实回测">
                              demo
                            </span>
                          )}
                          {t.data_source === "auto" && (
                            <span className="px-1.5 py-0.5 rounded-full bg-pos-soft text-[#16A34A] text-[10px]" title="真实数据自动回测">
                              auto
                            </span>
                          )}
                          <button
                            onClick={() => navigate(`/effects?product_id=${encodeURIComponent(t.product_id || "")}&task_id=${t.task_id}`)}
                            className="ml-auto inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-pos-soft text-[#16A34A] text-[11px] hover:bg-[#16A34A] hover:text-white"
                            title="进入效果曲线页"
                          >
                            效果曲线 <ExternalLink size={10} />
                          </button>
                          {col.key !== "cancelled" && col.key !== "verified" && (
                            <button
                              onClick={() => handleAdvance(t)}
                              disabled={movingId === t.task_id}
                              className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-primary-soft text-primary text-[11px] hover:bg-primary hover:text-white disabled:opacity-60"
                              title="推进到下一状态"
                            >
                              {movingId === t.task_id ? "…" : "推进"} <ChevronRight size={11} />
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                    {items.length === 0 && (
                      <div className="py-6 text-center text-[11px] text-ink-3 border border-dashed border-border rounded">空</div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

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
                  <option key={t.task_id} value={t.task_id}>{t.task_title}</option>
                ))}
              </select>
              {selected && <StatusTag s={selected.status} />}
              {selected?.effect_verdict && <VerdictBadge v={selected.effect_verdict} />}
            </div>
            {!selected ? (
              <div className="py-10 text-center text-[12px] text-ink-3">暂无效果曲线数据</div>
            ) : (
              <EChart height={300} option={effectLine(selected)} />
            )}
          </Card>
        </>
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
        markLine: { silent: true, symbol: "none", data: markData, label: { fontSize: 10 } },
      },
    ],
  };
}

function VerdictBadge({ v }: { v: string }) {
  const map: Record<string, string> = {
    pending: "bg-slate-100 text-ink-3",
    observing: "bg-amber-100 text-[#B45309]",
    effective: "bg-pos-soft text-[#16A34A]",
    ineffective: "bg-neg-soft text-neg",
  };
  const label: Record<string, string> = {
    pending: "待验证", observing: "观察中", effective: "已见效", ineffective: "未见效",
  };
  return (
    <span className={`px-1.5 py-0.5 rounded-full text-[10px] whitespace-nowrap ${map[v] || map.pending}`}>
      {label[v] || v}
    </span>
  );
}

function Field({ label, ai, children }: { label: string; ai?: boolean; children: React.ReactNode }) {
  return (
    <div>
      <label className="flex items-center gap-1.5 text-[11px] font-semibold text-ink-2 mb-1">
        {label}
        {ai && <Badge tone="blue">AI</Badge>}
      </label>
      {children}
    </div>
  );
}
