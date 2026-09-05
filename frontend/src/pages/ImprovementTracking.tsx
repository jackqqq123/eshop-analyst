/** 改进跟踪页（V2-M3 F8）：改进建议 同一功能两视图
 * - 流程视图（默认）：建议看板按状态分组，卡片标题→模态框，空白处→切换效果曲线主体
 * - 列表视图：分页/搜索/筛选 + 点击行模态框（详情 + 状态流转 + 编辑）
 */

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ChevronLeft, ChevronRight, ClipboardList, FileText, Loader2,
  Pencil, Play, Search, Send, Sparkles, X,
} from "lucide-react";
import { api } from "../lib/api";
import type { Suggestion, SuggestionPage } from "../types/api";
import { Badge, Card, PriorityTag, StatusTag } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";

const SUG_FLOW = ["draft", "reviewed", "approved", "implemented", "closed"];
/** 状态英文键 → 中文展示（value 仍用英文键与后端交互） */
const SUG_FLOW_LABEL: Record<string, string> = {
  draft: "草稿",
  reviewed: "已评审",
  approved: "已批准",
  implemented: "已实施",
  closed: "已关闭",
};
/** 流程视图分组列（与 SUG_FLOW 一致） */
const FLOW_COLS = SUG_FLOW.map((k) => ({ key: k, label: SUG_FLOW_LABEL[k] }));
const PAGE_SIZE = 10;

export default function ImprovementTracking({ defaultView = "flow" }: { defaultView?: "list" | "flow" }) {
  const storeId = useStoreId();
  const [view, setView] = useState<"list" | "flow">(defaultView);

  // ---- 共享数据源（列表 / 流程 用同一份建议数据） ----
  const [rows, setRows] = useState<Suggestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // 列表筛选（流程视图也基于同一批数据，不额外请求）
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [productId, setProductId] = useState("");
  const [products, setProducts] = useState<{ product_id: string; product_title: string | null }[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      // 一次拉全量（≤500 条），列表前端分页，流程直接消费；筛选在内存中做
      const res = (await api.suggestions({ store_id: storeId, page: 1, page_size: 500 })) as SuggestionPage;
      setRows(res.items || []);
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

  useEffect(() => {
    (async () => {
      try {
        const list = (await api.products({ store_id: storeId })) as { product_id: string; product_title: string | null }[];
        setProducts(list);
      } catch {
        setProducts([]);
      }
    })();
  }, [storeId]);

  // 列表前端筛选后的数据（流程视图不受筛选影响，看全量）
  const filteredRows = useMemo(() => {
    let list = rows;
    if (q) {
      const like = q.toLowerCase();
      list = list.filter(
        (s) => (s.title || "").toLowerCase().includes(like) || (s.problem_desc || "").toLowerCase().includes(like),
      );
    }
    if (status) list = list.filter((s) => (s.status || "draft") === status);
    if (priority) list = list.filter((s) => (s.priority || "P2") === priority);
    if (productId) list = list.filter((s) => s.product_id === productId);
    return list;
  }, [rows, q, status, priority, productId]);

  const shared = {
    rows,
    loading,
    error,
    filteredRows,
    q,
    setQ,
    status,
    setStatus,
    priority,
    setPriority,
    productId,
    setProductId,
    products,
    reload: load,
  };

  return (
    <div>
      <Topbar title="改进跟踪" subtitle="改进建议 · 同功能两视图（流程 / 列表）" />

      <div className="px-6 pt-4">
        <div className="inline-flex items-center gap-1 bg-bg border border-border rounded p-1">
          <button
            onClick={() => setView("flow")}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-[12px] ${
              view === "flow" ? "bg-primary text-primary-ink" : "text-ink-2 hover:text-primary"
            }`}
          >
            <ClipboardList size={13} /> 流程视图
          </button>
          <button
            onClick={() => setView("list")}
            className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded text-[12px] ${
              view === "list" ? "bg-primary text-primary-ink" : "text-ink-2 hover:text-primary"
            }`}
          >
            <FileText size={13} /> 列表视图
          </button>
        </div>
      </div>

      {view === "flow" ? <FlowView {...shared} /> : <ListView {...shared} />}
    </div>
  );
}

/* ==================== 列表视图（共享数据，前端分页） ==================== */

interface TrackingShared {
  rows: Suggestion[];
  loading: boolean;
  error: string | null;
  filteredRows: Suggestion[];
  q: string;
  setQ: (v: string) => void;
  status: string;
  setStatus: (v: string) => void;
  priority: string;
  setPriority: (v: string) => void;
  productId: string;
  setProductId: (v: string) => void;
  products: { product_id: string; product_title: string | null }[];
  reload: () => void;
}

function ListView({
  rows,
  loading,
  error,
  filteredRows,
  q,
  setQ,
  status,
  setStatus,
  priority,
  setPriority,
  productId,
  setProductId,
  products,
  reload,
}: TrackingShared) {
  const [page, setPage] = useState(1);
  const [qInput, setQInput] = useState("");
  const [editing, setEditing] = useState<Suggestion | null>(null);
  const [pushingId, setPushingId] = useState<number | null>(null);

  const handlePushOa = async (s: Suggestion) => {
    setPushingId(s.id);
    try {
      const res = await api.oaPush({ suggestion_id: s.id });
      alert(res?.pushed ? `已推送到 OA：${res.oa_ticket_no}` : `推送未配置/失败：${res?.note || ""}`);
      reload();
    } catch (e) {
      alert(e instanceof Error ? e.message : String(e));
    } finally {
      setPushingId(null);
    }
  };

  const totalPages = Math.max(1, Math.ceil(filteredRows.length / PAGE_SIZE));
  const pageRows = filteredRows.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);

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
      reload();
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
            <option key={s} value={s}>{SUG_FLOW_LABEL[s] || s}</option>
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
        <button onClick={applySearch} className="px-2.5 py-1.5 rounded bg-primary text-primary-ink text-[12px] hover:bg-primary-hover">
          搜索
        </button>
        <button onClick={resetFilters} className="px-2.5 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:border-primary">
          重置
        </button>
        <span className="ml-auto text-[11px] text-ink-3">共 {filteredRows.length} 条</span>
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
              {pageRows.map((s) => (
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
                      {s.oa_ticket_no && (
                        <span className="text-[10px] text-pos truncate max-w-[110px]" title={`OA工单号 ${s.oa_ticket_no}`}>
                          {s.oa_ticket_no}
                        </span>
                      )}
                      <button
                        onClick={() => setEditing(s)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded border border-border text-[11px] text-ink-2 hover:border-primary hover:text-primary"
                      >
                        <Pencil size={12} /> 详情
                      </button>
                      <button
                        onClick={() => handleConfirm(s)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded bg-primary text-primary-ink text-[11px] hover:bg-primary-hover"
                        title="推进到下一状态"
                      >
                        <Play size={12} /> 流转
                      </button>
                      <button
                        onClick={() => handlePushOa(s)}
                        disabled={pushingId === s.id || !!s.oa_ticket_no}
                        className={`inline-flex items-center gap-1 px-2 py-1 rounded text-[11px] ${
                          s.oa_ticket_no
                            ? "bg-bg text-ink-3 border border-border cursor-not-allowed"
                            : "bg-primary text-primary-ink hover:bg-primary-hover"
                        } disabled:opacity-60`}
                        title={s.oa_ticket_no ? `已推送（工单号 ${s.oa_ticket_no}）` : "推送到 OA"}
                      >
                        {pushingId === s.id ? <Loader2 size={11} className="animate-spin" /> : <Send size={11} />}
                        推送到 OA
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* 分页（前端分页） */}
      {filteredRows.length > PAGE_SIZE && (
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
            reload();
          }}
        />
      )}
    </div>
  );
}

/* ==================== 建议模态框（详情 + 状态流转 + 编辑） ==================== */

/** 导出供其他页复用（如改进机会「跟踪」→ 点击打开） */
export function SuggestionModal({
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
  const [oaPushing, setOaPushing] = useState(false);
  const [oaTicket, setOaTicket] = useState<string | null>(sug.oa_ticket_no ?? null);
  const [oaNote, setOaNote] = useState<string | null>(null);

  const handlePushOa = async () => {
    setOaPushing(true);
    setOaNote(null);
    try {
      const res = await api.oaPush({ suggestion_id: sug.id });
      if (res?.oa_ticket_no) setOaTicket(res.oa_ticket_no);
      setOaNote(res?.note || (res?.pushed ? "已推送" : "推送未配置"));
    } catch (e) {
      setOaNote(e instanceof Error ? e.message : String(e));
    } finally {
      setOaPushing(false);
    }
  };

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
        className="bg-card border border-border rounded-xl shadow-lift w-full max-w-3xl max-h-[92vh] flex flex-col"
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
                      ? "bg-primary text-primary-ink border-primary"
                      : i < flowIdx
                      ? "bg-pos-soft text-pos-text border-pos-soft"
                      : "bg-card border-border text-ink-3 hover:border-primary"
                  }`}
                >
                  {SUG_FLOW_LABEL[s] || s}
                </button>
              ))}
              <button
                onClick={handleAdvance}
                disabled={saving || flowIdx >= SUG_FLOW.length - 1}
                className="ml-2 inline-flex items-center gap-1 px-2 py-1 rounded bg-primary text-primary-ink text-[11px] hover:bg-primary-hover disabled:opacity-50"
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
            {/* OA 状态：工单号 + 推送到 OA */}
            <div className="bg-bg border border-border rounded p-3">
              <div className="flex items-center gap-1.5 text-[11px] font-semibold text-ink-2 mb-1.5">
                <span>OA 状态</span>
                {oaTicket ? (
                  <Badge tone="green">{oaTicket}</Badge>
                ) : (
                  <Badge tone="gray">未推送</Badge>
                )}
              </div>
              {oaTicket ? (
                <div className="text-[11px] text-ink-3">
                  {sug.pushed_at && <div>推送时间：{sug.pushed_at.slice(0, 16)}</div>}
                  <div className="mt-1 text-pos">已推送 OA 工单，不可重复推送</div>
                </div>
              ) : (
                <>
                  <button
                    onClick={handlePushOa}
                    disabled={oaPushing}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded bg-primary text-primary-ink text-[11px] hover:bg-primary-hover disabled:opacity-60"
                  >
                    {oaPushing ? <Loader2 size={11} className="animate-spin" /> : <Send size={11} />}
                    推送到 OA
                  </button>
                  {oaNote && <div className="mt-1.5 text-[11px] text-ink-3">{oaNote}</div>}
                </>
              )}
            </div>
          </div>

          {/* 编辑表单 */}
          <div className="border-t border-border pt-3.5 space-y-3.5">
            <div className="text-[11px] font-semibold text-ink-2">编辑建议（保存后标记「人工编辑」）</div>
            <Field label="标题">
              <input
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary"
              />
            </Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="问题描述（AI）">
                <textarea
                  value={problemDesc}
                  onChange={(e) => setProblemDesc(e.target.value)}
                  rows={3}
                  className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary resize-none"
                />
              </Field>
              <Field label="根因假设（AI）">
                <textarea
                  value={rootCause}
                  onChange={(e) => setRootCause(e.target.value)}
                  rows={3}
                  className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary resize-none"
                />
              </Field>
            </div>
            <Field label="改进措施（每行一条）" ai>
              <textarea
                value={measures}
                onChange={(e) => setMeasures(e.target.value)}
                rows={4}
                className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary resize-none"
              />
            </Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label="预期收益（AI）">
                <textarea
                  value={benefit}
                  onChange={(e) => setBenefit(e.target.value)}
                  rows={2}
                  className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary resize-none"
                />
              </Field>
              <Field label="涉及部门（每行一个）" ai>
                <textarea
                  value={depts}
                  onChange={(e) => setDepts(e.target.value)}
                  rows={2}
                  className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary resize-none"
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
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-primary text-primary-ink text-[12px] hover:bg-primary-hover disabled:opacity-60"
          >
            {saving && <Loader2 size={13} className="animate-spin" />}
            保存并应用状态
          </button>
        </div>
      </div>
    </div>
  );
}

/* ==================== 流程视图（建议看板） ==================== */

function FlowView({
  rows,
  loading,
  error,
  reload,
}: {
  rows: Suggestion[];
  loading: boolean;
  error: string | null;
  reload: () => void;
}) {
  const [editing, setEditing] = useState<Suggestion | null>(null);

  const handleOpenModal = async (s: Suggestion) => {
    try {
      const full = await api.suggestion(s.id);
      setEditing(full as Suggestion);
    } catch (e) {
      alert(e instanceof Error ? e.message : String(e));
    }
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div className="px-6 pt-4 pb-6 space-y-3">
      {rows.length === 0 ? (
        <AsyncState msg="暂无建议，请先运行建议生成或在改进机会中跟踪" />
      ) : (
        <>
          {/* 看板：按建议状态分组（共享数据源） */}
          <div className="grid grid-cols-5 gap-3">
            {FLOW_COLS.map((col) => {
              const items = rows.filter((s) => (s.status || "draft") === col.key);
              return (
                <div
                  key={col.key}
                  className="bg-bg border border-border rounded p-2.5 min-h-[140px]"
                >
                  <div className="flex items-center justify-between px-1 pb-2">
                    <span className="text-[12px] font-semibold text-ink">{col.label}</span>
                    <span className="text-[11px] text-ink-3 bg-card border border-border rounded-md px-1.5">{items.length}</span>
                  </div>
                  <div className="space-y-2">
                    {items.map((s) => (
                      <div key={s.id} className="bg-card border border-border rounded p-2.5 cursor-pointer" onClick={(e) => e.stopPropagation()}>
                        <button
                          onClick={() => handleOpenModal(s)}
                          className="text-left w-full"
                          title="点击打开建议详情 / 状态流转"
                        >
                          <span className="block text-[12px] font-medium text-ink leading-snug hover:text-primary hover:underline">
                            {s.title}
                          </span>
                        </button>
                        <div className="flex items-center gap-1.5 mt-1.5 flex-wrap">
                          {s.product_id && <span className="tabular text-[10px] text-ink-3">{s.product_id}</span>}
                          <PriorityTag p={s.priority || "P2"} />
                        </div>
                        <div className="flex items-center gap-2 mt-1.5">
                          {s.created_at && (
                            <span className="tabular text-[10px] text-ink-3">跟踪日 {s.created_at.slice(0, 10)}</span>
                          )}
                        </div>
                        <div className="flex items-center gap-1.5 mt-1.5">
                          <span className="quoted text-[10px] text-ink-3">来自</span>
                          <span className="text-[10px] text-ink-2 truncate">
                            {s.source === "manual" ? "人工跟踪" : "AI 生成"}
                          </span>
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
        </>
      )}

      {editing && (
        <SuggestionModal
          sug={editing}
          onClose={() => setEditing(null)}
          onSaved={async () => {
            setEditing(null);
            reload();
          }}
        />
      )}
    </div>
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
