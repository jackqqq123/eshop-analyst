/** 全局店铺筛选：localStorage 持久化 + 事件广播（切店后各页面自动重载） */

import { useEffect, useState } from "react";
import { api } from "./api";

const STORE_KEY = "eshop_store_id";

export function getStoreId(): string {
  try {
    return localStorage.getItem(STORE_KEY) || "";
  } catch {
    return "";
  }
}

export function setStoreId(id: string) {
  try {
    if (id) localStorage.setItem(STORE_KEY, id);
    else localStorage.removeItem(STORE_KEY);
  } catch {
    /* ignore */
  }
  window.dispatchEvent(new Event("storechange"));
}

/** 页面订阅当前店铺 id；storechange 事件触发时自动更新 */
export function useStoreId(): string {
  const [storeId, setStoreIdState] = useState(getStoreId);
  useEffect(() => {
    const handler = () => setStoreIdState(getStoreId());
    window.addEventListener("storechange", handler);
    return () => window.removeEventListener("storechange", handler);
  }, []);
  return storeId;
}

let cachedStores: { store_id: string; store_name: string }[] | null = null;

/** 店铺下拉列表（模块级缓存，切店后强制刷新） */
export async function loadStores(force = false) {
  if (!force && cachedStores) return cachedStores;
  const list = (await api.stores()) as { store_id: string; store_name: string }[];
  cachedStores = list;
  return list;
}

export function invalidateStores() {
  cachedStores = null;
}
