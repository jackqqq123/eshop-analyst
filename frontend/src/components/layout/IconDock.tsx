/** 图标 Dock（方向C「舱」）：左侧 56px 冷色导航坞，暖琥珀激活项 */
import { Link, useLocation } from "react-router-dom";
import {
  LayoutDashboard, Search, Target, FileText, ClipboardList, Settings, Store,
  Upload, Ticket, Grid3X3, Menu, X,
} from "lucide-react";
import { useEffect, useState } from "react";

const NAV = [
  { to: "/data-entry", label: "数据录入", icon: Upload },
  { to: "/overview", label: "概览", icon: LayoutDashboard },
  { to: "/topics", label: "问题挖掘", icon: Search },
  { to: "/sku-topic-report", label: "退货归因", icon: Grid3X3 },
  { to: "/opportunities", label: "改进机会", icon: Target },
  { to: "/improvement-tracking", label: "改进跟踪", icon: FileText },
  { to: "/decisions", label: "OA工单", icon: Ticket },
  { to: "/reports", label: "报告中心", icon: ClipboardList },
  { to: "/store-admin", label: "店铺管理", icon: Store },
  { to: "/settings", label: "设置", icon: Settings },
];

function isActive(to: string, pathname: string): boolean {
  if (pathname === to) return true;
  if (to === "/improvement-tracking")
    return pathname === "/suggestions" || pathname === "/closed-loop";
  return false;
}

export default function IconDock() {
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  // tooltip 用 fixed 定位：脱离 aside 的 overflow 上下文，避免探出 dock 触发横向滚动条
  const [tip, setTip] = useState<{ label: string; top: number } | null>(null);

  // 路由变化时关闭移动抽屉
  useEffect(() => {
    setMobileOpen(false);
    setTip(null);
  }, [location.pathname]);

  const dockInner = (
    <>
      {/* 品牌徽记：暖琥珀时刻 */}
      <span className="w-9 h-9 mb-4 rounded-xl bg-gradient-to-br from-orange-400 to-amber-500 text-primary-ink flex items-center justify-center shadow-glow shrink-0" aria-label="客户原声分析平台 LOGO">
        <svg width="19" height="19" viewBox="0 0 24 24" fill="none">
          <path d="M4 12h2.5l2-4 3 8 2.5-5.5L15 14h5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="19.5" cy="9" r="1.5" fill="currentColor" />
        </svg>
      </span>

      {NAV.map((it) => {
        const active = isActive(it.to, location.pathname);
        return (
          <Link
            key={it.to}
            to={it.to}
            title={it.label}
            onMouseEnter={(e) => {
              const r = e.currentTarget.getBoundingClientRect();
              setTip({ label: it.label, top: r.top + r.height / 2 });
            }}
            onMouseLeave={() => setTip(null)}
            className={`relative group w-10 h-10 rounded-xl flex items-center justify-center shrink-0 transition-colors ${
              active
                ? "bg-primary-soft text-primary"
                : "text-ink-3 hover:bg-card hover:text-ink-2"
            }`}
          >
            <it.icon size={18} className="shrink-0" />
            {/* 激活指示条 */}
            {active && <span className="absolute left-[-0px] inset-y-2.5 w-[2.5px] rounded-full bg-primary" />}
          </Link>
        );
      })}

      <div className="mt-auto pt-4 text-[9px] text-ink-3" style={{ writingMode: "vertical-rl" }}>
        舱 · 2026
      </div>

      {/* tooltip（fixed，脱离 aside overflow；不参与 aside 的 scrollWidth） */}
      {tip && (
        <div
          className="fixed left-[72px] px-2.5 py-1 text-[11px] text-ink-2 bg-card border border-border rounded-md whitespace-nowrap pointer-events-none z-50"
          style={{ top: tip.top, transform: "translateY(-50%)" }}
        >
          {tip.label}
        </div>
      )}
    </>
  );

  return (
    <>
      {/* 桌面：56px 图标 dock */}
      <aside className="hidden md:flex w-[64px] flex-col items-center bg-panel border-r border-border h-screen sticky top-0 shrink-0 z-30 py-4 gap-1 overflow-x-hidden overflow-y-auto">
        {dockInner}
      </aside>

      {/* 移动：汉堡按钮 */}
      <button
        onClick={() => setMobileOpen(true)}
        className="md:hidden fixed top-3 left-3 z-40 w-8 h-8 rounded-md bg-card border border-border flex items-center justify-center text-ink-2"
        aria-label="打开菜单"
      >
        <Menu size={16} />
      </button>

      {/* 移动抽屉：直立 nav 列表 */}
      {mobileOpen && (
        <div className="md:hidden fixed inset-0 z-50">
          <div className="absolute inset-0 bg-black/50" onClick={() => setMobileOpen(false)} />
          <div className="absolute left-0 top-0 bottom-0 w-56 bg-card border-r border-border p-3 overflow-y-auto">
            <div className="flex items-center gap-2.5 px-2 pb-3 border-b border-border mb-2">
              <span className="w-7 h-7 rounded-lg bg-gradient-to-br from-orange-400 to-amber-500 text-primary-ink flex items-center justify-center shrink-0">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none">
                  <path d="M4 12h2.5l2-4 3 8 2.5-5.5L15 14h5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  <circle cx="19.5" cy="9" r="1.5" fill="currentColor" />
                </svg>
              </span>
              <span className="text-[13px] font-semibold text-ink">客户原声洞察</span>
            </div>
            {NAV.map((it) => {
              const active = isActive(it.to, location.pathname);
              return (
                <Link
                  key={it.to}
                  to={it.to}
                  className={`flex items-center gap-3 h-9 px-2.5 rounded-md text-[13px] mb-0.5 ${
                    active ? "bg-primary-soft text-primary font-medium" : "text-ink-2 hover:bg-card hover:text-ink"
                  }`}
                >
                  <it.icon size={16} className="shrink-0" />
                  <span>{it.label}</span>
                </Link>
              );
            })}
          </div>
          <button
            onClick={() => setMobileOpen(false)}
            className="absolute left-[236px] top-3 w-8 h-8 rounded-md bg-card border border-border flex items-center justify-center text-ink-2"
            aria-label="关闭菜单"
          >
            <X size={16} />
          </button>
        </div>
      )}
    </>
  );
}

