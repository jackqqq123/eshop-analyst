/** 通用 UI 组件：KpiCard / Badge / Card / DataTable / PriorityTag */

import React from "react";

export function Card({ title, hint, children, className = "" }: {
  title?: string; hint?: React.ReactNode; children: React.ReactNode; className?: string;
}) {
  return (
    <div className={`bg-card border border-border rounded p-4 ${className}`}>
      {title && (
        <div className="flex items-center text-[13px] font-semibold mb-3">
          {title}
          {hint && <span className="ml-auto text-[11px] font-normal text-ink-3">{hint}</span>}
        </div>
      )}
      {children}
    </div>
  );
}

export function KpiCard({ label, value, sub, tone = "default" }: {
  label: string; value: React.ReactNode; sub?: string; tone?: "default" | "blue" | "neg" | "pos";
}) {
  const toneCls =
    tone === "neg" ? "text-neg" : tone === "pos" ? "text-pos" : tone === "blue" ? "text-primary" : "";
  return (
    <div className="bg-card border border-border rounded p-3.5">
      <div className="text-[12px] text-ink-2">{label}</div>
      <div className={`text-[24px] font-bold mt-0.5 ${toneCls}`}>{value}</div>
      {sub && <div className="text-[11px] text-ink-3 mt-0.5">{sub}</div>}
    </div>
  );
}

export function Badge({ children, tone = "gray" }: {
  children: React.ReactNode; tone?: "blue" | "red" | "green" | "gray" | "amber";
}) {
  const map = {
    blue: "bg-primary-soft text-primary",
    red: "bg-neg-soft text-neg",
    green: "bg-pos-soft text-[#16A34A]",
    amber: "bg-amber-100 text-[#B45309]",
    gray: "bg-slate-100 text-ink-2",
  };
  return (
    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-medium whitespace-nowrap ${map[tone]}`}>
      {children}
    </span>
  );
}

export function PriorityTag({ p }: { p: string }) {
  const cls =
    p === "P0" ? "bg-neg-soft text-neg font-bold"
    : p === "P1" ? "bg-orange-50 text-orange-600 font-bold"
    : "bg-slate-100 text-ink-2 font-semibold";
  return <span className={`px-2 py-0.5 rounded-full text-[11px] ${cls}`}>{p}</span>;
}

export function StatusTag({ s }: { s: string }) {
  const map: Record<string, string> = {
    draft: "bg-slate-100 text-ink-2",
    reviewed: "bg-amber-100 text-[#B45309]",
    approved: "bg-pos-soft text-[#16A34A]",
    implemented: "bg-blue-50 text-primary",
    closed: "bg-slate-100 text-ink-3",
    open: "bg-slate-100 text-ink-2",
    in_progress: "bg-primary-soft text-primary",
    done: "bg-blue-50 text-primary",
    verified: "bg-pos-soft text-[#16A34A]",
    cancelled: "bg-slate-100 text-ink-3",
  };
  const label: Record<string, string> = {
    draft: "草稿", reviewed: "已评审", approved: "已批准", implemented: "已实施",
    closed: "已关闭", open: "进行中", in_progress: "进行中", done: "已实施",
    verified: "已验证", cancelled: "已取消",
  };
  return <span className={`px-2 py-0.5 rounded-full text-[11px] ${map[s] || map.draft}`}>{label[s] || s}</span>;
}
