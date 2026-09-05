import { useEffect, useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import IconDock from "./components/layout/IconDock";
import NavyBar from "./components/layout/NavyBar";
import LLMSetupModal from "./components/LLMSetupModal";
import { api } from "./lib/api";
import { useStoreId } from "./lib/storeFilter";
import { AssistantCtx } from "./lib/assistantCtx";
import Overview from "./pages/Overview";
import Topics from "./pages/Topics";
import SkuTopicReportPage from "./pages/SkuTopicReportPage";
import Opportunities from "./pages/Opportunities";
import ImprovementTracking from "./pages/ImprovementTracking";
import Reports from "./pages/Reports";
import Settings from "./pages/Settings";
import StoreAdmin from "./pages/StoreAdmin";
import DataEntry from "./pages/DataEntry";
import TechDocs from "./pages/TechDocs";
import StorePage from "./pages/StorePage";
import ProductPage from "./pages/ProductPage";
import Decisions from "./pages/Decisions";
import Integrations from "./pages/Integrations";

export default function App() {
  // AI 副驾默认可展开；方向C 里它在底部领航条
  const [assistantOpen, setAssistantOpen] = useState(false);
  const storeId = useStoreId();
  const openAssistant = () => setAssistantOpen(true);
  const closeAssistant = () => setAssistantOpen(false);

  // 首次运行 LLM 配置引导：读服务端 onboarded 标记，仅未配 Key 且未跳过时弹一次
  const [setup, setSetup] = useState<null | { needs: boolean; settings: any }>(null);
  useEffect(() => {
    let cancelled = false;
    api
      .getSettings()
      .then((s) => {
        if (!cancelled) setSetup({ needs: !!s.needs_llm_setup, settings: s });
      })
      .catch(() => {
        if (!cancelled) setSetup({ needs: false, settings: null });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <AssistantCtx.Provider value={openAssistant}>
      <div className="flex min-h-screen flex-col bg-bg">
        <div className="flex flex-1 min-h-0">
          <IconDock />
          <main className="flex-1 min-w-0 flex flex-col">
            <Routes>
              <Route path="/" element={<Navigate to="/overview" replace />} />
              <Route path="/overview" element={<Overview />} />
              <Route path="/topics" element={<Topics />} />
              <Route path="/sku-topic-report" element={<SkuTopicReportPage />} />
              <Route path="/opportunities" element={<Opportunities />} />
              <Route path="/suggestions" element={<ImprovementTracking defaultView="list" />} />
              <Route path="/improvement-tracking" element={<ImprovementTracking />} />
              <Route path="/closed-loop" element={<ImprovementTracking defaultView="flow" />} />
              <Route path="/reports" element={<Reports />} />
              <Route path="/data-entry" element={<DataEntry />} />
              <Route path="/store-admin" element={<StoreAdmin />} />
              <Route path="/tech-docs" element={<TechDocs />} />
              <Route path="/stores/:sid" element={<StorePage />} />
              <Route path="/products/:pid" element={<ProductPage />} />
              <Route path="/decisions" element={<Decisions />} />
              <Route path="/integrations" element={<Integrations />} />
              <Route path="/settings" element={<Settings />} />
            </Routes>
          </main>
        </div>
        {/* 底部领航条：贯通全站的 AI 声线 */}
        <NavyBar storeId={storeId} open={assistantOpen} onOpen={openAssistant} onClose={closeAssistant} />
      </div>
      {/* 首次运行 LLM 配置弹窗：一次性门控，只在此处挂全局 */}
      {setup?.needs && (
        <LLMSetupModal
          settings={setup.settings}
          onDone={() => setSetup({ needs: false, settings: setup.settings })}
        />
      )}
    </AssistantCtx.Provider>
  );
}
