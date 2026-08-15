import { Routes, Route } from "react-router-dom";
import Sidebar from "./components/layout/Sidebar";
import Overview from "./pages/Overview";
import Topics from "./pages/Topics";
import Opportunities from "./pages/Opportunities";
import ImprovementTracking from "./pages/ImprovementTracking";
import EffectCurves from "./pages/EffectCurves";
import Reports from "./pages/Reports";
import Settings from "./pages/Settings";
import StoreAdmin from "./pages/StoreAdmin";
import DataEntry from "./pages/DataEntry";
import DataFlow from "./pages/DataFlow";
import TechDocs from "./pages/TechDocs";
import StorePage from "./pages/StorePage";
import ProductPage from "./pages/ProductPage";
import Decisions from "./pages/Decisions";
import Integrations from "./pages/Integrations";
import ProductSettings from "./pages/ProductSettings";

export default function App() {
  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <main className="flex-1 min-w-0">
        <Routes>
          <Route path="/" element={<Overview />} />
          <Route path="/overview" element={<Overview />} />
          <Route path="/topics" element={<Topics />} />
          <Route path="/opportunities" element={<Opportunities />} />
          <Route path="/suggestions" element={<ImprovementTracking defaultView="list" />} />
          <Route path="/improvement-tracking" element={<ImprovementTracking />} />
          <Route path="/closed-loop" element={<ImprovementTracking defaultView="flow" />} />
          <Route path="/effects" element={<EffectCurves />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/data-entry" element={<DataEntry />} />
          <Route path="/dataflow" element={<DataFlow />} />
          <Route path="/store-admin" element={<StoreAdmin />} />
          <Route path="/tech-docs" element={<TechDocs />} />
          <Route path="/stores/:sid" element={<StorePage />} />
          <Route path="/products/:pid" element={<ProductPage />} />
          <Route path="/decisions" element={<Decisions />} />
          <Route path="/integrations" element={<Integrations />} />
          <Route path="/product-settings" element={<ProductSettings />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </main>
    </div>
  );
}
