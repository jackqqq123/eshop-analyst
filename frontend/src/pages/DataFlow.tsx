/** 数据处理流程页（V2-M1 F3 / V2-M3 F10）：全局查看管线节点状态 + 最近批次
 *
 * 泳道：数据接入 → 清洗去重 → 情感打标 → 主题聚类 → 机会评分 → 建议生成 → 闭环验证
 */

import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";
import { Card, Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";
import DataFlow, { DataFlowNode } from "../components/dataflow/DataFlow";

interface Batch {
  id: number;
  source_key: string;
  source_type: string;
  display_name: string;
  batch_id: string;
  file_name: string;
  row_count: number;
  status: string;
  created_at: string;
}

export default function DataFlowPage() {
  const [nodes, setNodes] = useState<DataFlowNode[]>([]);
  const [batches, setBatches] = useState<Batch[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const [df, bs] = await Promise.all([api.dataflow(), api.importsBatches()]);
      setNodes((df.nodes as DataFlowNode[]) || []);
      setBatches((bs as Batch[]) || []);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
  }, [refresh]);

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="数据处理流程" subtitle="数据接入 → 清洗去重 → 情感打标 → 主题聚类 → 机会评分 → 建议生成 → 闭环验证" />

      <div className="px-6 pt-5 pb-6 space-y-3">
        <Card title="管线节点状态" hint="点击节点查看 计数 / 批次 / 耗时 明细">
          <DataFlow nodes={nodes} onRefresh={refresh} />
        </Card>

        <Card title="最近导入批次" hint="查 sources 表">
          <div className="overflow-x-auto">
            <table className="w-full text-[12px]">
              <thead>
                <tr className="text-left text-ink-3 border-b border-border">
                  <th className="py-2 pr-2 font-medium">批次</th>
                  <th className="py-2 pr-2 font-medium">类型</th>
                  <th className="py-2 pr-2 font-medium">文件</th>
                  <th className="py-2 pr-2 font-medium text-right">行数</th>
                  <th className="py-2 pr-2 font-medium">状态</th>
                  <th className="py-2 font-medium">时间</th>
                </tr>
              </thead>
              <tbody>
                {batches.slice(0, 20).map((b) => (
                  <tr key={b.id} className="border-b border-border/40">
                    <td className="py-2 pr-2 text-ink-2">{b.source_key}</td>
                    <td className="py-2 pr-2">{b.source_type}</td>
                    <td className="py-2 pr-2">{b.file_name}</td>
                    <td className="py-2 pr-2 text-right">{b.row_count}</td>
                    <td className="py-2 pr-2">
                      <Badge tone={b.status === "imported" ? "green" : "amber"}>{b.status}</Badge>
                    </td>
                    <td className="py-2">{b.created_at ? new Date(b.created_at).toLocaleString() : "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </div>
  );
}
