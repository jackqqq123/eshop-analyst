/** 页面顶栏：标题 + 全局店铺切换器（选择写入 localStorage，切换后所有页面按店铺过滤）
 *  sticky 56px + backdrop-blur；右侧暖琥珀 AI 入口（品牌时刻）。 */

import { useEffect, useState } from "react";
import { ChevronDown, Store, Sparkles } from "lucide-react";
import { getStoreId, setStoreId, loadStores } from "../../lib/storeFilter";
import { useOpenAssistant } from "../../lib/assistantCtx";

interface StoreOption {
  store_id: string;
  store_name: string;
}

export default function Topbar({
  title,
  subtitle,
}: {
  title: string;
  subtitle?: string;
}) {
  const open = useOpenAssistant();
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
    <header className="sticky top-0 z-20 flex items-center gap-4 px-4 lg:px-6 py-3 h-14 border-b border-border bg-white/80 backdrop-blur">
      <div className="min-w-0">
        <h1 className="text-[18px] font-semibold text-ink leading-tight tracking-[-0.01em]">{title}</h1>
        {subtitle && <div className="text-[12px] text-ink-3 mt-0.5 truncate">{subtitle}</div>}
      </div>
      <div className="ml-auto flex items-center gap-3">
        <div className="flex items-center gap-2 text-[12px] text-ink-2">
          <Store size={14} className="text-ink-3" />
          <span className="hidden sm:inline">店铺</span>
          <div className="relative">
            <select
              value={storeId}
              onChange={(e) => onSelect(e.target.value)}
              className="appearance-none h-8 bg-bg border border-border rounded-md pl-3 pr-8 text-[12px] text-ink cursor-pointer focus:outline-none focus:border-primary focus:ring-[3px] focus:ring-primary/20"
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

        {/* AI 副驾入口：暖琥珀品牌时刻 */}
        {open && (
          <button
            onClick={open}
            className="btn-brand"
            aria-label="打开 AI 副驾"
          >
            <Sparkles size={15} />
            <span className="hidden sm:inline">AI 副驾</span>
          </button>
        )}
      </div>
    </header>
  );
}
