/** 页面顶栏：标题 + 全局店铺切换器（选择写入 localStorage，切换后所有页面按店铺过滤） */

import { useEffect, useState } from "react";
import { ChevronDown, Store } from "lucide-react";
import { getStoreId, setStoreId, loadStores } from "../../lib/storeFilter";

interface StoreOption {
  store_id: string;
  store_name: string;
}

export default function Topbar({ title, subtitle }: { title: string; subtitle?: string }) {
  const [stores, setStores] = useState<StoreOption[]>([]);
  const [storeId, setStoreIdState] = useState(getStoreId());

  useEffect(() => {
    loadStores()
      .then((list) => {
        setStores(list as StoreOption[]);
        // 当前选择已不在店铺集时重置为「全部店铺」
        const ids = (list as StoreOption[]).map((s) => s.store_id);
        const cur = getStoreId();
        if (cur && !ids.includes(cur)) setStoreId("");
      })
      .catch(() => undefined);
  }, []);

  const onSelect = (v: string) => {
    setStoreIdState(v);
    setStoreId(v);
  };

  return (
    <header className="flex items-center gap-4 px-6 py-3.5 border-b border-border bg-card">
      <div className="min-w-0">
        <h1 className="text-[16px] font-bold text-ink leading-tight">{title}</h1>
        {subtitle && <div className="text-[12px] text-ink-3 mt-0.5 truncate">{subtitle}</div>}
      </div>
      <div className="ml-auto flex items-center gap-2 text-[12px] text-ink-2">
        <Store size={14} className="text-ink-3" />
        <span>店铺</span>
        <div className="relative">
          <select
            value={storeId}
            onChange={(e) => onSelect(e.target.value)}
            className="appearance-none bg-bg border border-border rounded pl-3 pr-8 py-1.5 text-[12px] text-ink cursor-pointer focus:outline-none focus:border-primary focus:ring-1 focus:ring-primary/20"
          >
            <option value="">全部店铺</option>
            {stores.map((s) => (
              <option key={s.store_id} value={s.store_id}>
                {s.store_name}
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
