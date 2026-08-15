/** 产品统计时间跨度配置页（V2-M4 F2）
 * 每产品配置 stats_start_date / stats_window_days / use_custom_window / notes
 * 生效：metrics/overview 与 products/{pid} 未显式传 window 时按此计算窗口
 */

import { useCallback, useEffect, useState } from "react";
import { Loader2, Save } from "lucide-react";
import { api } from "../lib/api";
import type { ProductSetting } from "../types/api";
import { Badge, Card } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";
import { useStoreId } from "../lib/storeFilter";

interface ProductRow {
  product_id: string;
  product_title: string | null;
  stats_start_date: string;
  stats_window_days: number;
  use_custom_window: boolean;
  notes: string;
}

export default function ProductSettings() {
  const storeId = useStoreId();
  const [products, setProducts] = useState<{ product_id: string; product_title: string | null }[]>([]);
  const [settings, setSettings] = useState<Record<string, ProductSetting>>({});
  const [form, setForm] = useState<Record<string, ProductRow>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [prods, sets] = await Promise.all([api.products({ store_id: storeId }), api.productSettings()]);
      const p = prods as { product_id: string; product_title: string | null }[];
      const s = sets as ProductSetting[];
      setProducts(p);
      const smap: Record<string, ProductSetting> = {};
      for (const x of s) smap[x.product_id] = x;
      setSettings(smap);
      const fm: Record<string, ProductRow> = {};
      for (const x of p) {
        const cur = smap[x.product_id];
        fm[x.product_id] = {
          product_id: x.product_id,
          product_title: x.product_title,
          stats_start_date: cur?.stats_start_date || "",
          stats_window_days: cur?.stats_window_days ?? 30,
          use_custom_window: cur?.use_custom_window ?? false,
          notes: cur?.notes || "",
        };
      }
      setForm(fm);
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

  const update = (pid: string, patch: Partial<ProductRow>) => {
    setForm((f) => ({ ...f, [pid]: { ...f[pid], ...patch } }));
  };

  const save = async (pid: string) => {
    setSavingId(pid);
    setSavedMsg(null);
    try {
      const row = form[pid];
      await api.saveProductSetting(pid, {
        stats_start_date: row.stats_start_date || null,
        stats_window_days: row.stats_window_days,
        use_custom_window: row.use_custom_window,
        notes: row.notes,
      });
      setSavedMsg(`已保存：${pid}`);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSavingId(null);
    }
  };

  const inputCls =
    "w-full border border-border rounded px-2.5 py-1.5 text-[12px] text-ink focus:outline-none focus:border-primary";

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="产品统计配置" subtitle="每产品统计时间跨度（F2）· 覆盖全局默认窗口" />

      <div className="px-6 pt-4 pb-6">
        <Card
          title="统计跨度配置"
          hint={`${products.length} 个商品 · 未启用时保持全局默认窗口`}
        >
          {products.length === 0 ? (
            <AsyncState msg="暂无商品" />
          ) : (
            <div className="space-y-3">
              {products.map((p) => {
                const row = form[p.product_id];
                if (!row) return null;
                const cfg = settings[p.product_id];
                return (
                  <div key={p.product_id} className="border border-border rounded p-3 bg-bg/50">
                    <div className="flex items-center gap-2 mb-2.5">
                      <span className="text-[13px] font-semibold text-ink truncate">{row.product_title || p.product_id}</span>
                      <span className="text-[11px] text-ink-3">{p.product_id}</span>
                      {cfg?.use_custom_window && <Badge tone="blue">自定义窗口已启用</Badge>}
                    </div>
                    <div className="grid grid-cols-4 gap-3 items-end">
                      <div>
                        <div className="text-[11px] font-semibold text-ink-2 mb-1">统计起点（stats_start_date）</div>
                        <input
                          type="date"
                          className={inputCls}
                          value={row.stats_start_date}
                          onChange={(e) => update(p.product_id, { stats_start_date: e.target.value })}
                        />
                      </div>
                      <div>
                        <div className="text-[11px] font-semibold text-ink-2 mb-1">窗口天数（stats_window_days）</div>
                        <input
                          type="number"
                          min={1}
                          max={365}
                          className={inputCls}
                          value={row.stats_window_days}
                          onChange={(e) => update(p.product_id, { stats_window_days: Number(e.target.value) || 30 })}
                        />
                      </div>
                      <div className="flex items-center gap-2 pb-1">
                        <input
                          id={`use-${p.product_id}`}
                          type="checkbox"
                          checked={row.use_custom_window}
                          onChange={(e) => update(p.product_id, { use_custom_window: e.target.checked })}
                          className="w-4 h-4 accent-[#2563EB]"
                        />
                        <label htmlFor={`use-${p.product_id}`} className="text-[12px] text-ink-2">
                          启用自定义窗口
                        </label>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => save(p.product_id)}
                          disabled={savingId === p.product_id}
                          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-primary text-white text-[12px] hover:bg-primary-hover disabled:opacity-60"
                        >
                          {savingId === p.product_id ? <Loader2 size={13} className="animate-spin" /> : <Save size={13} />}
                          保存
                        </button>
                        {cfg && (
                          <span className="text-[11px] text-ink-3">
                            {cfg.updated_at ? `更新 ${cfg.updated_at.replace("T", " ").slice(0, 16)}` : ""}
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="mt-2">
                      <div className="text-[11px] font-semibold text-ink-2 mb-1">备注（notes）</div>
                      <input
                        className={inputCls}
                        value={row.notes}
                        onChange={(e) => update(p.product_id, { notes: e.target.value })}
                        placeholder="如：该品 618 大促后统计口径"
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
          {savedMsg && (
            <div className="mt-3">
              <Badge tone="green">{savedMsg}</Badge>
            </div>
          )}
          <div className="text-[11px] text-ink-3 mt-3">
            生效范围：GET /api/metrics/overview 与 GET /api/products/{"{pid}"} 未显式传 window 时，若该产品 use_custom_window 已启用，
            则按 stats_start_date + stats_window_days 计算统计窗口（窗口 = 起点起 N 天）。
          </div>
        </Card>
      </div>
    </div>
  );
}
