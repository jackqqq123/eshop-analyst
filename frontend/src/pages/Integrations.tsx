/** 反馈对接页（V2-M4 F12）：OA 配置 + 对外 webhook 测试 + 推送日志
 * - OA 配置表单（webhook_url / token / 推送模板；token 打码回显，留空不变）
 * - 对外接口说明 + 测试按钮（带 token 调用 webhook，验证鉴权与幂等）
 * - 推送/回调审计日志列表
 */

import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Loader2, RefreshCw, Save, Send, ShieldAlert } from "lucide-react";
import { api } from "../lib/api";
import type { OaConfig, PushLog } from "../types/api";
import { Badge, Card } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";

const inputCls =
  "w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary";

export default function Integrations() {
  const [cfg, setCfg] = useState<OaConfig | null>(null);
  const [webhookUrl, setWebhookUrl] = useState("");
  const [token, setToken] = useState("");
  const [pushTemplate, setPushTemplate] = useState("default");
  const [logs, setLogs] = useState<PushLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // 测试区状态
  const [testTicket, setTestTicket] = useState("MOCK-TEST-1");
  const [testSugId, setTestSugId] = useState("");
  const [testResult, setTestResult] = useState<string | null>(null);
  const [testRunning, setTestRunning] = useState(false);

  const load = useCallback(async () => {
    try {
      const [c, l] = await Promise.all([api.oaConfig(), api.pushLogs()]);
      const c2 = c as OaConfig;
      setCfg(c2);
      setWebhookUrl(c2.webhook_url);
      setPushTemplate(c2.push_template);
      setLogs(l as PushLog[]);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleSave = async () => {
    setSaving(true);
    setSavedMsg(null);
    try {
      const body: Record<string, string> = { webhook_url: webhookUrl.trim(), push_template: pushTemplate };
      if (token.trim()) body.token = token.trim();
      const c = (await api.saveOaConfig(body)) as OaConfig;
      setCfg(c);
      setWebhookUrl(c.webhook_url);
      setToken("");
      setSavedMsg("已保存（token 不回显明文）");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    setTestRunning(true);
    setTestResult(null);
    try {
      const body: Record<string, unknown> = { oa_ticket_no: testTicket || "MOCK-TEST-1" };
      if (testSugId.trim()) body.suggestion_id = Number(testSugId);
      const res = await api.webhookTest(body);
      if (res && res.received) {
        setTestResult(
          `webhook 已接收：${res.oa_ticket_no || ""}${res.duplicate ? "（重复 ticket，幂等跳过）" : "（新 ticket，已处理）"}`,
        );
        await load();
      } else {
        setTestResult(`webhook 测试失败：${res?.note || JSON.stringify(res)}`);
      }
    } catch (e) {
      setTestResult(e instanceof Error ? e.message : String(e));
    } finally {
      setTestRunning(false);
    }
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="反馈对接" subtitle="OA 配置 · 对外接口测试 · 推送审计（F12）" />

      <div className="px-6 pt-5 pb-6 grid grid-cols-2 gap-3 items-start">
        {/* OA 配置 */}
        <Card title="OA 对接配置" hint={cfg?.has_token ? "已配置 token" : "未配置 token（webhook 无法鉴权）"}>
          <div className="space-y-3">
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">Webhook URL（OA 推送目标）</div>
              <input value={webhookUrl} onChange={(e) => setWebhookUrl(e.target.value)} placeholder="https://oa.example.com/webhook" className={inputCls} />
              <div className="text-[11px] text-ink-3 mt-1">留空则「推送到 OA」返回 MOCK 回执（演示不阻断）</div>
            </div>
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">Token（对外回调鉴权）</div>
              <input
                type="password"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder={cfg?.token_masked || "输入回调 token"}
                className={inputCls}
              />
              <div className="text-[11px] text-ink-3 mt-1">当前已保存：{cfg?.token_masked || "-"}（留空保持不变）</div>
            </div>
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">推送模板</div>
              <select value={pushTemplate} onChange={(e) => setPushTemplate(e.target.value)} className={inputCls}>
                <option value="default">default（建议/任务结构化字段）</option>
              </select>
            </div>
            <div className="flex items-center gap-3 pt-1">
              <button
                onClick={handleSave}
                disabled={saving}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded bg-primary text-primary-ink text-[12px] hover:bg-primary-hover disabled:opacity-60"
              >
                {saving ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />}
                保存配置
              </button>
              {savedMsg && <Badge tone="green">{savedMsg}</Badge>}
            </div>
          </div>
        </Card>

        {/* 对外接口说明 + 测试 */}
        <Card title="对外接口（webhook）" hint="token 鉴权 + 幂等">
          <div className="space-y-3">
            <div className="bg-bg border border-border rounded p-3 text-[11px] leading-relaxed text-ink-2">
              <div className="font-semibold text-ink mb-1">调用方式</div>
              <code className="bg-card border border-border rounded px-1">POST /api/integrations/webhook?token=&lt;你的 token&gt;</code>
              <div className="mt-1.5">请求体：<code className="bg-card border border-border rounded px-1">{"{ oa_ticket_no, suggestion_id?, task_id?, ticket_status?, action? }"}</code></div>
              <div className="mt-1.5 text-ink-3">同 oa_ticket_no 重复回调不重复处理；ticket_status 自动映射建议/任务状态并同步闭环任务。</div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <div className="text-[11px] font-semibold text-ink-2 mb-1">oa_ticket_no（测试）</div>
                <input value={testTicket} onChange={(e) => setTestTicket(e.target.value)} className={inputCls} />
              </div>
              <div>
                <div className="text-[11px] font-semibold text-ink-2 mb-1">suggestion_id（可选）</div>
                <input value={testSugId} onChange={(e) => setTestSugId(e.target.value)} placeholder="如 33" className={inputCls} />
              </div>
            </div>
            <button
              onClick={handleTest}
              disabled={testRunning}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded bg-primary text-primary-ink text-[12px] hover:bg-primary-hover disabled:opacity-60"
            >
              {testRunning ? <Loader2 size={13} className="animate-spin" /> : <Send size={13} />}
              测试回调
            </button>
            {testResult && (
              <div className={`text-[11px] ${testResult.startsWith("webhook 已接收") ? "text-pos" : "text-neg"} bg-bg border border-border rounded px-2 py-1.5`}>
                {testResult}
              </div>
            )}
            <div className="flex items-center gap-1 text-[11px] text-ink-3">
              <ShieldAlert size={12} /> 安全说明：对外 webhook 必须携带配置的 token；未配置 token 时服务端拒绝（403）。
            </div>
          </div>
        </Card>
      </div>

      {/* 推送日志 */}
      <div className="px-6 pb-6">
        <Card
          title="推送 / 回调审计（integrations_logs）"
          hint={
            <button onClick={load} className="inline-flex items-center gap-1 text-primary hover:underline">
              <RefreshCw size={11} /> 刷新
            </button>
          }
        >
          {logs.length === 0 ? (
            <div className="py-6 text-center text-[12px] text-ink-3">暂无推送/回调记录</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-[12px]">
                <thead>
                  <tr className="text-left text-[11px] text-ink-3 border-b border-border">
                    <th className="py-2 pr-3 font-medium">时间</th>
                    <th className="py-2 pr-3 font-medium">方向</th>
                    <th className="py-2 pr-3 font-medium">目标</th>
                    <th className="py-2 pr-3 font-medium">工单号</th>
                    <th className="py-2 pr-3 font-medium">关联</th>
                    <th className="py-2 pr-3 font-medium">状态</th>
                    <th className="py-2 pr-4 font-medium">摘要</th>
                  </tr>
                </thead>
                <tbody>
                  {logs.map((l) => (
                    <tr key={l.id} className="border-b border-border/60 hover:bg-bg">
                      <td className="py-2 pr-3 text-ink-3 whitespace-nowrap">
                        {l.created_at ? l.created_at.replace("T", " ").slice(0, 19) : "-"}
                      </td>
                      <td className="py-2 pr-3">
                        <Badge tone={l.direction === "push" ? "blue" : "amber"}>
                          {l.direction === "push" ? "推送" : "回调"}
                        </Badge>
                      </td>
                      <td className="py-2 pr-3 text-ink-2">{l.target}</td>
                      <td className="py-2 pr-3 text-ink font-medium">{l.oa_ticket_no || "-"}</td>
                      <td className="py-2 pr-3 text-ink-2">
                        {l.suggestion_id ? `建议#${l.suggestion_id}` : l.task_id ? `任务#${l.task_id}` : "-"}
                      </td>
                      <td className="py-2 pr-3">
                        <StatusBadge status={l.status} />
                      </td>
                      <td className="py-2 pr-4 text-ink-3 max-w-[260px] truncate">
                        {summary(l)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const map: Record<string, { tone: "green" | "blue" | "amber" | "red" | "gray"; label: string }> = {
    ok: { tone: "green", label: "成功" },
    mock: { tone: "blue", label: "mock" },
    error: { tone: "red", label: "失败" },
    processed: { tone: "green", label: "已处理" },
    duplicate: { tone: "gray", label: "重复" },
    rejected: { tone: "red", label: "拒绝" },
  };
  const m = map[status] || { tone: "gray" as const, label: status };
  return <Badge tone={m.tone}>{m.label}</Badge>;
}

function summary(l: PushLog): string {
  const p = l.payload || {};
  if (l.direction === "push") {
    if (p.title) return p.title;
    if (p.task_title) return p.task_title;
    return `建议#${p.suggestion_id ?? "-"}`;
  }
  const upd = l.status === "processed" ? (p.ticket_status ? `→ ${p.ticket_status}` : "状态回调") : "";
  return `oa_ticket=${l.oa_ticket_no || "-"}${p.suggestion_id ? ` sug=${p.suggestion_id}` : ""}${upd}`;
}
