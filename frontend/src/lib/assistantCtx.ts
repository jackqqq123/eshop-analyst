/** AI 副驾打开上下文：App 提供，Topbar/各页可触发 */

import { createContext, useContext } from "react";

export const AssistantCtx = createContext<() => void>(() => undefined);
export const useOpenAssistant = () => useContext(AssistantCtx);
