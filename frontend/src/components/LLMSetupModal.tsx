/** 首次运行 LLM API Key 配置弹窗：一次性闸门（服务端 onboarded 标记持久化），保存或跳过都只在成功后才关闭 */
import { useState } from "react";
import { KeyRound, Loader2, Save, X } from "lucide-react";
import { api } from "../lib/api";

interface LLMSetupModalProps {
  settings: Pick<
    { provider: string; model: string; api_key_masked: string; base_url: string },
    "provider" | "model" | "api_key_masked" | "base_url"
  >;
  onDone: () => void;
}

export default function LLMSetupModal({ settings, onDone }: LLMSetupModalProps) {
  const [provider, setProvider] = useState(settings.provider);
  const [model, setModel] = useState(settings.model);
  const [baseUrl, setBaseUrl] = useState(settings.base_url);
  const [apiKey, setApiKey] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const done = () => onDone();

  const handleSave = async () => {
    setBusy(true);
    setError(null);
    try {
      const body: Record<string, string | boolean> = {
        provider,
        model,
        base_url: baseUrl,
        onboarded: true,
      };
      if (apiKey.trim()) body.api_key = apiKey.trim();
      await api.saveSettings(body);
      done(); // 成功才关闭；失败留弹窗内报错，标记未落盘会再次弹出
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const handleSkip = async () => {
    setBusy(true);
    setError(null);
    try {
      await api.saveSettings({ onboarded: true });
      done();
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-black/30 flex items-center justify-center p-6">
      {/* 一次性闸门：背景点击不关闭，避免误触导致标记未落盘反复弹出 */}
      <div className="bg-card border border-border rounded-xl shadow-lift w-full max-w-md flex flex-col">
        <div className="flex items-center gap-2 px-5 py-3.5 border-b border-border">
          <KeyRound size={15} className="text-primary" />
          <span className="font-semibold text-ink text-[14px]">首次配置 LLM API Key</span>
          <button
            onClick={handleSkip}
            disabled={busy}
            aria-label="稍后配置"
            className="ml-auto text-ink-3 hover:text-ink disabled:opacity-60"
          >
            <X size={16} />
          </button>
        </div>

        <div className="px-5 py-4 space-y-3">
          <p className="text-[12px] text-ink-2 leading-relaxed">
            配置后 LLM 将提供主题命名、情感打标、改进建议生成、AI 副驾与周报叙述等能力；
            跳过则进入<strong className="text-ink">受限模式</strong>，这些功能在真正调用时会提示「未配置」。
          </p>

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
              placeholder={settings.api_key_masked || "粘贴 LLM API Key"}
              className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary"
            />
            <div className="text-[11px] text-ink-3 mt-1">已保存：{settings.api_key_masked || "-"}</div>
          </div>
          <div>
            <div className="text-[11px] font-semibold text-ink-2 mb-1">Base URL</div>
            <input
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              className="w-full bg-card border border-border rounded px-2.5 py-1.5 text-[12px] text-ink placeholder:text-ink-3 focus:outline-none focus:border-primary"
            />
          </div>

          {error && <div className="text-[12px] text-neg">{error}</div>}

          <div className="flex items-center gap-3 pt-1">
            <button
              onClick={handleSave}
              disabled={busy}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded bg-primary text-primary-ink text-[12px] hover:bg-primary-hover disabled:opacity-60"
            >
              {busy ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />}
              保存并配置
            </button>
            <button
              onClick={handleSkip}
              disabled={busy}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded border border-border text-[12px] text-ink-2 hover:border-primary hover:text-primary disabled:opacity-60"
            >
              {busy ? <Loader2 size={14} className="animate-spin" /> : <X size={14} />}
              跳过，进入受限模式
            </button>
          </div>
          <div className="text-[11px] text-ink-3">
            之后可在「设置」页随时补填或更换 API Key。
          </div>
        </div>
      </div>
    </div>
  );
}