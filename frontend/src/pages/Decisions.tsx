/** 优先级决策页（V2-M4 F11）：行动清单（按 priority_score 排序）
 * - 每条建议展示 综合分 + 机会分 + 退货率 + 趋势
 * - 点击行展开 priority_basis 因子分项（机会/趋势恶化/退货率/好评率影响/可解决性）
 * - 行内「推送到 OA」按钮（F12 push；未配置 OA 返回 mock 回执）
 */

import { Fragment, useCallback, useEffect, useState } from "react";
import { ChevronDown, ChevronRight, ExternalLink, Loader2, Send } from "lucide-react";
import { api } from "../lib/api";
import type { DecisionAction, PriorityBasis, PriorityFactor } from "../types/api";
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

const FACTOR_META: Record<keyof PriorityBasis["factors"], { label: string; weight: number }> = {
  opportunity: { label: "机会分(含退货率)", weight: 0.3 },
  trend_worsening: { label: "趋势恶化", weight: 0.25 },
  return_rate: { label: "退货率", weight: 0.2 },
  review_impact: { label: "好评率影响", weight: 0.15 },
  solvability: { label: "可解决性", weight: 0.1 },
};

function fmt(v: number | null | undefined, suffix = "") {
  return v == null ? "-" : `${v}${suffix}`;
}

function ScoreBar({ score }: { score: number | null }) {
  const pct = Math.max(0, Math.min(100, score ?? 0));
  return (
    <div className="flex items-center gap-2">
      <div className="w-16 h-1.5 bg-bg border border-border rounded-full overflow-hidden">
        <div className="h-full bg-primary rounded-full" style={{ width: `${pct}%` }} />
      </div>
      <span className="text-[12px] font-semibold text-ink">{fmt(score)}</span>
    </div>
  );
}

function FactorRow({ name, factor }: { name: keyof PriorityBasis["factors"]; factor?: PriorityFactor | null }) {
  const meta = FACTOR_META[name] || { label: name, weight: 0 };
  if (!factor) return null;
  return (
    <div className="flex items-center gap-2 py-1 border-b border-border/40 last:border-0">
      <span className="w-32 text-[11px] text-ink-2 shrink-0">{meta.label}</span>
      <span className="text-[11px] text-ink-3 w-10 shrink-0">×{meta.weight}</span>
      <ScoreBar score={factor.points} />
      <span className="text-[11px] text-ink-3 ml-1 truncate">{factorNote(name, factor)}</span>
    </div>
  );
}

function factorNote(name: string, factor: PriorityFactor): string {
  switch (name) {
    case "opportunity":
      return `机会分 ${fmt(factor.score)} · 频次 ${fmt(factor.frequency)} 影响 ${fmt(factor.impact)} 严重 ${fmt(factor.severity)}`;
    case "trend_worsening":
      return `趋势分 ${fmt(factor.trend_score)}${factor.trend_score == null ? "" : factor.trend_score > 0.5 ? "（上升恶化）" : "（平缓/下降）"}`;
    case "return_rate":
      return `退货率 ${fmt(factor.rate_pct, "%")}（${fmt(factor.refunded)}/${fmt(factor.orders_total)}，退款中 ${fmt(factor.pending)}）`;
    case "review_impact":
      return factor.defaulted
        ? "无评价数据（默认中性）"
        : `好评率 ${fmt(factor.good_rate, "%")}（样本 ${fmt(factor.rated)}）`;
    case "solvability":
      return `可解决性 ${fmt(factor.solvability_score)}`;
    default:
      return "";
  }
}

export default function Decisions() {
  const storeId = useStoreId();
  const [rows, setRows] = useState<DecisionAction[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState("");
  const [onlyPushed, setOnlyPushed] = useState(true);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [pushingId, setPushingId] = useState<number | null>(null);
  const [pushResult, setPushResult] = useState<{ id: number; ticket: string; pushed: boolean; note?: string } | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const params: Record<string, string> = {};
      if (storeId) params.store_id = storeId;
      if (status) params.status = status;
      if (onlyPushed) params.only_pushed = "1";
      const rows = await api.actionList(params);
      setRows(rows as DecisionAction[]);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [storeId, status, onlyPushed]);

  useEffect(() => {
    load();
  }, [load]);

  const handlePush = async (a: DecisionAction) => {
    setPushingId(a.id);
    setPushResult(null);
    try {
      const res = await api.oaPush({ suggestion_id: a.id });
      setPushResult({ id: a.id, ticket: res.oa_ticket_no, pushed: !!res.pushed, note: res.note });
      await load();
    } catch (e) {
      setPushResult({ id: a.id, ticket: "", pushed: false, note: e instanceof Error ? e.message : String(e) });
    } finally {
      setPushingId(null);
    }
  };

  const inputCls =
    "h-8 px-2 rounded border border-border bg-bg text-[12px] text-ink focus:outline-none focus:border-primary";

  return (
    <div>
      <Topbar title="OA工单" subtitle="PM 行动清单 · 综合优先级排序（F11）+ OA 推送（F12）" />

      <div className="px-6 pt-4 flex flex-wrap items-center gap-2">
        <select className={inputCls} value={status} onChange={(e) => { setStatus(e.target.value); setExpandedId(null); }} title="按状态筛选">
          <option value="">全部状态</option>
          {SUG_FLOW.map((s) => (
            <option key={s} value={s}>{SUG_FLOW_LABEL[s] || s}</option>
          ))}
        </select>
        <label className="inline-flex items-center gap-1.5 text-[12px] text-ink-2 cursor-pointer select-none" title="只显示已推送 OA 工单的建议">
          <input
            type="checkbox"
            checked={onlyPushed}
            onChange={(e) => { setOnlyPushed(e.target.checked); setExpandedId(null); }}
            className="accent-primary"
          />
          只看已推送工单
        </label>
        <span className="ml-auto text-[11px] text-ink-3">共 {rows.length} 条 · 公式 0.3×机会+0.25×趋势+0.2×退货+0.15×好评+0.1×可解决</span>
      </div>

      <div className="px-6 pt-4 pb-6">
        {loading ? (
          <AsyncState msg="加载中…" />
        ) : error ? (
          <AsyncState msg={error} error />
        ) : rows.length === 0 ? (
          <AsyncState msg="暂无行动清单，请先运行建议生成与优先级回填（scripts/run_priorities.py）" />
        ) : (
          <div className="bg-card border border-border rounded">
            <table className="w-full text-[12px]">
              <thead>
                <tr className="text-left text-[11px] text-ink-3 border-b border-border">
                  <th className="py-2.5 pl-4 pr-3 font-medium w-8"></th>
                  <th className="py-2.5 pr-3 font-medium">建议（点击展开依据）</th>
                  <th className="py-2.5 pr-3 font-medium">商品</th>
                  <th className="py-2.5 pr-3 font-medium">优先级</th>
                  <th className="py-2.5 pr-3 font-medium">综合分</th>
                  <th className="py-2.5 pr-3 font-medium">机会分</th>
                  <th className="py-2.5 pr-3 font-medium">退货率</th>
                  <th className="py-2.5 pr-3 font-medium">趋势</th>
                  <th className="py-2.5 pr-3 font-medium">状态</th>
                  <th className="py-2.5 pr-4 font-medium text-right">操作</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((a) => {
                  const expanded = expandedId === a.id;
                  const pushing = pushingId === a.id;
                  return (
                    <Fragment key={a.id}>
                      <tr className={`border-b border-border/60 hover:bg-bg ${expanded ? "bg-bg" : ""}`}>
                        <td className="py-2.5 pl-4 pr-3">
                          <button onClick={() => setExpandedId(expanded ? null : a.id)} className="text-ink-3 hover:text-primary">
                            {expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                          </button>
                        </td>
                        <td className="py-2.5 pr-3">
                          <button
                            onClick={() => setExpandedId(expanded ? null : a.id)}
                            className="text-ink font-medium text-left hover:text-primary hover:underline max-w-[260px] truncate block"
                          >
                            {a.title}
                          </button>
                        </td>
                        <td className="py-2.5 pr-3 text-ink-2 max-w-[110px] truncate">{a.product_id || "-"}</td>
                        <td className="py-2.5 pr-3"><PriorityTag p={a.priority || "P2"} /></td>
                        <td className="py-2.5 pr-3"><ScoreBar score={a.priority_score} /></td>
                        <td className="py-2.5 pr-3 text-ink-2">{fmt(a.opportunity_score)}</td>
                        <td className="py-2.5 pr-3 text-ink-2">{fmt(a.return_rate_pct, "%")}</td>
                        <td className="py-2.5 pr-3 text-ink-2">
                          {a.trend_score != null ? (
                            <span className={a.trend_score > 0.5 ? "text-neg" : "text-pos"}>{a.trend_score}</span>
                          ) : "-"}
                        </td>
                        <td className="py-2.5 pr-3"><StatusTag s={a.status || "draft"} /></td>
                        <td className="py-2.5 pr-4">
                          <div className="flex items-center justify-end gap-2">
                            {a.oa_ticket_no ? (
                              <Badge tone="green">{a.oa_ticket_no}</Badge>
                            ) : (
                              <button
                                onClick={() => handlePush(a)}
                                disabled={pushing}
                                className="inline-flex items-center gap-1 px-2 py-1 rounded bg-primary text-primary-ink text-[11px] hover:bg-primary-hover disabled:opacity-60"
                                title="推送到 OA（未配置 OA 返回 mock 回执）"
                              >
                              {pushing ? <Loader2 size={11} className="animate-spin" /> : <Send size={11} />}
                              推送到 OA
                            </button>
                            )}
                          </div>
                        </td>
                      </tr>
                      {expanded && (
                        <tr className="bg-bg">
                          <td colSpan={10} className="px-4 py-3">
                            <Card title="优先级依据（priority_basis）" hint={`综合分 ${a.priority_score} → ${a.priority}`}>
                              <div className="grid grid-cols-2 gap-4">
                                <div>
                                  {Object.keys(FACTOR_META).map((k) => (
                                    <FactorRow key={k} name={k as keyof PriorityBasis["factors"]} factor={a.priority_basis?.factors?.[k as keyof PriorityBasis["factors"]]} />
                                  ))}
                                </div>
                                <div className="text-[11px] text-ink-3 space-y-1 border-l border-border pl-4">
                                  <div>机会分（含退货率）：综合子因子加权，非存库 multiplicative 机会分</div>
                                  <div>趋势恶化：(trend-0.5)×200，上升=恶化</div>
                                  <div>退货率：refunded/total(%) ×4 饱和（12%≈48 分）</div>
                                  <div>好评率影响：100-好评率%；无评价数据默认中性</div>
                                  <div>映射：score≥50→P0，≥40→P1，否则 P2</div>
                                  <div className="pt-1">
                                    <a className="inline-flex items-center gap-1 text-primary hover:underline" href={`/eshop-analyst/app/products/${a.product_id}`} target="_blank" rel="noreferrer">
                                      查看商品页 <ExternalLink size={10} />
                                    </a>
                                  </div>
                                </div>
                              </div>
                            </Card>
                            {pushResult && pushResult.id === a.id && (
                              <div className={`mt-2 text-[11px] ${pushResult.pushed ? "text-pos" : "text-neg"}`}>
                                {pushResult.pushed ? `已推送：${pushResult.ticket}` : `推送失败/未配置：${pushResult.ticket || pushResult.note}`}
                                {pushResult.note && `（${pushResult.note}）`}
                              </div>
                            )}
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
