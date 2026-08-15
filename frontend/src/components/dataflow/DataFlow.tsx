/** 数据处理流程可视化组件（V2-M1 F3 / V2-M3 F10）
 *
 * SVG 泳道图 + 节点状态卡片，点击节点查看 计数/批次/耗时 明细。
 * 泳道：数据接入 → 清洗去重 → 情感打标 → 主题聚类 → 机会评分 → 建议生成 → 闭环验证
 */

import { useState } from "react";
import { RefreshCw, X } from "lucide-react";

export interface DataFlowNode {
  key: string;
  name: string;
  status: string;
  batch_id: string | null;
  batch_time: string | null;
  count: number;
  detail: string;
}

const NODE_COLOR: Record<string, string> = {
  done: "#16A34A",
  running: "#2563EB",
  idle: "#CBD5E1",
};

const STATUS_LABEL: Record<string, string> = {
  done: "完成",
  running: "进行中",
  idle: "待开始",
};

export default function DataFlow({ nodes, onRefresh }: { nodes: DataFlowNode[]; onRefresh?: () => void }) {
  const [selected, setSelected] = useState<DataFlowNode | null>(null);

  if (nodes.length === 0) {
    return (
      <div>
        <div className="text-[12px] text-ink-3">暂无管线状态</div>
        {onRefresh && (
          <button
            onClick={onRefresh}
            className="inline-flex items-center gap-1 px-2 py-1 rounded border border-border text-[11px] text-ink-2 hover:border-primary mt-2"
          >
            <RefreshCw size={12} /> 刷新
          </button>
        )}
      </div>
    );
  }

  const W = 60;
  const H = 64;
  const GAP = 40;
  const width = nodes.length * (W + GAP) + 20;
  const midY = H / 2 + 6;

  return (
    <div>
      {/* 节点状态卡片（点击看明细） */}
      <div className="grid grid-cols-4 md:grid-cols-7 gap-2 mb-3">
        {nodes.map((n) => {
          const color = NODE_COLOR[n.status] || NODE_COLOR.idle;
          return (
            <button
              key={n.key}
              onClick={() => setSelected(n)}
              className="text-left bg-bg border border-border rounded p-2 hover:border-primary transition-colors"
            >
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full" style={{ background: color }} />
                <span className="text-[11px] font-medium text-ink truncate">{n.name}</span>
              </div>
              <div className="text-[18px] font-bold mt-1" style={{ color }}>
                {n.count}
              </div>
              <div className="text-[10px] text-ink-3">{STATUS_LABEL[n.status] || n.status}</div>
            </button>
          );
        })}
      </div>

      {/* SVG 泳道 */}
      <div className="overflow-x-auto">
        <svg width={width} height={H + 36} viewBox={`0 0 ${width} ${H + 36}`}>
          {nodes.map((n, i) => {
            const x = 10 + i * (W + GAP);
            const fill = NODE_COLOR[n.status] || NODE_COLOR.idle;
            return (
              <g key={n.key} onClick={() => setSelected(n)} style={{ cursor: "pointer" }}>
                <rect x={x} y={10} width={W} height={H} rx={8} fill={fill} opacity={0.12} stroke={fill} strokeWidth={1.5} />
                <text x={x + W / 2} y={34} textAnchor="middle" fontSize={11} fontWeight={600} fill={fill}>{n.name}</text>
                <text x={x + W / 2} y={50} textAnchor="middle" fontSize={12} fontWeight={700} fill={fill}>{n.count}</text>
                <text x={x + W / 2} y={64} textAnchor="middle" fontSize={9} fill="#64748B">
                  {STATUS_LABEL[n.status] || n.status}
                </text>
                {i < nodes.length - 1 && (
                  <path d={`M ${x + W + 4} ${midY} L ${x + W + GAP - 4} ${midY}`} stroke="#CBD5E1" strokeWidth={1.5} fill="none" />
                )}
              </g>
            );
          })}
        </svg>
      </div>

      <div className="flex items-center gap-2 mt-2">
        {onRefresh && (
          <button
            onClick={onRefresh}
            className="inline-flex items-center gap-1 px-2 py-1 rounded border border-border text-[11px] text-ink-2 hover:border-primary"
          >
            <RefreshCw size={12} /> 刷新
          </button>
        )}
        <span className="text-[11px] text-ink-3">点击节点卡片查看 计数 / 批次 / 耗时 明细</span>
      </div>

      {/* 明细弹层 */}
      {selected && (
        <div className="fixed inset-0 z-50 bg-black/30 flex items-center justify-center p-6" onClick={() => setSelected(null)}>
          <div
            className="bg-card border border-border rounded-lg shadow-xl w-full max-w-md"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-2 px-4 py-3 border-b border-border">
              <span className="w-2.5 h-2.5 rounded-full" style={{ background: NODE_COLOR[selected.status] || NODE_COLOR.idle }} />
              <span className="font-semibold text-ink text-[13px]">{selected.name}</span>
              <span className="text-[11px] text-ink-3">{STATUS_LABEL[selected.status] || selected.status}</span>
              <button onClick={() => setSelected(null)} className="ml-auto text-ink-3 hover:text-ink"><X size={15} /></button>
            </div>
            <div className="px-4 py-3 space-y-2 text-[12px]">
              <div className="flex justify-between"><span className="text-ink-3">当前计数</span><b className="text-ink">{selected.count}</b></div>
              <div className="flex justify-between"><span className="text-ink-3">最新批次</span><span className="text-ink">{selected.batch_id || "-"}</span></div>
              <div className="flex justify-between"><span className="text-ink-3">批次时间</span><span className="text-ink">{selected.batch_time ? new Date(selected.batch_time).toLocaleString() : "-"}</span></div>
              <div className="pt-2 border-t border-border text-ink-2 leading-snug">{selected.detail}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
