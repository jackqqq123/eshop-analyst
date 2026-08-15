/** 店铺页（V2-M2 F5）：店铺信息 + 店内商品列表 + 该店改进机会聚合 */

import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ExternalLink, Store } from "lucide-react";
import { api } from "../lib/api";
import type { Product, ProductOpportunity } from "../types/api";
import { Card, Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";

interface StoreDetail {
  id: number;
  store_id: string;
  store_name: string;
  platform: string;
  owner: string | null;
  status: string;
  products: Product[];
  opportunities: ProductOpportunity[];
  aliases: { id: number; alias: string; source: string; confirmed: boolean }[];
}

export default function StorePage() {
  const { sid = "" } = useParams();
  const [detail, setDetail] = useState<StoreDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const d = await api.storeDetail(Number(sid));
        setDetail(d as StoreDetail);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    })();
  }, [sid]);

  if (loading) return <AsyncState msg="加载中…" />;
  if (error || !detail) return <AsyncState msg={error || "店铺不存在"} error />;

  return (
    <div>
      <Topbar title={detail.store_name} subtitle={`店铺页 · ${detail.store_id}`} />

      <div className="px-6 pt-5 pb-6 space-y-3">
        {/* 店铺信息 */}
        <Card title="店铺信息" className="flex items-start gap-4">
          <div className="w-16 h-16 rounded border border-border bg-bg flex items-center justify-center">
            <Store size={28} className="text-ink-3" />
          </div>
          <div className="grid grid-cols-3 gap-x-6 gap-y-2 text-[13px] flex-1">
            <div>
              <div className="text-[11px] text-ink-3 mb-0.5">店铺名</div>
              <div className="text-ink">{detail.store_name}</div>
            </div>
            <div>
              <div className="text-[11px] text-ink-3 mb-0.5">平台</div>
              <div className="text-ink-2">{detail.platform || "-"}</div>
            </div>
            <div>
              <div className="text-[11px] text-ink-3 mb-0.5">负责人</div>
              <div className="text-ink-2">{detail.owner || "未设置"}</div>
            </div>
            <div>
              <div className="text-[11px] text-ink-3 mb-0.5">店内商品</div>
              <div className="text-ink-2">{detail.products.length}</div>
            </div>
            <div>
              <div className="text-[11px] text-ink-3 mb-0.5">改进机会</div>
              <div className="text-ink-2">{detail.opportunities.length}</div>
            </div>
            <div>
              <div className="text-[11px] text-ink-3 mb-0.5">店铺名别名</div>
              <div className="flex flex-wrap gap-1">
                {(detail.aliases || []).map((a) => (
                  <Badge key={a.id} tone={a.confirmed ? "green" : "amber"}>{a.alias}</Badge>
                ))}
                {(detail.aliases || []).length === 0 && <span className="text-[12px] text-ink-3">无</span>}
              </div>
            </div>
          </div>
        </Card>

        {/* 店内商品 */}
        <Card title="店内商品" hint={`${detail.products.length} 个商品，点击进入商品页`}>
          {detail.products.length === 0 ? (
            <div className="text-[12px] text-ink-3 py-2">暂无商品，请先导入评论/订单数据</div>
          ) : (
            <table className="w-full text-[12px]">
              <thead>
                <tr className="text-left text-[11px] text-ink-3 border-b border-border">
                  <th className="py-2 pr-3 font-medium">商品</th>
                  <th className="py-2 pr-3 font-medium text-right">销量</th>
                  <th className="py-2 pr-3 font-medium text-right">单价区间</th>
                  <th className="py-2 pr-3 font-medium text-right">好评率</th>
                  <th className="py-2 pr-3 font-medium text-right">退货率</th>
                </tr>
              </thead>
              <tbody>
                {detail.products.map((p) => (
                  <tr key={p.product_id} className="border-b border-border/60 hover:bg-bg">
                    <td className="py-2 pr-3 max-w-[320px]">
                      <Link to={`/products/${encodeURIComponent(p.product_id)}`} className="flex items-center gap-2 group">
                        {p.image_url ? (
                          <img src={p.image_url} alt="" className="w-8 h-8 object-cover rounded border border-border" referrerPolicy="no-referrer" />
                        ) : (
                          <span className="w-8 h-8 rounded border border-dashed border-border inline-block" />
                        )}
                        <span className="text-ink truncate group-hover:text-primary">{p.product_title || p.product_id}</span>
                        <ExternalLink size={12} className="text-ink-3 opacity-0 group-hover:opacity-100 shrink-0" />
                      </Link>
                    </td>
                    <td className="py-2 pr-3 text-right text-ink-2">{p.sales_count ?? "-"}</td>
                    <td className="py-2 pr-3 text-right text-ink-2">
                      {p.price_min == null ? "-" : `¥${p.price_min} ~ ¥${p.price_max}`}
                    </td>
                    <td className="py-2 pr-3 text-right text-ink-2">{p.good_review_rate == null ? "暂无" : `${p.good_review_rate}%`}</td>
                    <td className="py-2 pr-3 text-right text-ink-2">{p.return_rate == null ? "-" : `${p.return_rate}%`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </Card>

        {/* 该店改进机会 */}
        <Card title="该店改进机会聚合" hint={`${detail.opportunities.length} 条，按机会分降序`}>
          {detail.opportunities.length === 0 ? (
            <div className="text-[12px] text-ink-3 py-2">暂无改进机会</div>
          ) : (
            <div className="grid grid-cols-2 gap-2">
              {detail.opportunities.map((o) => (
                <Link
                  key={o.id}
                  to={o.product_id ? `/products/${encodeURIComponent(o.product_id)}` : "/opportunities"}
                  className="flex items-center gap-3 bg-bg border border-border rounded px-3 py-2 hover:border-primary group"
                >
                  <span className="text-[14px] font-bold text-primary w-12 shrink-0">{o.opportunity_score}</span>
                  <div className="min-w-0 flex-1">
                    <div className="text-[12px] text-ink truncate group-hover:text-primary">{o.topic_name || "-"}</div>
                    <div className="text-[11px] text-ink-3 truncate">{o.product_name || o.product_id || ""}</div>
                  </div>
                  {o.topic_category && <Badge tone="blue">{o.topic_category}</Badge>}
                  <span className="text-[11px] text-ink-3 shrink-0">声量 {o.voice_count ?? 0}</span>
                </Link>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
