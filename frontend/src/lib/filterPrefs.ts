/** 主题/机会页筛选偏好 localStorage 持久化（V2-M2 F7 共同约定） */

const KEY = "eshop_filter_prefs";

export interface FilterPrefs {
  product_id?: string;
  window?: string;
  start?: string;
  end?: string;
  opportunity_type?: string;
}

export function getFilterPrefs(): FilterPrefs {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as FilterPrefs) : {};
  } catch {
    return {};
  }
}

export function setFilterPrefs(p: FilterPrefs) {
  try {
    localStorage.setItem(KEY, JSON.stringify(p));
  } catch {
    /* ignore */
  }
}
