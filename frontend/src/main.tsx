import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import "./styles.css";

// 部署在子路径（如 /eshop-analyst/app/）时，Link 需带 basename，否则跳到根路径 404。
// import.meta.env.BASE_URL 来自 vite.config base，dev 时 "/"，build 时 "/eshop-analyst/app/"
const basename = import.meta.env.BASE_URL.replace(/\/$/, "");

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter basename={basename}>
      <App />
    </BrowserRouter>
  </StrictMode>
);
