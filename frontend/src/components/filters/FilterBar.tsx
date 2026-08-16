/** 主题/机会页筛选栏：商品 + 时间维度（localStorage 由页面层持久化）（V2-M2 F7） */

import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import type { Product } from "../../types/api";

export interface FilterBarProps {
  storeId: string;
  productId: string;
  onProductId: (v: string) => void;
  window: string;
  onWindow: (v: string) => void;
  start: string;
  end: string;
  onStart: (v: string) => void;
  onEnd: (v: string) => void;
  types?: string[];
  opportunityType?: string;
  onOpportunityType?: (v: string) => void;
}

const WINDOW_OPTIONS = [
  { value: "", label: "全部时间" },
  { value: "1m", label: "近 1 月" },
  { value: "7d", label: "近 7 天" },
  { value: "custom", label: "自定义" },
];

const inputCls =
  "h-8 px-2.5 rounded-md border border-border bg-card text-[12px] text-ink focus:outline-none focus:border-primary focus:ring-[3px] focus:ring-primary/20";

export default function FilterBar(props: FilterBarProps) {
  const [products, setProducts] = useState<Product[]>([]);

  useEffect(() => {
    (async () => {
      try {
        const rows = (await api.products({ store_id: props.storeId })) as Product[];
        setProducts(rows);
      } catch {
        setProducts([]);
      }
    })();
  }, [props.storeId]);

  const showCustom = props.window === "custom";

  return (
    <div className="px-4 lg:px-6 pt-4 flex flex-wrap items-center gap-2">
      {/* 商品筛选 */}
      <select
        className={inputCls}
        value={props.productId}
        onChange={(e) => props.onProductId(e.target.value)}
        title="按商品筛选"
      >
        <option value="">全部商品</option>
        {products.map((p) => (
          <option key={p.product_id} value={p.product_id}>
            {p.product_title || p.product_id}
          </option>
        ))}
      </select>

      {/* 时间维度 */}
      <select
        className={inputCls}
        value={props.window}
        onChange={(e) => props.onWindow(e.target.value)}
        title="时间维度"
      >
        {WINDOW_OPTIONS.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
      {showCustom && (
        <>
          <input
            type="date"
            className={inputCls}
            value={props.start}
            onChange={(e) => props.onStart(e.target.value)}
          />
          <span className="text-[11px] text-ink-3">至</span>
          <input
            type="date"
            className={inputCls}
            value={props.end}
            onChange={(e) => props.onEnd(e.target.value)}
          />
        </>
      )}

      {/* 机会类型筛选（仅机会页） */}
      {props.types && props.types.length > 0 && (
        <select
          className={inputCls}
          value={props.opportunityType || ""}
          onChange={(e) => props.onOpportunityType?.(e.target.value)}
          title="机会类型"
        >
          <option value="">全部类型</option>
          {props.types.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
      )}
    </div>
  );
}
