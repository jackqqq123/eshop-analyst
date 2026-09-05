/** 顶部 mini 头（方向C）：crumb + 店铺切换 + 视图段 + AI 入口（品牌时刻） */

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
    <header className="sticky top-0 z-20 flex items-center gap-4 px-5 lg:px-7 h-[52px] border-b border-border bg-bg/80 backdrop-blur">
      {/* 面包屑式页面标题（紧凑） */}
      <div className="min-w-0 flex items-center gap-2">
        <span className="text-[11px] text-ink-3">{subtitle ? "全店 · " : ""}</span>
        <h1 className="text-[15px] font-semibold text-ink leading-tight tracking-[-0.01em] truncate">{title}</h1>
        {subtitle && <span className="hidden lg:inline text-[11px] text-ink-3 truncate">· {subtitle}</span>}
      </div>

      <div className="ml-auto flex items-center gap-3">
        <div className="flex items-center gap-2 text-[12px] text-ink-2">
          <Store size={14} className="text-ink-3" />
          <div className="relative">
            <select
              value={storeId}
              onChange={(e) => onSelect(e.target.value)}
              className="appearance-none h-[30px] bg-panel border border-border rounded-md pl-3 pr-8 text-[12px] text-ink cursor-pointer focus:outline-none focus:border-primary focus:ring-[3px] focus:ring-primary/20"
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
          <button onClick={open} className="btn-brand" aria-label="打开 AI 副驾">
            <Sparkles size={15} />
            <span className="hidden sm:inline">AI 副驾</span>
          </button>
        )}
      </div>
    </header>
  );
}
