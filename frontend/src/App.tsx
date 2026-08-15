import { Routes, Route } from "react-router-dom";
import Sidebar from "./components/layout/Sidebar";
import Overview from "./pages/Overview";
import Topics from "./pages/Topics";
import Opportunities from "./pages/Opportunities";
import Suggestions from "./pages/Suggestions";
import Reports from "./pages/Reports";
import ClosedLoop from "./pages/ClosedLoop";
import Settings from "./pages/Settings";
import StoreAdmin from "./pages/StoreAdmin";
import DataEntry from "./pages/DataEntry";
import TechDocs from "./pages/TechDocs";
import StorePage from "./pages/StorePage";
import ProductPage from "./pages/ProductPage";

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
          <Route path="/suggestions" element={<Suggestions />} />
          <Route path="/reports" element={<Reports />} />
          <Route path="/closed-loop" element={<ClosedLoop />} />
          <Route path="/data-entry" element={<DataEntry />} />
          <Route path="/store-admin" element={<StoreAdmin />} />
          <Route path="/tech-docs" element={<TechDocs />} />
          <Route path="/stores/:sid" element={<StorePage />} />
          <Route path="/products/:pid" element={<ProductPage />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </main>
    </div>
  );
}
