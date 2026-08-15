/** 店铺管理页（V2-M1 F1）：店铺 CRUD + 成员角色 + 店铺名归并确认
 * - 点击店铺弹出模态框：第一部分店铺信息（含成员/别名管理），第二部分店铺概览图表
 */

import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import type * as echarts from "echarts";
import { Plus, Trash2, CheckCircle2, UserPlus, ExternalLink, X } from "lucide-react";
import { api } from "../lib/api";
import { Card, Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import EChart from "../components/charts/EChart";
import Topbar from "../components/layout/Topbar";
import { invalidateStores } from "../lib/storeFilter";
import { COLORS, CATEGORY, SENTIMENT, normalizeSentiment, dayLabel } from "../lib/chartColors";

interface Store {
  id: number;
  store_id: string;
  store_name: string;
  platform: string;
  owner: string | null;
  status: string;
  voice_count: number;
  product_count: number;
  good_review_rate: number | null;
  order_count: number;
  return_rate: number | null;
  member_count: number;
  pending_aliases: number;
}

interface Member {
  id: number;
  user_id: string;
  display_name: string | null;
  role: string;
  is_admin: boolean;
}

interface Alias {
  id: number;
  alias: string;
  source: string;
  confirmed: boolean;
}

const ROLES = ["product_manager", "department_manager", "store_manager", "operator"];
const ROLE_LABEL: Record<string, string> = {
  product_manager: "产品经理",
  department_manager: "部门经理",
  store_manager: "店长",
  operator: "运营",
};

export default function StoreAdmin() {
  const [stores, setStores] = useState<Store[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<Store | null>(null);

  // 新建店铺表单
  const [newStore, setNewStore] = useState({ store_id: "", store_name: "", platform: "tmall", owner: "" });

  const refresh = useCallback(async () => {
    try {
      const list = (await api.stores()) as Store[];
      setStores(list);
      invalidateStores();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  const handleCreate = async () => {
    if (!newStore.store_id) return;
    try {
      await api.createStore({
        store_id: newStore.store_id,
        store_name: newStore.store_name || newStore.store_id,
        platform: newStore.platform,
        owner: newStore.owner || null,
      });
      setNewStore({ store_id: "", store_name: "", platform: "tmall", owner: "" });
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  const handleDelete = async (id: number) => {
    if (!window.confirm("确认删除该店铺？关联的成员/别名一并删除。")) return;
    try {
      await api.deleteStore(id);
      setSelected(null);
      await refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="店铺管理" subtitle="店铺 CRUD / 成员角色 / 店铺名归并确认" />

      <div className="px-6 pt-5 pb-6 space-y-3">
        {/* 店铺列表 */}
        <Card title="店铺列表" hint="含店内商品 / 声量 / 好评率 / 退货率统计">
          <div className="overflow-x-auto">
            <table className="w-full text-[12px]">
              <thead>
                <tr className="text-left text-ink-3 border-b border-border">
                  <th className="py-2 pr-2 font-medium">店铺</th>
                  <th className="py-2 pr-2 font-medium">平台</th>
                  <th className="py-2 pr-2 font-medium text-right">商品</th>
                  <th className="py-2 pr-2 font-medium text-right">声量</th>
                  <th className="py-2 pr-2 font-medium text-right">好评率</th>
                  <th className="py-2 pr-2 font-medium text-right">订单</th>
                  <th className="py-2 pr-2 font-medium text-right">退货率</th>
                  <th className="py-2 pr-2 font-medium text-right">待确认别名</th>
                  <th className="py-2 font-medium"></th>
                </tr>
              </thead>
              <tbody>
                {stores.map((s) => (
                  <tr key={s.id} className="border-b border-border/50 hover:bg-bg">
                    <td className="py-2 pr-2">
                      <button
                        className="text-primary hover:underline font-medium"
                        onClick={() => setSelected(s)}
                      >
                        {s.store_name}
                      </button>
                      <div className="text-[11px] text-ink-3">{s.store_id}</div>
                    </td>
                    <td className="py-2 pr-2 text-ink-2">{s.platform}</td>
                    <td className="py-2 pr-2 text-right">{s.product_count}</td>
                    <td className="py-2 pr-2 text-right">{s.voice_count}</td>
                    <td className="py-2 pr-2 text-right">
                      {s.good_review_rate != null ? `${s.good_review_rate}%` : "-"}
                    </td>
                    <td className="py-2 pr-2 text-right">{s.order_count}</td>
                    <td className="py-2 pr-2 text-right">
                      {s.return_rate != null ? <Badge tone={s.return_rate > 5 ? "red" : "green"}>{s.return_rate}%</Badge> : "-"}
                    </td>
                    <td className="py-2 pr-2 text-right">
                      {s.pending_aliases > 0 ? (
                        <Badge tone="amber">{s.pending_aliases} 条待确认</Badge>
                      ) : (
                        "-"
                      )}
                    </td>
                    <td className="py-2 text-right">
                      <button
                        className="text-ink-3 hover:text-neg"
                        onClick={() => handleDelete(s.id)}
                        title="删除"
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        {/* 新建店铺 */}
        <Card title="新建店铺" hint="或由数据导入按店铺名自动归并建店">
          <div className="flex items-end gap-2">
            <div className="flex-1">
              <div className="text-[11px] font-semibold text-ink-2 mb-1">store_id（核心店名）</div>
              <input
                value={newStore.store_id}
                onChange={(e) => setNewStore({ ...newStore, store_id: e.target.value })}
                className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] focus:outline-none focus:border-primary"
              />
            </div>
            <div className="flex-1">
              <div className="text-[11px] font-semibold text-ink-2 mb-1">展示店名</div>
              <input
                value={newStore.store_name}
                onChange={(e) => setNewStore({ ...newStore, store_name: e.target.value })}
                className="w-full border border-border rounded px-2.5 py-1.5 text-[12px] focus:outline-none focus:border-primary"
              />
            </div>
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">平台</div>
              <select
                value={newStore.platform}
                onChange={(e) => setNewStore({ ...newStore, platform: e.target.value })}
                className="border border-border rounded px-2 py-1.5 text-[12px] focus:outline-none focus:border-primary"
              >
                <option value="tmall">天猫</option>
                <option value="jd">京东</option>
                <option value="douyin">抖音</option>
                <option value="other">其他</option>
              </select>
            </div>
            <button
              onClick={handleCreate}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded bg-primary text-white text-[12px] hover:bg-primary-hover"
            >
              <Plus size={14} /> 创建
            </button>
          </div>
        </Card>
      </div>

      {selected && (
        <StoreModal store={selected} onClose={() => setSelected(null)} />
      )}
    </div>
  );
}

/* ==================== 店铺模态框（店铺信息 + 概览图表） ==================== */

interface StoreDetail extends Store {
  products: { product_id: string; product_title: string | null; image_url: string | null; sales_count: number | null; good_review_rate: number | null; return_rate: number | null; price_min: number | null; price_max: number | null }[];
  members: Member[];
  aliases: Alias[];
}

function StoreModal({ store, onClose }: { store: Store; onClose: () => void }) {
  const [detail, setDetail] = useState<StoreDetail | null>(null);
  const [overview, setOverview] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [d, ov] = await Promise.all([
        api.storeDetail(store.id),
        api.overview(store.store_id),
      ]);
      setDetail(d as StoreDetail);
      setOverview(ov);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, [store.id, store.store_id]);

  useEffect(() => {
    load();
  }, [load]);

  const handleAddMember = async () => {
    if (!detail) return;
    const uid = window.prompt("用户标识 user_id");
    if (!uid) return;
    await api.addMember(detail.id, { user_id: uid, role: "operator" });
    const d = await api.storeDetail(detail.id);
    setDetail(d as StoreDetail);
  };

  const handleRemoveMember = async (mid: number) => {
    if (!detail) return;
    await api.removeMember(detail.id, mid);
    const d = await api.storeDetail(detail.id);
    setDetail(d as StoreDetail);
  };

  const handleConfirmAlias = async (aid: number, confirmed: boolean) => {
    if (!detail) return;
    await api.confirmAlias(detail.id, aid, { confirmed });
    const d = await api.storeDetail(detail.id);
    setDetail(d as StoreDetail);
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/30 flex items-center justify-center p-6" onClick={onClose}>
      <div
        className="bg-card border border-border rounded-lg shadow-xl w-full max-w-5xl max-h-[92vh] flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2 px-5 py-3.5 border-b border-border">
          <span className="font-semibold text-ink text-[14px]">{store.store_name}</span>
          <span className="text-[11px] text-ink-3">{store.store_id}</span>
          <Link
            to={`/stores/${store.id}`}
            className="inline-flex items-center gap-0.5 text-[11px] text-primary hover:underline"
            title="进入店铺页"
          >
            店铺页 <ExternalLink size={11} />
          </Link>
          <button onClick={onClose} className="ml-auto text-ink-3 hover:text-ink">
            <X size={16} />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
          {loading ? (
            <div className="py-12 text-center text-[12px] text-ink-3">加载中…</div>
          ) : error ? (
            <div className="py-12 text-center text-[12px] text-neg">{error}</div>
          ) : (
            <>
              {/* 第一部分：店铺信息 */}
              <Card title="店铺信息">
                <div className="grid grid-cols-4 gap-x-6 gap-y-3 text-[13px]">
                  <div>
                    <div className="text-[11px] text-ink-3 mb-0.5">店铺名</div>
                    <div className="text-ink">{store.store_name}</div>
                  </div>
                  <div>
                    <div className="text-[11px] text-ink-3 mb-0.5">平台</div>
                    <div className="text-ink-2">{store.platform || "-"}</div>
                  </div>
                  <div>
                    <div className="text-[11px] text-ink-3 mb-0.5">负责人</div>
                    <div className="text-ink-2">{store.owner || "未设置"}</div>
                  </div>
                  <div>
                    <div className="text-[11px] text-ink-3 mb-0.5">状态</div>
                    <Badge tone={store.status === "active" ? "green" : "gray"}>{store.status || "-"}</Badge>
                  </div>
                  <div>
                    <div className="text-[11px] text-ink-3 mb-0.5">原声</div>
                    <div className="text-ink-2">{store.voice_count}</div>
                  </div>
                  <div>
                    <div className="text-[11px] text-ink-3 mb-0.5">商品数</div>
                    <div className="text-ink-2">{store.product_count}</div>
                  </div>
                  <div>
                    <div className="text-[11px] text-ink-3 mb-0.5">好评率</div>
                    <div className="text-ink-2">{store.good_review_rate != null ? `${store.good_review_rate}%` : "-"}</div>
                  </div>
                  <div>
                    <div className="text-[11px] text-ink-3 mb-0.5">退货率</div>
                    <div className="text-ink-2">{store.return_rate != null ? `${store.return_rate}%` : "-"}</div>
                  </div>
                </div>

                {/* 成员 + 别名 */}
                <div className="grid grid-cols-2 gap-4 mt-4">
                  <div className="bg-bg border border-border rounded p-3">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-[12px] font-semibold text-ink-2">成员（{detail?.members.length ?? 0}）</span>
                      <button
                        onClick={handleAddMember}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded border border-border text-[11px] hover:border-primary hover:text-primary"
                      >
                        <UserPlus size={12} /> 添加
                      </button>
                    </div>
                    <div className="space-y-1.5">
                      {(detail?.members ?? []).length === 0 && (
                        <div className="text-[11px] text-ink-3">暂无成员</div>
                      )}
                      {(detail?.members ?? []).map((m) => (
                        <div key={m.id} className="flex items-center justify-between gap-2 py-1 border-b border-border/40 last:border-0">
                          <div>
                            <div className="text-[12px] font-medium">{m.display_name || m.user_id}</div>
                            <div className="text-[11px] text-ink-3">{ROLE_LABEL[m.role] || m.role}{m.is_admin ? " · 管理员" : ""}</div>
                          </div>
                          <button className="text-ink-3 hover:text-neg" onClick={() => handleRemoveMember(m.id)}>
                            <Trash2 size={13} />
                          </button>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="bg-bg border border-border rounded p-3">
                    <div className="text-[12px] font-semibold text-ink-2 mb-2">店铺名归并</div>
                    <div className="space-y-1.5">
                      {(detail?.aliases ?? []).length === 0 && (
                        <div className="text-[11px] text-ink-3">无别名记录</div>
                      )}
                      {(detail?.aliases ?? []).map((a) => (
                        <div key={a.id} className="flex items-center justify-between gap-2 py-1 border-b border-border/40 last:border-0">
                          <div className="min-w-0">
                            <div className="text-[12px] truncate">{a.alias}</div>
                            <div className="text-[11px] text-ink-3">来源：{a.source}</div>
                          </div>
                          {a.confirmed ? (
                            <Badge tone="green">已确认</Badge>
                          ) : (
                            <button
                              className="inline-flex items-center gap-1 text-primary text-[12px] hover:underline"
                              onClick={() => handleConfirmAlias(a.id, true)}
                            >
                              <CheckCircle2 size={13} /> 确认归并
                            </button>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </Card>

              {/* 第二部分：店铺概览图表 */}
              <Card title="店铺概览" hint="该店铺品类声量 / 情感分布 / 每日声量趋势">
                {!overview ? (
                  <div className="py-8 text-center text-[12px] text-ink-3">暂无概览数据</div>
                ) : (
                  <div className="grid grid-cols-12 gap-4">
                    <div className="col-span-4">
                      <div className="text-[11px] font-semibold text-ink-2 mb-2">品类声量分布</div>
                      <EChart height={260} option={storeProductDonut(overview.per_product)} />
                    </div>
                    <div className="col-span-4">
                      <div className="text-[11px] font-semibold text-ink-2 mb-2">情感分布</div>
                      <EChart height={260} option={storeSentiment(overview.sentiment_dist)} />
                    </div>
                    <div className="col-span-4">
                      <div className="text-[11px] font-semibold text-ink-2 mb-2">每日声量趋势</div>
                      <EChart height={260} option={storeTrend(overview.daily_trend)} />
                    </div>
                  </div>
                )}
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

/* ==================== 店铺概览图表 ==================== */

function storeProductDonut(rows: { product_id: string; product_title: string; count: number }[]): echarts.EChartsOption {
  const short = (s: string) => (s.length > 12 ? `${s.slice(0, 12)}…` : s);
  const main = rows.slice(0, 5).map((x) => ({
    name: short(x.product_title || x.product_id),
    full: x.product_title || x.product_id,
    value: x.count,
  }));
  const rest = rows.slice(5).reduce((s, r) => s + r.count, 0);
  const items = rest > 0 ? [...main, { name: "其他", full: "其他品类", value: rest }] : main;
  return {
    tooltip: {
      trigger: "item",
      formatter: (p: any) => `${p?.data?.full ?? p?.name ?? ""}<br/>${p?.data?.value ?? 0} 条（${p?.percent ?? 0}%）`,
    },
    legend: { bottom: 0, type: "scroll", icon: "circle", textStyle: { fontSize: 11, color: COLORS.text2 } },
    series: [
      {
        type: "pie",
        radius: ["52%", "74%"],
        center: ["50%", "46%"],
        avoidLabelOverlap: true,
        minAngle: 3,
        itemStyle: { borderColor: "#fff", borderWidth: 2 },
        label: { show: false },
        emphasis: { label: { show: true, fontSize: 12, color: COLORS.text, formatter: "{b}" } },
        data: items.map((it, i) => ({
          name: it.name,
          full: it.full,
          value: it.value,
          itemStyle: { color: i < CATEGORY.length ? CATEGORY[i] : COLORS.neutral },
        })),
      },
    ],
  };
}

function storeSentiment(dist: Record<string, number>): echarts.EChartsOption {
  const s = normalizeSentiment(dist);
  const rows = SENTIMENT.map((m) => ({ name: m.label, value: s[m.key as "positive" | "neutral" | "negative"], color: m.color }));
  return {
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, formatter: "{b}：{c} 条" },
    grid: { left: 8, right: 24, top: 8, bottom: 8, containLabel: true },
    xAxis: {
      type: "value",
      splitLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "category",
      data: rows.map((r) => r.name),
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: COLORS.text, fontSize: 12 },
    },
    series: [
      {
        type: "bar",
        data: rows.map((r) => ({ value: r.value, itemStyle: { color: r.color, borderRadius: [0, 3, 3, 0] } })),
        barWidth: 16,
        label: { show: true, position: "right", color: COLORS.text2, fontSize: 11, formatter: "{c}" },
      },
    ],
  };
}

function storeTrend(trend: Record<string, number>): echarts.EChartsOption {
  const days = Object.entries(trend)
    .sort((a, b) => (a[0] < b[0] ? -1 : 1))
    .slice(-14);
  return {
    tooltip: {
      trigger: "axis",
      formatter: (p: any) => `${p?.[0]?.axisValue ?? ""}<br/>声量：<b>${p?.[0]?.value ?? 0}</b>`,
    },
    grid: { left: 8, right: 16, top: 16, bottom: 8, containLabel: true },
    xAxis: {
      type: "category",
      data: days.map((d) => dayLabel(d[0])),
      boundaryGap: false,
      axisLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    yAxis: {
      type: "value",
      splitLine: { lineStyle: { color: COLORS.grid } },
      axisLabel: { color: COLORS.text2, fontSize: 11 },
    },
    series: [
      {
        type: "line",
        data: days.map((d) => d[1]),
        smooth: true,
        symbol: "circle",
        symbolSize: 6,
        lineStyle: { color: COLORS.primary, width: 2 },
        itemStyle: { color: COLORS.primary },
        areaStyle: { color: "rgba(37,99,235,0.12)" },
      },
    ],
  };
}
