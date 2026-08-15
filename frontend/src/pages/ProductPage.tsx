/** 商品页（V2-M2 F5）：常规字段自动 + 指标卡 + 改进机会（跳建议）+ 补充信息人工编辑 */

import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ExternalLink, Save, Pencil } from "lucide-react";
import { api } from "../lib/api";
import type { ProductDetail, ProductSuggestion } from "../types/api";
import { Card, KpiCard, Badge, StatusTag } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";

interface SpecRow {
  k: string;
  v: string;
}

export default function ProductPage() {
  const { pid = "" } = useParams();
  const [detail, setDetail] = useState<ProductDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // 编辑态
  const [specs, setSpecs] = useState<SpecRow[]>([]);
  const [owner, setOwner] = useState("");
  const [notes, setNotes] = useState("");
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const d = await api.product(pid);
        setDetail(d as ProductDetail);
        setSpecs(Object.entries((d as ProductDetail).specs || {}).map(([k, v]) => ({ k, v: String(v) })));
        setOwner((d as ProductDetail).owner || "");
        setNotes((d as ProductDetail).notes || "");
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    })();
  }, [pid]);

  if (loading) return <AsyncState msg="加载中…" />;
  if (error || !detail) return <AsyncState msg={error || "商品不存在"} error />;

  const m = detail.metrics;
  const suggestionByOpp = new Map<number, ProductSuggestion>();
  for (const s of detail.suggestions) {
    if (s.opportunity_id != null && !suggestionByOpp.has(s.opportunity_id)) suggestionByOpp.set(s.opportunity_id, s);
  }

  const save = async () => {
    setSaving(true);
    try {
      const specsObj: Record<string, string> = {};
      for (const r of specs) if (r.k.trim()) specsObj[r.k.trim()] = r.v;
      const d = await api.updateProduct(pid, { specs: specsObj, owner, notes });
      setDetail(d as unknown as ProductDetail);
      setEditing(false);
      setSavedMsg(true);
      setTimeout(() => setSavedMsg(false), 2000);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <Topbar
        title={detail.product_title || `商品 ${detail.product_id}`}
        subtitle={`商品页 · ${detail.store_id || "未归属店铺"}`}
      />

      <div className="px-6 pt-5 pb-6 space-y-3">
        {/* 基本信息 */}
        <Card
          title="商品信息"
          hint={`统计跨度 ${detail.stats_start || "-"} ~ ${detail.stats_end || "-"}`}
          className="flex items-start gap-4"
        >
          {detail.image_url ? (
            <img
              src={detail.image_url}
              alt={detail.product_title || ""}
              className="w-32 h-32 object-cover rounded border border-border"
              referrerPolicy="no-referrer"
            />
          ) : (
            <div className="w-32 h-32 rounded border border-dashed border-border flex items-center justify-center text-[11px] text-ink-3">
              暂无主图
            </div>
          )}
          <div className="min-w-0 flex-1 grid grid-cols-2 gap-x-6 gap-y-2 text-[13px]">
            <Info label="商品ID" value={<span className="font-mono">{detail.product_id}</span>} />
            <Info label="店铺" value={detail.store_id || "-"} />
            <Info
              label="单价区间"
              value={`¥${detail.price_min ?? "-"} ~ ¥${detail.price_max ?? "-"}`}
            />
            <Info label="销量（订单行）" value={detail.sales_count ?? "-"} />
            {detail.product_url && (
              <div className="col-span-2">
                <a
                  href={detail.product_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-primary text-[12px] hover:underline"
                >
                  查看商品链接 <ExternalLink size={12} />
                </a>
              </div>
            )}
          </div>
        </Card>

        {/* 指标卡 */}
        <div className="grid grid-cols-4 gap-3">
          <KpiCard
            label="好评率"
            value={
              m.good_review_rate == null ? (
                <span className="text-[14px] font-semibold text-ink-3">暂无评价数据</span>
              ) : (
                `${m.good_review_rate}%`
              )
            }
            sub={m.review_source === "na" ? "未导入评价评分" : `评价 ${m.rated_count} 条`}
            tone={m.good_review_rate == null ? "default" : "pos"}
          />
          <KpiCard
            label="退货率"
            value={m.return_rate == null ? "-" : `${m.return_rate}%`}
            sub="退款成功 / 订单"
            tone={m.return_rate != null && m.return_rate > 10 ? "neg" : "default"}
          />
          <KpiCard label="声量" value={m.voice_count} sub="相关原声数" tone="blue" />
          <KpiCard label="投诉数" value={m.complaint_count} sub="问题类原声" tone="neg" />
        </div>

        {/* 改进机会（点击跳建议） */}
        <Card title="该商品相关改进机会" hint={`${detail.opportunities.length} 条，按机会分降序`}>
          {detail.opportunities.length === 0 ? (
            <div className="text-[12px] text-ink-3 py-2">暂无改进机会</div>
          ) : (
            <div className="space-y-2">
              {detail.opportunities.map((o) => {
                const sug = suggestionByOpp.get(o.id);
                const to = sug ? `/suggestions` : "/suggestions";
                return (
                  <Link
                    key={o.id}
                    to={to}
                    className="flex items-center gap-3 bg-bg border border-border rounded px-3 py-2 hover:border-primary group"
                    title={`查看改进建议${sug ? `：${sug.title}` : ""}`}
                  >
                    <span className="text-[15px] font-bold text-primary w-14 shrink-0">{o.opportunity_score}</span>
                    <span className="text-[13px] text-ink flex-1 truncate">{o.topic_name || "-"}</span>
                    {o.topic_category && <Badge tone="blue">{o.topic_category}</Badge>}
                    {o.return_rate_score != null && (
                      <span className="text-[11px] text-ink-3 shrink-0">退货率因子 {(o.return_rate_score * 100).toFixed(1)}%</span>
                    )}
                    <span className="text-[11px] text-ink-3 shrink-0">声量 {o.voice_count ?? 0}</span>
                    <span className="flex items-center gap-1 text-[11px] text-primary opacity-0 group-hover:opacity-100 shrink-0">
                      查看建议 <ExternalLink size={11} />
                    </span>
                  </Link>
                );
              })}
            </div>
          )}
        </Card>

        {/* 相关建议 */}
        <Card title="相关建议" hint={`${detail.suggestions.length} 条`}>
          {detail.suggestions.length === 0 ? (
            <div className="text-[12px] text-ink-3 py-2">暂无相关建议</div>
          ) : (
            <div className="space-y-2">
              {detail.suggestions.map((s) => (
                <div key={s.id} className="bg-bg border border-border rounded p-3">
                  <div className="flex items-center gap-2">
                    <span className="text-[13px] font-semibold text-ink flex-1">{s.title}</span>
                    {s.priority && <Badge tone={s.priority === "P0" ? "red" : s.priority === "P1" ? "amber" : "gray"}>{s.priority}</Badge>}
                    {s.status && <StatusTag s={s.status} />}
                  </div>
                  {s.problem_desc && <div className="text-[12px] text-ink-2 mt-1 line-clamp-2">{s.problem_desc}</div>}
                  {(s.measures || []).length > 0 && (
                    <div className="flex flex-wrap gap-1.5 mt-2">
                      {(s.measures || []).slice(0, 4).map((mm, i) => (
                        <span key={i} className="px-2 py-0.5 rounded-full bg-primary-soft text-primary text-[11px]">
                          {mm}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </Card>

        {/* 补充信息编辑 */}
        <Card
          title="补充信息（人工编辑）"
          hint={
            savedMsg ? (
              <span className="text-pos">已保存</span>
            ) : editing ? (
              <button onClick={save} disabled={saving} className="inline-flex items-center gap-1 text-primary font-medium disabled:opacity-50">
                <Save size={13} /> {saving ? "保存中…" : "保存"}
              </button>
            ) : (
              <button onClick={() => setEditing(true)} className="inline-flex items-center gap-1 text-primary font-medium">
                <Pencil size={13} /> 编辑
              </button>
            )
          }
        >
          {editing ? (
            <div className="space-y-3">
              <div>
                <div className="text-[12px] font-semibold text-ink mb-2">规格 / 定位（键值）</div>
                <div className="space-y-1.5">
                  {specs.map((r, i) => (
                    <div key={i} className="flex items-center gap-2">
                      <input
                        className="h-8 px-2 rounded border border-border bg-bg text-[12px] w-40 focus:outline-none focus:border-primary"
                        placeholder="键（如 规格）"
                        value={r.k}
                        onChange={(e) => {
                          const next = [...specs];
                          next[i] = { ...next[i], k: e.target.value };
                          setSpecs(next);
                        }}
                      />
                      <input
                        className="h-8 px-2 rounded border border-border bg-bg text-[12px] flex-1 focus:outline-none focus:border-primary"
                        placeholder="值（如 1500ml）"
                        value={r.v}
                        onChange={(e) => {
                          const next = [...specs];
                          next[i] = { ...next[i], v: e.target.value };
                          setSpecs(next);
                        }}
                      />
                      <button
                        className="text-[11px] text-neg hover:underline shrink-0"
                        onClick={() => setSpecs(specs.filter((_, j) => j !== i))}
                      >
                        删除
                      </button>
                    </div>
                  ))}
                  <button className="text-[12px] text-primary hover:underline" onClick={() => setSpecs([...specs, { k: "", v: "" }])}>
                    + 添加字段
                  </button>
                </div>
              </div>
              <div>
                <div className="text-[12px] font-semibold text-ink mb-1">负责人</div>
                <input
                  className="h-8 px-2 rounded border border-border bg-bg text-[12px] w-64 focus:outline-none focus:border-primary"
                  value={owner}
                  onChange={(e) => setOwner(e.target.value)}
                />
              </div>
              <div>
                <div className="text-[12px] font-semibold text-ink mb-1">备注</div>
                <textarea
                  className="w-full px-2 py-1.5 rounded border border-border bg-bg text-[12px] focus:outline-none focus:border-primary min-h-[72px]"
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                />
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-3 gap-4">
              <div>
                <div className="text-[11px] text-ink-3 mb-1">规格 / 定位</div>
                {Object.entries(detail.specs || {}).length === 0 ? (
                  <div className="text-[12px] text-ink-3">未填写</div>
                ) : (
                  <div className="space-y-1">
                    {Object.entries(detail.specs || {}).map(([k, v]) => (
                      <div key={k} className="text-[12px] text-ink-2">
                        <span className="text-ink-3">{k}：</span>
                        {v}
                      </div>
                    ))}
                  </div>
                )}
              </div>
              <div>
                <div className="text-[11px] text-ink-3 mb-1">负责人</div>
                <div className="text-[12px] text-ink-2">{detail.owner || "未填写"}</div>
              </div>
              <div>
                <div className="text-[11px] text-ink-3 mb-1">备注</div>
                <div className="text-[12px] text-ink-2 whitespace-pre-wrap">{detail.notes || "未填写"}</div>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

function Info({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div>
      <div className="text-[11px] text-ink-3 mb-0.5">{label}</div>
      <div className="text-[13px] text-ink truncate">{value}</div>
    </div>
  );
}
