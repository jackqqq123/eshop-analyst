import { useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";
import Sidebar from "./components/layout/Sidebar";
import AssistantPanel from "./components/layout/AssistantPanel";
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
  // AI 副驾默认打开（Commerce Copilot 常驻右侧面板），可关闭
  const [assistantOpen, setAssistantOpen] = useState(true);
  const storeId = useStoreId();
  const openAssistant = () => setAssistantOpen(true);

  return (
    <AssistantCtx.Provider value={openAssistant}>
      <div className="flex min-h-screen">
        <Sidebar />
        <main className="flex-1 min-w-0">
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
        <AssistantPanel open={assistantOpen} onClose={() => setAssistantOpen(false)} storeId={storeId} />
      </div>
    </AssistantCtx.Provider>
  );
}
