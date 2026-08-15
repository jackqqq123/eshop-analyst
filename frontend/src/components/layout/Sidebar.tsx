/** 侧边栏导航 */

import { Link, useLocation } from "react-router-dom";
import { LayoutDashboard, Search, Target, FileText, ClipboardList, Settings, Store, Upload, BookOpen, PlugZap, Ticket, Grid3X3 } from "lucide-react";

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

export default function Sidebar() {
  const location = useLocation();
  return (
    <aside className="w-[220px] shrink-0 bg-card border-r border-border h-screen sticky top-0 flex flex-col">
      <div className="px-4 py-4 border-b border-border">
        <div className="flex items-center gap-2 font-bold text-[15px]">
          <span className="w-6 h-6 bg-primary text-white rounded flex items-center justify-center">
            {/* LOGO：客户原声 → 声波汇聚 → 洞察 */}
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-label="客户原声分析平台 LOGO">
              <path d="M4 12h2.5l2-4 3 8 2.5-5.5L15 14h5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
              <circle cx="19.5" cy="9" r="1.5" fill="currentColor" />
            </svg>
          </span>
          客户原声分析平台
        </div>
        <div className="text-[11px] text-ink-3 mt-1">从原声到决策</div>
      </div>
      <nav className="flex-1 p-2 overflow-y-auto">
        {NAV.map((g) => (
          <div key={g.group}>
            <div className="text-[11px] text-ink-3 uppercase px-2 pt-3 pb-1 tracking-wider">{g.group}</div>
            {g.items.map((it) => {
              const active = location.pathname === it.to;
              return (
                <Link
                  key={it.to}
                  to={it.to}
                  className={`flex items-center gap-2 px-2.5 py-2 rounded text-[13px] mb-0.5 ${
                    active ? "bg-primary-soft text-primary font-semibold" : "text-ink-2 hover:bg-primary-soft hover:text-primary"
                  }`}
                >
                  <it.icon size={15} />
                  {it.label}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>
      <div className="p-3 border-t border-border text-[11px] text-ink-3">原型 · 2026-08 批次</div>
    </aside>
  );
}
