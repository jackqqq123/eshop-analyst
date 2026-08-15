/** 页面顶栏：标题 + 全局产品筛选（静态可交互下拉，暂不联动数据） */

import { useState } from "react";
import { ChevronDown } from "lucide-react";

const PRODUCTS = [
  "全部产品",
  "破壁机",
  "电饭煲",
  "空气炸锅",
  "电水壶",
  "电磁炉",
];

export default function Topbar({ title, subtitle }: { title: string; subtitle?: string }) {
  const [product, setProduct] = useState(PRODUCTS[0]);
  return (
    <header className="flex items-center gap-4 px-6 py-3.5 border-b border-border bg-card">
      <div className="min-w-0">
        <h1 className="text-[16px] font-bold text-ink leading-tight">{title}</h1>
        {subtitle && <div className="text-[12px] text-ink-3 mt-0.5 truncate">{subtitle}</div>}
      </div>
      <div className="ml-auto flex items-center gap-2 text-[12px] text-ink-2">
        <span>产品</span>
        <div className="relative">
          <select
            value={product}
            onChange={(e) => setProduct(e.target.value)}
            className="appearance-none bg-bg border border-border rounded pl-3 pr-8 py-1.5 text-[12px] text-ink cursor-pointer focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/20"
          >
            {PRODUCTS.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
          <ChevronDown
            size={14}
            className="absolute right-2 top-1/2 -translate-y-1/2 text-ink-3 pointer-events-none"
          />
        </div>
      </div>
    </header>
  );
}
