/** 数据录入页（V2-M1 F3/F10）：评论/订单类型切换 → 上传 → 字段校验结果 → 数据处理过程可视化（SVG 泳道） */

import { useCallback, useEffect, useState } from "react";
import { Upload, Loader2, RefreshCw } from "lucide-react";
import { api } from "../lib/api";
import { Card, Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";

interface Template {
  id: number;
  template_key: string;
  platform: string;
  content_type: string;
  name: string;
  column_map: Record<string, string>;
  is_preset: boolean;
}

interface DataflowNode {
  key: string;
  name: string;
  status: string;
  batch_id: string | null;
  batch_time: string | null;
  count: number;
  detail: string;
}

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

const DATA_TYPES = [
  { key: "comment", label: "评论数据", hint: "评价/问大家/咨询原声 → voices" },
  { key: "order", label: "订单数据", hint: "订单/子订单 → orders（退货率分母）" },
];

const NODE_COLOR: Record<string, string> = {
  done: "#16A34A",
  running: "#2563EB",
  idle: "#CBD5E1",
};

export default function DataEntry() {
  const [dataType, setDataType] = useState("order");
  const [templates, setTemplates] = useState<Template[]>([]);
  const [templateKey, setTemplateKey] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [dataflow, setDataflow] = useState<DataflowNode[]>([]);
  const [batches, setBatches] = useState<Batch[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const refreshDataflow = useCallback(async () => {
    try {
      const [df, bs] = await Promise.all([api.dataflow(), api.importsBatches()]);
      setDataflow((df.nodes as DataflowNode[]) || []);
      setBatches((bs as Batch[]) || []);
    } catch (e) {
      setLoadError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    (async () => {
      try {
        const ts = (await api.importsTemplates()) as Template[];
        setTemplates(ts);
        // 默认选中与 dataType 匹配的第一个模板
        const defaultTmpl = ts.find((t) => t.content_type === dataType);
        setTemplateKey(defaultTmpl?.template_key || "");
      } catch (e) {
        setLoadError(e instanceof Error ? e.message : String(e));
      }
      await refreshDataflow();
    })();
  }, []);

  // 切换类型时自动选对应模板
  useEffect(() => {
    const matched = templates.find((t) => t.content_type === dataType);
    if (matched) setTemplateKey(matched.template_key);
  }, [dataType, templates]);

  const handleUpload = async () => {
    if (!file) {
      setUploadError("请先选择文件");
      return;
    }
    if (!templateKey) {
      setUploadError("请选择模板");
      return;
    }
    setUploading(true);
    setUploadError(null);
    setResult(null);
    try {
      const fd = new FormData();
      fd.append("data_type", dataType);
      fd.append("template_key", templateKey);
      fd.append("file", file);
      const r = await api.uploadImport(fd);
      setResult(r);
      setFile(null);
      await refreshDataflow();
    } catch (e) {
      setUploadError(e instanceof Error ? e.message : String(e));
    } finally {
      setUploading(false);
    }
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (loadError) return <AsyncState msg={loadError} error />;

  const stats = result?.stats;
  const errors: { row: number; field: string; reason: string }[] = stats?.errors || [];

  return (
    <div>
      <Topbar title="数据录入" subtitle="评论 / 订单上传 → 字段校验 → 入库（自动归并店铺）" />

      <div className="px-6 pt-5 pb-6 space-y-3">
        {/* 类型切换 + 上传 */}
        <Card title="上传数据" hint="支持 CSV / Excel，校验通过才入库">
          <div className="flex items-center gap-3 flex-wrap">
            {DATA_TYPES.map((t) => (
              <button
                key={t.key}
                onClick={() => setDataType(t.key)}
                className={`px-4 py-2 rounded border text-[12px] ${
                  dataType === t.key
                    ? "border-primary bg-primary-soft text-primary font-semibold"
                    : "border-border text-ink-2 hover:border-primary"
                }`}
              >
                {t.label}
                <div className="text-[10px] font-normal text-ink-3 mt-0.5">{t.hint}</div>
              </button>
            ))}
          </div>

          <div className="flex items-center gap-3 mt-4 flex-wrap">
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">模板</div>
              <select
                value={templateKey}
                onChange={(e) => setTemplateKey(e.target.value)}
                className="border border-border rounded px-2.5 py-1.5 text-[12px] focus:outline-none focus:border-primary"
              >
                {templates
                  .filter((t) => t.content_type === dataType)
                  .map((t) => (
                    <option key={t.id} value={t.template_key}>
                      {t.name}（{t.platform}）
                    </option>
                  ))}
              </select>
            </div>
            <div className="flex-1 min-w-[200px]">
              <div className="text-[11px] font-semibold text-ink-2 mb-1">文件</div>
              <input
                type="file"
                accept=".csv,.xlsx,.xls"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="w-full text-[12px]"
              />
            </div>
            <button
              onClick={handleUpload}
              disabled={uploading}
              className="inline-flex items-center gap-1.5 px-5 py-2 rounded bg-primary text-white text-[12px] hover:bg-primary-hover disabled:opacity-60 mt-4"
            >
              {uploading ? <Loader2 size={14} className="animate-spin" /> : <Upload size={14} />}
              {uploading ? "导入中…" : "导入"}
            </button>
          </div>

          {uploadError && <div className="text-[12px] text-neg mt-3">{uploadError}</div>}

          {result && (
            <div className="mt-4 border-t border-border pt-3">
              <div className="flex items-center gap-2 flex-wrap text-[12px]">
                <Badge tone="blue">批次 {result.batch_id}</Badge>
                <Badge tone={stats.error > 0 ? "red" : "green"}>原始 {stats.raw}</Badge>
                {dataType === "comment" && <Badge tone="gray">去重 {stats.dedup}</Badge>}
                {dataType === "order" && <Badge tone="gray">校验通过 {stats.valid}</Badge>}
                <Badge tone={stats.error > 0 ? "red" : "green"}>入库 {stats.kept ?? stats.inserted}</Badge>
                <Badge tone="amber">失败 {stats.error}</Badge>
              </div>
            </div>
          )}

          {stats && errors.length > 0 && (
            <div className="mt-3 max-h-56 overflow-auto">
              <div className="text-[12px] font-semibold text-neg mb-1">行级校验错误（{errors.length}）</div>
              <table className="w-full text-[12px]">
                <thead>
                  <tr className="text-left text-ink-3 border-b border-border">
                    <th className="py-1 pr-2 font-medium">行号</th>
                    <th className="py-1 pr-2 font-medium">字段</th>
                    <th className="py-1 font-medium">原因</th>
                  </tr>
                </thead>
                <tbody>
                  {errors.map((e, i) => (
                    <tr key={i} className="border-b border-border/40">
                      <td className="py-1 pr-2">第 {e.row} 行</td>
                      <td className="py-1 pr-2">{e.field}</td>
                      <td className="py-1 text-ink-2">{e.reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        {/* 数据处理过程可视化（SVG 泳道） */}
        <Card title="数据处理过程" hint="数据接入 → 清洗去重 → 情感打标 → 主题聚类 → 机会评分 → 建议生成 → 闭环验证">
          <DataflowLanes nodes={dataflow} onRefresh={refreshDataflow} />
        </Card>

        {/* 最近批次 */}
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
                {batches.slice(0, 10).map((b) => (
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

function DataflowLanes({ nodes, onRefresh }: { nodes: DataflowNode[]; onRefresh: () => void }) {
  const W = 60;
  const H = 64;
  const GAP = 40;
  const width = nodes.length * (W + GAP) + 20;
  const midY = H / 2 + 6;
  return (
    <div className="overflow-x-auto">
      <svg width={width} height={H + 36} viewBox={`0 0 ${width} ${H + 36}`}>
        {/* 泳道箭头 */}
        {nodes.map((n, i) => {
          const x = 10 + i * (W + GAP);
          const fill = NODE_COLOR[n.status] || NODE_COLOR.idle;
          return (
            <g key={n.key}>
              {/* 节点 */}
              <rect x={x} y={10} width={W} height={H} rx={8} fill={fill} opacity={0.12} stroke={fill} strokeWidth={1.5} />
              <text x={x + W / 2} y={34} textAnchor="middle" fontSize={11} fontWeight={600} fill={fill}>
                {n.name}
              </text>
              <text x={x + W / 2} y={50} textAnchor="middle" fontSize={12} fontWeight={700} fill={fill}>
                {n.count}
              </text>
              <text x={x + W / 2} y={64} textAnchor="middle" fontSize={9} fill="#64748B">
                {n.status === "done" ? "完成" : n.status === "running" ? "进行中" : "待开始"}
              </text>
              {/* 连接箭头 */}
              {i < nodes.length - 1 && (
                <path
                  d={`M ${x + W + 4} ${midY} L ${x + W + GAP - 4} ${midY}`}
                  stroke="#CBD5E1"
                  strokeWidth={1.5}
                  fill="none"
                />
              )}
            </g>
          );
        })}
      </svg>
      {nodes.length === 0 && <div className="text-[12px] text-ink-3">暂无管线状态</div>}
      {nodes.length > 0 && (
        <div className="flex items-center gap-2 mt-2">
          <button
            onClick={onRefresh}
            className="inline-flex items-center gap-1 px-2 py-1 rounded border border-border text-[11px] text-ink-2 hover:border-primary"
          >
            <RefreshCw size={12} /> 刷新
          </button>
        </div>
      )}
    </div>
  );
}
