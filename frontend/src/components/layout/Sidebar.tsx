/** 侧边栏导航（Commerce Copilot）：固定 16rem，可折叠至 3rem 图标栏（Ctrl/Cmd+B），移动端抽屉 */

import { useEffect, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  LayoutDashboard, Search, Target, FileText, ClipboardList, Settings, Store,
  Upload, BookOpen, PlugZap, Ticket, Grid3X3, Menu, X,
} from "lucide-react";

const NAV = [
  {
    group: "产品",
    items: [
      { to: "/data-entry", label: "数据录入", icon: Upload },
      { to: "/overview", label: "概览", icon: LayoutDashboard },
    ],
  },
  {
    group: "分析",
    items: [
      { to: "/topics", label: "问题挖掘", icon: Search },
      { to: "/sku-topic-report", label: "退货归因", icon: Grid3X3 },
      { to: "/opportunities", label: "改进机会", icon: Target },
      { to: "/improvement-tracking", label: "改进跟踪", icon: FileText },
      { to: "/decisions", label: "OA工单", icon: Ticket },
    ],
  },
  {
    group: "运营",
    items: [
      { to: "/reports", label: "报告中心", icon: ClipboardList },
      { to: "/store-admin", label: "店铺管理", icon: Store },
      { to: "/integrations", label: "反馈对接", icon: PlugZap },
      { to: "/tech-docs", label: "技术文档", icon: BookOpen },
      { to: "/settings", label: "设置", icon: Settings },
    ],
  },
];

const COLLAPSE_KEY = "eshop_sidebar_collapsed";

export default function Sidebar() {
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(() => {
    try {
      return localStorage.getItem(COLLAPSE_KEY) === "1";
    } catch {
      return false;
    }
  });
  const [mobileOpen, setMobileOpen] = useState(false);

  // Ctrl/Cmd+B 切换折叠
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "b") {
        e.preventDefault();
        setCollapsed((c) => {
          const next = !c;
          try {
            localStorage.setItem(COLLAPSE_KEY, next ? "1" : "0");
          } catch { /* ignore */ }
          return next;
        });
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  // 路由变化时关闭移动抽屉
  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  const inner = (
    <aside className={`flex h-full flex-col ${collapsed ? "w-[64px]" : "w-64"} transition-[width] duration-200 ease-linear bg-card border-r border-border`}>
      {/* LOGO：客户原声 → 声波汇聚 → 洞察（暖琥珀品牌时刻） */}
      <div className={`px-4 py-4 border-b border-border flex items-center gap-2.5 ${collapsed ? "justify-center" : ""}`}>
        <span className="w-7 h-7 shrink-0 rounded-md bg-gradient-to-br from-orange-400 to-amber-500 text-white flex items-center justify-center shadow-lift-sm">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-label="客户原声分析平台 LOGO">
            <path d="M4 12h2.5l2-4 3 8 2.5-5.5L15 14h5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            <circle cx="19.5" cy="9" r="1.5" fill="currentColor" />
          </svg>
        </span>
        {!collapsed && (
          <div className="min-w-0">
            <div className="font-bold text-[14px] text-ink leading-tight truncate">客户原声洞察</div>
            <div className="text-[11px] text-ink-3 mt-0.5">从原声到决策</div>
          </div>
        )}
      </div>

      <nav className="flex-1 overflow-y-auto px-2 py-2">
        {NAV.map((g) => (
          <div key={g.group}>
            {!collapsed && (
              <div className="text-[11px] text-ink-3 uppercase px-2.5 pt-3 pb-1.5 tracking-wider">{g.group}</div>
            )}
            {g.items.map((it) => {
              const active =
                location.pathname === it.to ||
                (it.to === "/improvement-tracking" &&
                  (location.pathname === "/suggestions" || location.pathname === "/closed-loop"));
              return (
                <Link
                  key={it.to}
                  to={it.to}
                  title={collapsed ? it.label : undefined}
                  className={`flex items-center gap-2.5 h-8 px-2.5 rounded-md text-[13px] mb-0.5 transition-colors ${
                    active
                      ? "bg-primary-soft text-primary font-medium"
                      : "text-ink-2 hover:bg-bg hover:text-primary"
                  } ${collapsed ? "justify-center px-0" : ""}`}
                >
                  <it.icon size={16} className="shrink-0" />
                  {!collapsed && <span className="truncate">{it.label}</span>}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>
      <div className={`p-3 border-t border-border text-[11px] text-ink-3 ${collapsed ? "text-center px-0" : ""}`}>
        {collapsed ? "© 26" : "原型 · 2026-08 批次"}
      </div>
    </aside>
  );

  return (
    <>
      {/* 移动端：汉堡按钮（md 以下） */}
      <button
        onClick={() => setMobileOpen(true)}
        className="md:hidden fixed top-3 left-3 z-40 w-8 h-8 rounded-md bg-card border border-border flex items-center justify-center text-ink-2"
        aria-label="打开菜单"
      >
        <Menu size={16} />
      </button>

      {/* 桌面侧栏 */}
      <div className="hidden md:block sticky top-0 h-screen shrink-0 z-30">{inner}</div>

      {/* 移动抽屉 */}
      {mobileOpen && (
        <div className="md:hidden fixed inset-0 z-50">
          <div className="absolute inset-0 bg-black/30" onClick={() => setMobileOpen(false)} />
          <div className="absolute left-0 top-0 bottom-0 w-64">{inner}</div>
          <button
            onClick={() => setMobileOpen(false)}
            className="absolute left-[264px] top-3 w-8 h-8 rounded-md bg-card border border-border flex items-center justify-center text-ink-2"
            aria-label="关闭菜单"
          >
            <X size={16} />
          </button>
        </div>
      )}
    </>
  );
}
