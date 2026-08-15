/** API 客户端：fetch 封装 */

const BASE = "/api";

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
  overview: () => req<any>("/dashboard/overview"),
  top10: () => req<any>("/dashboard/top10"),
  topics: () => req<any>("/topics"),
  topic: (id: number) => req<any>(`/topics/${id}`),
  topicVoices: (id: number) => req<any>(`/topics/${id}/voices`),
  opportunities: (productId?: string) =>
    req<any>(`/opportunities${productId ? `?product_id=${productId}` : ""}`),
  suggestions: () => req<any>("/suggestions"),
  updateSuggestion: (id: number, body: any) =>
    req<any>(`/suggestions/${id}`, { method: "PUT", body: JSON.stringify(body) }),
  confirmSuggestion: (id: number) =>
    req<any>(`/suggestions/${id}/confirm`, { method: "POST" }),
  closedLoopTasks: () => req<any>("/closed-loop/tasks"),
  closedLoopEffects: () => req<any>("/closed-loop/effects"),
  createTask: (body: any) =>
    req<any>("/closed-loop/tasks", { method: "POST", body: JSON.stringify(body) }),
  updateTask: (id: number, body: any) =>
    req<any>(`/closed-loop/tasks/${id}`, { method: "PATCH", body: JSON.stringify(body) }),
  reports: () => req<any>("/reports"),
  generateReport: (body: any) =>
    req<any>("/reports/generate", { method: "POST", body: JSON.stringify(body) }),
  report: (id: number) => req<any>(`/reports/${id}`),
  getSettings: () => req<any>("/settings/llm"),
  saveSettings: (body: any) =>
    req<any>("/settings/llm", { method: "PUT", body: JSON.stringify(body) }),
};

export function exportUrl(id: number, format: "pptx" | "pdf") {
  return `${BASE}/reports/${id}/export?format=${format}`;
}
