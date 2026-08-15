/** 改进建议页：建议列表 + 编辑弹窗（AI 字段 + 人工编辑）+ 状态流转 */

import { useEffect, useState } from "react";
import { Pencil, Play, X, Loader2, Sparkles } from "lucide-react";
import { api } from "../lib/api";
import type { Suggestion } from "../types/api";
import { Badge, PriorityTag, StatusTag } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";

export default function Suggestions() {
  const [rows, setRows] = useState<Suggestion[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editing, setEditing] = useState<Suggestion | null>(null);
  const storeId = useStoreId();

  const load = async () => {
    setLoading(true);
    try {
      const list = await api.suggestions(storeId);
      setRows(list as Suggestion[]);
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

  const handleConfirm = async (s: Suggestion) => {
    try {
      await api.confirmSuggestion(s.id);
      await load();
    } catch (e) {
      alert(e instanceof Error ? e.message : String(e));
    }
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="改进建议" subtitle="LLM 生成的改进建议，支持人工编辑与状态流转" />

      {rows.length === 0 ? (
        <AsyncState msg="暂无建议，请先运行建议生成" />
      ) : (
        <div className="px-6 pt-5 pb-6">
          <div className="bg-card border border-border rounded">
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
                    <td className="py-2.5 pr-3">
                      <PriorityTag p={s.priority || "P2"} />
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusTag s={s.status || "draft"} />
                    </td>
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
                          <Pencil size={12} />
                          编辑
                        </button>
                        <button
                          onClick={() => handleConfirm(s)}
                          className="inline-flex items-center gap-1 px-2 py-1 rounded bg-primary text-white text-[11px] hover:bg-primary-hover"
                          title="推进到下一状态"
                        >
                          <Play size={12} />
                          流转
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {editing && (
            <EditModal
              sug={editing}
              onClose={() => setEditing(null)}
              onSaved={async () => {
                setEditing(null);
                await load();
              }}
            />
          )}
        </div>
      )}
    </div>
  );
}

function EditModal({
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
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  const splitLines = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);

  const handleSave = async () => {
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
      });
      onSaved();
    } catch (e) {
      setErr(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/30 flex items-center justify-center p-6" onClick={onClose}>
      <div
        className="bg-card border border-border rounded-lg shadow-xl w-full max-w-2xl max-h-[90vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 px-5 py-3.5 border-b border-border">
          <Sparkles size={15} className="text-primary" />
          <span className="font-semibold text-ink text-[14px]">编辑建议</span>
          <Badge tone={sug.source === "manual" ? "amber" : "blue"}>
            {sug.source === "manual" ? "人工编辑" : "AI 生成"}
          </Badge>
          <button onClick={onClose} className="ml-auto text-ink-3 hover:text-ink">
            <X size={16} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-3.5">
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

        <div className="flex items-center gap-2 px-5 py-3.5 border-t border-border">
          <span className="text-[11px] text-ink-3">保存后将标记为「人工编辑」</span>
          <button
            onClick={onClose}
            className="ml-auto px-3 py-1.5 rounded border border-border text-[12px] text-ink-2 hover:bg-bg"
          >
            取消
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-primary text-white text-[12px] hover:bg-primary-hover disabled:opacity-60"
          >
            {saving && <Loader2 size={13} className="animate-spin" />}
            保存
          </button>
        </div>
      </div>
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
