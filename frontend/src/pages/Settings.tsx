/** 设置页：LLM 配置表单 + 服务健康状态 */

import { useEffect, useState } from "react";
import { Save, Loader2, CheckCircle2, XCircle } from "lucide-react";
import { api } from "../lib/api";
import { Card, Badge } from "../components/ui";
import { AsyncState } from "../components/ui/AsyncState";
import Topbar from "../components/layout/Topbar";

interface LLMSettings {
  provider: string;
  model: string;
  api_key_masked: string;
  base_url: string;
  onboarded: boolean;
  needs_llm_setup: boolean;
}

interface Health {
  status: string;
  version: string;
  db: string;
  qdrant: string;
}

function HealthRow({ name, value }: { name: string; value: string }) {
  const ok = value === "ok";
  return (
    <div className="flex items-center gap-2 py-2 border-b border-border/60 last:border-0">
      <span className="w-16 text-[12px] text-ink-2">{name}</span>
      {ok ? (
        <CheckCircle2 size={14} className="text-pos" />
      ) : (
        <XCircle size={14} className="text-neg" />
      )}
      <span className={`text-[12px] ${ok ? "text-pos" : "text-neg"}`}>{value}</span>
    </div>
  );
}

export default function Settings() {
  const [cfg, setCfg] = useState<LLMSettings | null>(null);
  const [health, setHealth] = useState<Health | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [provider, setProvider] = useState("");
  const [model, setModel] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState("");
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const [s, h] = await Promise.all([api.getSettings(), api.health()]);
        const s2 = s as LLMSettings;
        setCfg(s2);
        setProvider(s2.provider);
        setModel(s2.model);
        setBaseUrl(s2.base_url);
        setHealth(h as Health);
      } catch (e) {
        setError(e instanceof Error ? e.message : String(e));
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setSavedMsg(null);
    try {
      const body: Record<string, string> = { provider, model, base_url: baseUrl };
      if (apiKey.trim()) body.api_key = apiKey.trim();
      await api.saveSettings(body);
      const s = await api.getSettings();
      setCfg(s as LLMSettings);
      setApiKey("");
      setSavedMsg("已保存");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <AsyncState msg="加载中…" />;
  if (error) return <AsyncState msg={error} error />;

  return (
    <div>
      <Topbar title="设置" subtitle="LLM 服务配置与服务健康状态" />

      <div className="px-6 pt-5 pb-6 grid grid-cols-2 gap-3 items-start">
        {/* LLM 配置 */}
        <Card title="LLM 配置" hint="运行时的模型服务参数">
          <div className="space-y-3">
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">Provider（服务商）</div>
              <input
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
                className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary"
              />
            </div>
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">Model（模型）</div>
              <input
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary"
              />
            </div>
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">API Key</div>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder={cfg?.api_key_masked || "输入新的 API Key"}
                className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary"
              />
              <div className="text-[11px] text-ink-3 mt-1">当前已保存：{cfg?.api_key_masked || "-"}（留空则保持不变）</div>
            </div>
            <div>
              <div className="text-[11px] font-semibold text-ink-2 mb-1">Base URL</div>
              <input
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary"
              />
            </div>
            <div className="flex items-center gap-3 pt-1">
              <button
                onClick={handleSave}
                disabled={saving}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded bg-primary text-primary-ink text-[12px] font-semibold hover:bg-primary-hover disabled:opacity-60"
              >
                {saving ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />}
                保存配置
              </button>
              {savedMsg && <Badge tone="green">{savedMsg}</Badge>}
            </div>
          </div>
        </Card>

        {/* 服务健康 */}
        <Card title="服务健康" hint={`API 版本 ${health?.version ?? "-"}`}>
          <HealthRow name="状态" value={health?.status ?? "unknown"} />
          <HealthRow name="数据库" value={health?.db ?? "unknown"} />
          <HealthRow name="向量库" value={health?.qdrant ?? "unknown"} />
          <div className="text-[11px] text-ink-3 mt-3 leading-relaxed">
            后端服务运行于 <code className="bg-bg border border-border rounded px-1">http://127.0.0.1:8076</code>
            ，前端通过 Vite 代理 <code className="bg-bg border border-border rounded px-1">/api</code> 访问。
          </div>
        </Card>
      </div>
    </div>
  );
}
