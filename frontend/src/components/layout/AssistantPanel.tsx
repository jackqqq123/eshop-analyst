/** AI 副驾（Commerce Copilot 签名组件）：常驻右侧面板
 *  - 快捷提问 chips：本周数据概览 / TOP3 改进机会 / 退货率分析 / 生成周报
 *  - 回答基于平台真实接口数据，绝不虚构指标
 *  - 暖琥珀品牌入口；面板内 markdown 简易渲染 */

import { useEffect, useRef, useState } from "react";import { X, Sparkles, Send, Loader2 } from "lucide-react";
import { api } from "../../lib/api";

interface Msg {
  role: "user" | "assistant";
  text: string;
}

const CHIPS = ["本周数据概览", "TOP3 改进机会", "退货率分析", "生成周报"];

/** 简易 markdown：标题 / 加粗 / 行内代码 / 列表 / 换行 */
function renderMarkdown(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/^### (.*)$/gm, '<div class="text-[13px] font-semibold text-ink mt-3 mb-1">$1</div>')
    .replace(/^## (.*)$/gm, '<div class="text-[14px] font-semibold text-ink mt-3 mb-1">$1</div>')
    .replace(/^# (.*)$/gm, '<div class="text-[15px] font-semibold text-ink mt-3 mb-1">$1</div>')
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/`([^`]+)`/g, '<code class="bg-bg border border-border rounded-sm px-1 text-[11px]">$1</code>')
    .replace(/^[-*] (.*)$/gm, '<div class="flex gap-1.5 pl-0"><span class="text-brand-text">•</span><span>$1</span></div>')
    .replace(/\n/g, "<br/>");
}

/** 依快捷问题取真实平台数据，拼成副驾回答 */
async function answerFor(chip: string, storeId: string): Promise<string> {
  try {
    if (chip === "本周数据概览") {
      const [ov, mt] = await Promise.all([
        api.overview(storeId),
        api.metricsOverview({ store_id: storeId }),
      ]);
      return [
        `### 数据概览${storeId ? "" : "（全部店铺）"}`,
        `总原声 **${(ov.total ?? 0).toLocaleString()}** 条，其中投诉 **${ov.complaint_count ?? 0}** 条（占比 ${ov.complaint_share ?? 0}%）。`,
        `聚类出 **${ov.topics_count ?? 0}** 个主题、**${ov.suggestions_count ?? 0}** 条改进建议，闭环完成率 **${ov.closed_loop_total ? (((ov.closed_loop_done ?? 0) / ov.closed_loop_total) * 100).toFixed(1) : "0.0"}%**。`,
        mt?.return_rate != null
          ? `订单侧：退货率 **${mt.return_rate}%**（退款成功 ${mt.refunded_count ?? 0} / ${mt.order_total ?? 0}）。`
          : `订单侧：暂未导入订单数据。`,
        "",
        "想看哪类问题最集中？点「TOP3 改进机会」我会拉取优先级清单。",
      ].join("\n");
    }

    if (chip === "TOP3 改进机会") {
      const list = (await api.actionList({ store_id: storeId })) as any[];
      const top = (Array.isArray(list) ? list : []).slice(0, 3);
      if (top.length === 0) return "暂无已量化的行动清单，请先在「改进机会」页确认建议。";
      return [
        "### TOP3 改进机会",
        ...top.map(
          (o, i) =>
            `**${i + 1}. ${o.title ?? "未命名"}** — P${o.priority?.replace?.(/^P/i, "") ?? "?"}（机会分 ${o.opportunity_score ?? "-"}）\n` +
            `　${o.problem_desc ?? ""}${o.return_rate_pct != null ? ` · 退货率 ${o.return_rate_pct}%` : ""}`,
        ),
        "",
        "每条都能下钻到证据原声与优先级依据。",
      ].join("\n");
    }

    if (chip === "退货率分析") {
      const mt = await api.metricsOverview({ store_id: storeId });
      if (mt?.return_rate == null) return "暂无订单数据，无法计算退货率。请先在「数据录入」导入订单 CSV。";
      return [
        "### 退货率分析",
        `当前退货率 **${mt.return_rate}%**（退款成功 ${mt.refunded_count ?? 0} / ${mt.order_total ?? 0}）；含退款中口径 **${mt.return_rate_with_pending ?? "-"}%**（退款中 ${mt.pending_refund_count ?? 0} 单）。`,
        mt.return_rate > 10
          ? "> 10% 已超出一般小家电健康线，建议优先看「退货归因」报表定位高退 SKU。"
          : "退货率处于健康区间，建议保持并关注趋势。",
        "更细粒度可到「退货归因」页按 SKU × 主题查看。",
      ].join("\n");
    }

    if (chip === "生成周报") {
      const rows = (await api.reports()) as any[];
      const has = Array.isArray(rows) && rows.length > 0;
      return [
        "### 生成周报",
        has
          ? "报告中心已有历史报告。可在「报告中心」一键生成新的 AI 周报，会汇总声量、TOP 主题与建议状态。"
          : "尚未生成过报告。到「报告中心」点击「生成报告」，系统会用当前数据自动产出一份可导出 PPTX/PDF 的周报。",
        "报告中的数据口径与来源标注与看板一致，可回溯。",
      ].join("\n");
    }

    return "试着点一个快捷问题，我会从平台数据里给你答案。";
  } catch (e) {
    return `获取数据失败：${e instanceof Error ? e.message : String(e)}`;
  }
}

export default function AssistantPanel({
  open,
  onClose,
  storeId,
}: {
  open: boolean;
  onClose: () => void;
  storeId: string;
}) {
  const [msgs, setMsgs] = useState<Msg[]>([
    {
      role: "assistant",
      text: "你好，我是小熊电器的 AI 副驾。可以从客户原声里帮你找「先改什么、改完有没有效果」。点一个快捷问题试试。",
    },
  ]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);

  const ask = async (q: string) => {
    if (!q.trim() || busy) return;
    setMsgs((m) => [...m, { role: "user", text: q }]);
    setInput("");
    setBusy(true);
    const text = await answerFor(q, storeId);
    setMsgs((m) => [...m, { role: "assistant", text }]);
    setBusy(false);
  };

  return (
    <>
      {/* 桌面：常驻右侧面板 */}
      <aside
        className={`hidden lg:flex flex-col w-[336px] shrink-0 border-l border-border bg-card transition-[width] duration-200 ease-linear overflow-hidden ${
          open ? "" : "w-0 border-l-0"
        }`}
        aria-hidden={!open}
      >
        {open && <PanelBody msgs={msgs} busy={busy} input={input} setInput={setInput} ask={ask} onClose={onClose} />}
      </aside>

      {/* 移动：底部抽屉 */}
      {open && (
        <div className="lg:hidden fixed inset-x-0 bottom-0 z-50 h-[70vh] bg-card border-t border-border rounded-t-xl shadow-lift">
          <PanelBody msgs={msgs} busy={busy} input={input} setInput={setInput} ask={ask} onClose={onClose} />
        </div>
      )}
    </>
  );
}

function PanelBody({
  msgs, busy, input, setInput, ask, onClose,
}: {
  msgs: Msg[];
  busy: boolean;
  input: string;
  setInput: (v: string) => void;
  ask: (q: string) => void;
  onClose: () => void;
}) {
  const scrollRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [msgs]);

  return (
    <div className="flex flex-col h-full min-w-0">
      {/* 面板头：品牌时刻 */}
      <div className="flex items-center gap-2 px-4 py-3 border-b border-border bg-gradient-to-r from-orange-50 to-amber-50">
        <span className="w-7 h-7 rounded-md bg-gradient-to-br from-orange-400 to-amber-500 text-white flex items-center justify-center shrink-0">
          <Sparkles size={14} />
        </span>
        <div className="min-w-0">
          <div className="text-[13px] font-semibold text-ink leading-tight">AI 副驾</div>
          <div className="text-[11px] text-ink-3">基于平台真实数据回答</div>
        </div>
        <button onClick={onClose} className="ml-auto w-7 h-7 rounded-md flex items-center justify-center text-ink-3 hover:bg-black/[0.04] hover:text-ink" aria-label="关闭 AI 副驾">
          <X size={15} />
        </button>
      </div>

      {/* 消息区 */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-4 space-y-3">
        {msgs.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] px-3 py-2 rounded-lg text-[12px] leading-[1.6] ${
                m.role === "user"
                  ? "bg-primary text-white rounded-br-sm"
                  : "bg-bg border border-border rounded-bl-sm text-ink"
              }`}
            >
              {m.role === "user" ? (
                m.text
              ) : (
                <span dangerouslySetInnerHTML={{ __html: renderMarkdown(m.text) }} />
              )}
            </div>
          </div>
        ))}
        {busy && (
          <div className="flex justify-start">
            <span className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-bg border border-border text-[12px] text-ink-3">
              <Loader2 size={13} className="animate-spin" /> 正在从平台拉取数据…
            </span>
          </div>
        )}
      </div>

      {/* 快捷提问 */}
      <div className="px-4 pb-2 flex flex-wrap gap-1.5">
        {CHIPS.map((c) => (
          <button
            key={c}
            onClick={() => ask(c)}
            disabled={busy}
            className="px-2.5 py-1 rounded-md bg-bg border border-border text-[11px] text-ink-2 hover:border-primary hover:text-primary transition-colors disabled:opacity-50"
          >
            {c}
          </button>
        ))}
      </div>

      {/* 输入区 */}
      <div className="p-3 border-t border-border">
        <div className="flex items-center gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") ask(input);
            }}
            placeholder="问 AI 副驾…"
            className="input"
            aria-label="向 AI 副驾提问"
          />
          <button onClick={() => ask(input)} disabled={busy || !input.trim()} className="btn-brand shrink-0 !px-3" aria-label="发送">
            <Send size={15} />
          </button>
        </div>
      </div>
    </div>
  );
}
