/** 通用 UI 组件：KpiCard / Badge / Card / DataTable / PriorityTag（Commerce Copilot 风格） */

import React from "react";

export function Card({ title, hint, children, className = "" }: {
  title?: string; hint?: React.ReactNode; children: React.ReactNode; className?: string;
}) {
  return (
    <div className={`bg-card border border-border rounded-xl p-5 shadow-lift ${className}`}>
      {title && (
        <div className="flex items-center gap-2 text-[14px] font-semibold text-ink mb-3.5">
          {title}
          {hint && <span className="ml-auto text-[11px] font-normal text-ink-3">{hint}</span>}
        </div>
      )}
      {children}
    </div>
  );
}

export function KpiCard({ label, value, sub, tone = "default", icon }: {
  label: string; value: React.ReactNode; sub?: string;
  tone?: "default" | "blue" | "neg" | "pos" | "brand";
  icon?: React.ReactNode;
}) {
  const toneCls =
    tone === "neg" ? "text-neg"
    : tone === "pos" ? "text-pos"
    : tone === "blue" ? "text-primary"
    : tone === "brand" ? "text-primary"
    : "text-ink";
  const iconBg =
    tone === "neg" ? "bg-neg-soft text-neg-text"
    : tone === "pos" ? "bg-pos-soft text-pos-text"
    : tone === "blue" ? "bg-primary-soft text-primary"
    : tone === "brand" ? "bg-primary-soft text-primary"
    : "bg-panel text-ink-2";
  return (
    <div className="bg-card border border-border rounded-xl p-4 shadow-lift">
      <div className="flex items-center gap-2">
        {icon && (
          <span className={`inline-flex items-center justify-center w-6 h-6 rounded-lg ${iconBg}`}>
            {icon}
          </span>
        )}
        <div className="text-[12px] text-ink-2 min-w-0 truncate">{label}</div>
      </div>
      <div className={`kpi-value text-[24px] font-bold mt-1 leading-tight ${toneCls}`}>{value}</div>
      {sub && <div className="text-[11px] text-ink-3 mt-0.5 truncate">{sub}</div>}
    </div>
  );
}

export function Badge({ children, tone = "gray" }: {
  children: React.ReactNode; tone?: "blue" | "red" | "green" | "gray" | "amber";
}) {
  const map = {
    blue: "bg-primary-soft text-primary",
    red: "bg-neg-soft text-neg-text",
    green: "bg-pos-soft text-pos-text",
    amber: "bg-primary-soft text-primary",
    gray: "bg-panel text-ink-2",
  };
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-medium whitespace-nowrap ${map[tone]}`}>
      {children}
    </span>
  );
}

export function PriorityTag({ p }: { p: string }) {
  const cls =
    p === "P0" ? "bg-neg-soft text-neg-text font-bold"
    : p === "P1" ? "bg-primary-soft text-primary font-bold"
    : "bg-panel text-ink-2 font-semibold";
  return <span className={`px-2 py-0.5 rounded-md text-[11px] ${cls}`}>{p}</span>;
}

export function StatusTag({ s }: { s: string }) {
  const map: Record<string, string> = {
    draft: "bg-panel text-ink-2",
    reviewed: "bg-primary-soft text-primary",
    approved: "bg-pos-soft text-pos-text",
    implemented: "bg-primary-soft text-primary",
    closed: "bg-panel text-ink-3",
    open: "bg-panel text-ink-2",
    in_progress: "bg-primary-soft text-primary",
    done: "bg-primary-soft text-primary",
    verified: "bg-pos-soft text-pos-text",
    cancelled: "bg-panel text-ink-3",
  };
  const label: Record<string, string> = {
    draft: "草稿", reviewed: "已评审", approved: "已批准", implemented: "已实施",
    closed: "已关闭", open: "进行中", in_progress: "进行中", done: "已实施",
    verified: "已验证", cancelled: "已取消",
  };
  return <span className={`px-2 py-0.5 rounded-md text-[11px] ${map[s] || map.draft}`}>{label[s] || s}</span>;
}
