/** API 客户端：fetch 封装（含 V2-M1 店铺/导入/数据流/文档接口） */

const BASE = "/api";

function qs(params: Record<string, string | undefined>) {
  const parts = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null && v !== "")
    .map(([k, v]) => `${k}=${encodeURIComponent(v as string)}`);
  return parts.length ? `?${parts.join("&")}` : "";
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}: ${res.statusText}`);
  return res.json();
}

export const api = {
  health: () => req<any>("/health"),
  overview: (storeId?: string) =>
    req<any>(`/dashboard/overview${qs({ store_id: storeId })}`),
  top10: (storeId?: string) =>
    req<any>(`/dashboard/top10${qs({ store_id: storeId })}`),
  // V2-M2 F7：兼容旧签名（传 string=store_id），新签名传参数对象
  topics: (params?: Record<string, string> | string) =>
    req<any>(`/topics${typeof params === "string" ? qs({ store_id: params }) : qs(params || {})}`),
  topic: (id: number) => req<any>(`/topics/${id}`),
  topicVoices: (id: number) => req<any>(`/topics/${id}/voices`),
  opportunities: (params?: Record<string, string> | string, productId?: string) =>
    req<any>(
      `/opportunities${
        typeof params === "string" ? qs({ store_id: params, product_id: productId }) : qs(params || {})
      }`,
    ),
  // V2-M6 机会跟踪：创建草稿建议并进入改进跟踪
  trackOpportunity: (oid: number) =>
    req<any>(`/opportunities/${oid}/track`, { method: "POST" }),
  // V2-M3 F8：兼容旧签名（传 string=store_id），新签名传参数对象（分页/搜索/筛选）
  suggestions: (params?: Record<string, string | number> | string) =>
    req<any>(`/suggestions${typeof params === "string" ? qs({ store_id: params }) : qs(params as any)}`),
  suggestion: (id: number) => req<any>(`/suggestions/${id}`),
  suggestionTrend: (id: number, days?: number) =>
    req<any>(`/suggestions/${id}/trend${days ? `?days=${days}` : ""}`),
  updateSuggestion: (id: number, body: any) =>
    req<any>(`/suggestions/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  confirmSuggestion: (id: number) =>
    req<any>(`/suggestions/${id}/confirm`, { method: "POST" }),
  closedLoopTasks: (storeId?: string) =>
    req<any>(`/closed-loop/tasks${qs({ store_id: storeId })}`),
  closedLoopEffects: (params?: Record<string, string> | string) =>
    req<any>(`/closed-loop/effects${typeof params === "string" ? qs({ store_id: params }) : qs(params || {})}`),
  createTask: (body: any) =>
    req<any>("/closed-loop/tasks", { method: "POST", body: JSON.stringify(body) }),
  updateTask: (id: number, body: any) =>
    req<any>(`/closed-loop/tasks/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  // V2-M3 F9：时效验证
  verifyTask: (id: number, body: any) =>
    req<any>(`/closed-loop/tasks/${id}/verify`, { method: "POST", body: JSON.stringify(body) }),
  metricsTrend: (params?: Record<string, string | number>) =>
    req<any>(`/metrics/trend${qs(params as any)}`),
  reports: () => req<any>("/reports"),
  generateReport: (body: any) =>
    req<any>("/reports/generate", { method: "POST", body: JSON.stringify(body) }),
  report: (id: number) => req<any>(`/reports/${id}`),
  deleteReport: (id: number) =>
    req<any>(`/reports/${id}`, { method: "DELETE" }),
  getSettings: () => req<any>("/settings/llm"),
  saveSettings: (body: any) =>
    req<any>("/settings/llm", { method: "PUT", body: JSON.stringify(body) }),

  // V2-M1 店铺
  stores: () => req<any>("/stores"),
  currentStores: () => req<any>("/stores/current"),
  createStore: (body: any) =>
    req<any>("/stores", { method: "POST", body: JSON.stringify(body) }),
  updateStore: (id: number, body: any) =>
    req<any>(`/stores/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  deleteStore: (id: number) =>
    req<any>(`/stores/${id}`, { method: "DELETE" }),
  storeDetail: (id: number) => req<any>(`/stores/${id}`),
  members: (sid: number) => req<any>(`/stores/${sid}/members`),
  addMember: (sid: number, body: any) =>
    req<any>(`/stores/${sid}/members`, { method: "POST", body: JSON.stringify(body) }),
  removeMember: (sid: number, mid: number) =>
    req<any>(`/stores/${sid}/members/${mid}`, { method: "DELETE" }),

  // V2-M1 数据导入
  importsTemplates: () => req<any>("/imports/templates"),
  importsBatches: () => req<any>("/imports/batches"),
  connectors: () => req<any>("/imports/connectors"),
  connector: (id: string) => req<any>(`/imports/connectors/${id}`),
  dataflow: () => req<any>("/dataflow"),
  orderStats: (params?: Record<string, string>) =>
    req<any>(`/orders/stats${qs(params || {})}`),
  uploadImport: (formData: FormData) =>
    fetch(`${BASE}/imports`, { method: "POST", body: formData }).then((res) => {
      if (!res.ok) return res.json().then((d) => Promise.reject(new Error(d.detail || `HTTP ${res.status}`)));
      return res.json();
    }),

  // V2-M1 技术文档
  dataSchema: () => req<any>("/docs/data-schema"),
  openapiDoc: () => req<any>("/docs/openapi.json"),

  // V2-M5 SKU×主题 退货归因报表
  skuTopicReport: (params?: Record<string, string>) =>
    req<any>(`/sku-topic/attribution${qs(params || {})}`),

  // V2-M2 F5 商品页
  products: (params?: Record<string, string>) =>
    req<any>(`/products${qs(params || {})}`),
  product: (pid: string) => req<any>(`/products/${pid}`),
  updateProduct: (pid: string, body: any) =>
    req<any>(`/products/${pid}`, { method: "PATCH", body: JSON.stringify(body) }),

  // V2-M2 F6 体验度量
  metricsOverview: (params?: Record<string, string>) =>
    req<any>(`/metrics/overview${qs(params || {})}`),

  // V2-M4 F11 优先级决策
  actionList: (params?: Record<string, string>) =>
    req<any>(`/decisions/action-list${qs(params || {})}`),
  // V2-M4 F12 反馈闭环（OA 推送）
  oaPush: (body: any) =>
    req<any>("/integrations/oa/push", { method: "POST", body: JSON.stringify(body) }),
  oaConfig: () => req<any>("/integrations/oa"),
  saveOaConfig: (body: any) =>
    req<any>("/integrations/oa", { method: "PUT", body: JSON.stringify(body) }),
  webhookTest: (body: any) =>
    req<any>("/integrations/test", { method: "POST", body: JSON.stringify(body) }),
  pushLogs: () => req<any>("/integrations/push-logs"),
};

export function exportUrl(id: number, format: "pptx" | "pdf") {
  return `${BASE}/reports/${id}/export?format=${format}`;
}
