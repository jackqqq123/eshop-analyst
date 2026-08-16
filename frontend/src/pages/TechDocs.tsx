/** 技术文档页（V2-M1 F4）：数据结构（从 ORM 自动生成）+ 开放接口清单（FastAPI OpenAPI） */

import { useEffect, useState } from "react";
import { BookOpen, Code2, Database } from "lucide-react";
import { api } from "../lib/api";
import { Card, Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";

interface ColumnInfo {
  name: string;
  type: string;
  nullable: boolean;
  primary_key: boolean;
  unique: boolean;
  default: string | null;
  comment: string;
  enum: string[] | null;
}

interface TableSchema {
  columns: ColumnInfo[];
  indexes: { name: string; columns: string[]; unique: boolean }[];
}

interface DataSchema {
  generated_from: string;
  tables: Record<string, TableSchema>;
}

interface OpenApiPath {
  method: string;
  path: string;
  summary: string;
  tags: string;
}

const METHOD_TONE: Record<string, "blue" | "green" | "amber" | "red" | "gray"> = {
  GET: "blue",
  POST: "green",
  PUT: "amber",
  PATCH: "amber",
  DELETE: "red",
};

export default function TechDocs() {
  const [schema, setSchema] = useState<DataSchema | null>(null);
  const [paths, setPaths] = useState<OpenApiPath[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTable, setActiveTable] = useState<string>("");

  useEffect(() => {
    (async () => {
      try {
        const [s, oa] = await Promise.all([api.dataSchema(), api.openapiDoc()]);
        setSchema(s as DataSchema);
        const tableNames = Object.keys((s as DataSchema).tables || {}).sort();
        setActiveTable(tableNames[0] || "");

        const pathsList: OpenApiPath[] = [];
        for (const [path, methods] of Object.entries((oa as any).paths || {})) {
          for (const [method, op] of Object.entries(methods as Record<string, any>)) {
            if (["get", "post", "put", "patch", "delete"].includes(method)) {
              pathsList.push({
                method: method.toUpperCase(),
                path,
                summary: op.summary || op.description || "",
                tags: (op.tags || []).join(", "),
              });
            }
          }
        }
        pathsList.sort((a, b) => a.path.localeCompare(b.path));
        setPaths(pathsList);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  if (loading) return <AsyncState msg="加载文档中…" />;
  if (error) return <AsyncState msg={error} error />;

  const tables = schema?.tables || {};
  const current = activeTable ? tables[activeTable] : null;

  return (
    <div>
      <Topbar title="技术文档" subtitle="数据结构 + 开放接口（供项目写作与后续扩展）" />

      <div className="px-6 pt-5 pb-6 grid grid-cols-4 gap-3 items-start">
        {/* 数据结构 */}
        <div className="col-span-2">
          <Card title="数据结构" hint="从 ORM 自动生成（app.models.Base.metadata）">
            <div className="flex items-center gap-1 flex-wrap mb-3">
              {Object.keys(tables)
                .sort()
                .map((t) => (
                  <button
                    key={t}
                    onClick={() => setActiveTable(t)}
                    className={`px-2.5 py-1 rounded text-[12px] border ${
                      activeTable === t
                        ? "border-primary bg-primary-soft text-primary font-semibold"
                        : "border-border text-ink-2 hover:border-primary"
                    }`}
                  >
                    {t}
                  </button>
                ))}
            </div>

            {current && (
              <div className="overflow-x-auto">
                <div className="flex items-center gap-1.5 text-[12px] font-semibold mb-2">
                  <Database size={13} className="text-primary" />
                  表 {activeTable}
                </div>
                <table className="w-full text-[12px]">
                  <thead>
                    <tr className="text-left text-ink-3 border-b border-border">
                      <th className="py-1.5 pr-2 font-medium">字段</th>
                      <th className="py-1.5 pr-2 font-medium">类型</th>
                      <th className="py-1.5 pr-2 font-medium">约束</th>
                      <th className="py-1.5 font-medium">说明 / 枚举</th>
                    </tr>
                  </thead>
                  <tbody>
                    {current.columns.map((c) => (
                      <tr key={c.name} className="border-b border-border/40 align-top">
                        <td className="py-1.5 pr-2 font-mono text-[11px]">
                          {c.name}
                          {c.primary_key && <span className="text-brand-text ml-1">PK</span>}
                        </td>
                        <td className="py-1.5 pr-2 font-mono text-[11px] text-ink-2">{c.type}</td>
                        <td className="py-1.5 pr-2 text-[11px] text-ink-3">
                          {c.nullable ? "可空" : "必填"}
                          {c.unique ? " · 唯一" : ""}
                        </td>
                        <td className="py-1.5 text-[11px] text-ink-2">
                          {c.comment}
                          {c.enum && (
                            <div className="mt-0.5 text-[10px] text-ink-3">
                              枚举: {c.enum.join(" / ")}
                            </div>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>

        {/* 开放接口清单 */}
        <div className="col-span-2">
          <Card title="开放接口清单" hint="FastAPI OpenAPI 自动生成">
            <div className="flex items-center gap-1.5 text-[12px] font-semibold mb-2">
              <Code2 size={13} className="text-primary" />
              /api/* 路由（{paths.length} 个）
            </div>
            <div className="max-h-[560px] overflow-auto">
              <table className="w-full text-[12px]">
                <thead>
                  <tr className="text-left text-ink-3 border-b border-border sticky top-0 bg-card">
                    <th className="py-1.5 pr-2 font-medium">方法</th>
                    <th className="py-1.5 pr-2 font-medium">路径</th>
                    <th className="py-1.5 font-medium">说明</th>
                  </tr>
                </thead>
                <tbody>
                  {paths.map((p, i) => (
                    <tr key={i} className="border-b border-border/40 align-top">
                      <td className="py-1.5 pr-2">
                        <Badge tone={METHOD_TONE[p.method] || "gray"}>{p.method}</Badge>
                      </td>
                      <td className="py-1.5 pr-2 font-mono text-[11px]">{p.path}</td>
                      <td className="py-1.5 text-ink-2">{p.summary}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <div className="mt-3">
            <Card title="接入说明" hint="数据获取扩展接口 / 对外接口均写入此处">
              <div className="text-[12px] text-ink-2 leading-relaxed space-y-1.5">
                <div className="flex items-center gap-1.5">
                  <BookOpen size={13} className="text-primary" />
                  数据结构文档由 ORM 自动生成，新增表/字段后无需手工维护。
                </div>
                <div>
                  自动获取 API 连接器（千牛/淘宝/京东/拼多多）已登记于
                  <code className="bg-bg border border-border rounded px-1 mx-1">/api/imports/connectors</code>
                  ，本版仅配置不调用；后续扩展真实实现时在此文档补充对接说明。
                </div>
                <div>
                  交互文档：
                  <code className="bg-bg border border-border rounded px-1 mx-1">/docs</code>
                  （Swagger UI）、
                  <code className="bg-bg border border-border rounded px-1 mx-1">/openapi.json</code>、
                  <code className="bg-bg border border-border rounded px-1 mx-1">/api/docs/openapi.json</code>
                </div>
              </div>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}
