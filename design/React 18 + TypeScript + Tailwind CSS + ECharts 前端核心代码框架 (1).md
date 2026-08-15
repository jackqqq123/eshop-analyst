# React 18 \+ TypeScript \+ Tailwind CSS \+ ECharts 前端核心代码框架

下面给你完整的前端核心代码框架，基于 **React 18 \+ TypeScript \+ Tailwind CSS \+ ECharts** 实现，严格对齐上面的美术规范，包含布局、核心页面、AI 智能体助手三大块，可直接接入你的后端接口使用。

## 一、项目目录结构

```Plaintext
src/
├── components/
│   ├── layout/
│   │   ├── Sidebar.tsx       # 侧边导航
│   │   ├── Header.tsx        # 顶部导航+店铺切换
│   │   └── PageContainer.tsx # 页面容器
│   ├── common/
│   │   ├── Card.tsx          # 通用卡片
│   │   ├── StatCard.tsx      # KPI指标卡
│   │   └── Tag.tsx           # 标签组件
│   └── ai-assistant/
│       ├── AIAssistant.tsx   # AI悬浮入口+对话面板
│       └── ChatMessage.tsx   # 消息气泡
├── pages/
│   ├── Dashboard.tsx         # 概览页
│   ├── DataEntry.tsx         # 数据录入页
│   ├── Topics.tsx            # 主题挖掘
│   ├── Opportunities.tsx     # 改进机会
│   ├── ImprovementTracking.tsx # 改进跟踪
│   └── EffectCurves.tsx      # 效果曲线
├── styles/
│   └── index.css             # 全局样式
├── config/
│   └── theme.ts              # 主题色值常量
└── App.tsx
```

## 二、主题配置与全局样式

### `src/config/theme.ts`

```TypeScript
// 严格对齐美术规范色值
export const theme = {
  colors: {
    primary: {
      50: '#F2F7FF',
      100: '#E8F3FF',
      500: '#4080FF',
      600: '#165DFF',
    },
    accent: {
      orange: '#FF7A00',
      purple: '#722ED1',
    },
    status: {
      success: '#00B42A',
      warning: '#FF7D00',
      danger: '#F53F3F',
      neutral: '#86909C',
    },
    neutral: {
      white: '#FFFFFF',
      50: '#F7F8FA',
      100: '#F2F3F5',
      300: '#C9CDD4',
      500: '#86909C',
      700: '#4E5969',
      900: '#1D2129',
    },
  },
  spacing: {
    xs: '4px',
    sm: '8px',
    md: '16px',
    lg: '24px',
    xl: '32px',
  },
  radius: {
    sm: '4px',
    md: '6px',
    lg: '8px',
    xl: '12px',
  },
  shadow: {
    card: '0 2px 8px rgba(0, 0, 0, 0.06)',
    cardHover: '0 4px 12px rgba(0, 0, 0, 0.08)',
    modal: '0 8px 24px rgba(0, 0, 0, 0.12)',
  },
};

// 图表标准配色盘
export const chartColors = [
  '#165DFF', '#FF7A00', '#00B42A', '#F53F3F',
  '#722ED1', '#14C9C9', '#F7BA1E',
];
```

### `src/styles/index.css`

```CSS
@tailwind base;
@tailwind components;
@tailwind utilities;

:root {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  color: #1D2129;
  background-color: #F7F8FA;
}

* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

body {
  font-size: 14px;
  line-height: 1.5;
}

/* 数字等宽字体 */
.font-number {
  font-family: "Inter", "Roboto Mono", monospace;
  font-variant-numeric: tabular-nums;
}

/* 过渡统一规范 */
.transition-base {
  transition: all 200ms ease-in-out;
}

/* 滚动条美化 */
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}
::-webkit-scrollbar-thumb {
  background: #C9CDD4;
  border-radius: 3px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
```

## 三、布局组件

### `src/components/layout/Sidebar.tsx`

```TypeScript
import React from 'react';
import { NavLink } from 'react-router-dom';

const menuItems = [
  { path: '/', label: '数据概览', icon: '📊' },
  { path: '/data-entry', label: '数据录入', icon: '📤' },
  { path: '/stores', label: '店铺管理', icon: '🏪' },
  { path: '/topics', label: '主题挖掘', icon: '🔍' },
  { path: '/opportunities', label: '改进机会', icon: '💡' },
  { path: '/improvements', label: '改进跟踪', icon: '✅' },
  { path: '/effect-curves', label: '效果曲线', icon: '📈' },
  { path: '/decisions', label: '优先级决策', icon: '🎯' },
  { path: '/tech-docs', label: '技术文档', icon: '📑' },
];

const Sidebar: React.FC = () => {
  return (
    <aside className="w-[220px] h-screen bg-white border-r border-neutral-100 flex flex-col fixed left-0 top-0">
      <div className="h-14 flex items-center px-4 border-b border-neutral-100">
        <span className="font-semibold text-lg text-neutral-900">原声分析平台</span>
      </div>
      <nav className="flex-1 py-3 px-2 space-y-1">
        {menuItems.map((item) => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `flex items-center h-10 px-4 rounded-md text-sm transition-base ${
                isActive
                  ? 'bg-primary-50 text-primary-600 font-medium border-l-3 border-primary-600'
                  : 'text-neutral-700 hover:bg-neutral-50'
              }`
            }
          >
            <span className="mr-2">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  );
};

export default Sidebar;
```

### `src/components/layout/Header.tsx`

```TypeScript
import React, { useState } from 'react';

const mockStores = [
  { id: 1, name: '小熊电器官方旗舰店' },
  { id: 2, name: '小熊电器京东自营店' },
];

const Header: React.FC = () => {
  const [currentStore, setCurrentStore] = useState(mockStores[0]);

  return (
    <header className="h-14 bg-white border-b border-neutral-100 flex items-center justify-between px-6 fixed top-0 left-[220px] right-0 z-10">
      <div className="flex items-center">
        <span className="text-sm text-neutral-500 mr-2">当前店铺：</span>
        <select
          value={currentStore.id}
          onChange={(e) => setCurrentStore(mockStores.find(s => s.id === Number(e.target.value))!)}
          className="h-8 px-3 border border-neutral-100 rounded-md text-sm focus:border-primary-600 outline-none transition-base"
        >
          {mockStores.map(store => (
            <option key={store.id} value={store.id}>{store.name}</option>
          ))}
        </select>
      </div>
      <div className="flex items-center space-x-4">
        <span className="text-sm text-neutral-700">管理员</span>
      </div>
    </header>
  );
};

export default Header;
```

## 四、核心新增：AI 智能体助手组件

### `src/components/ai-assistant/AIAssistant.tsx`

```TypeScript
import React, { useState, useRef, useEffect } from 'react';
import ChatMessage from './ChatMessage';

interface Message {
  id: number;
  role: 'user' | 'ai';
  content: string;
}

const quickActions = [
  '本周数据概览',
  'TOP3 改进机会',
  '退货率分析',
  '生成周报',
];

const AIAssistant: React.FC = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 1,
      role: 'ai',
      content: '你好，我是智能分析助手。可以帮你查询数据、分析问题、生成报告，试试点击下方快捷指令吧～',
    },
  ]);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // 模拟AI回复（实际对接你的后端大模型接口）
  const handleSend = async (text: string) => {
    if (!text.trim()) return;

    const userMsg: Message = {
      id: Date.now(),
      role: 'user',
      content: text,
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');

    // 模拟接口延迟
    setTimeout(() => {
      const aiMsg: Message = {
        id: Date.now() + 1,
        role: 'ai',
        content: `已为你分析：当前店铺近7天退货率 8.9%，较上周上升 1.2%。主要集中在「加湿器噪音大」主题，关联商品 B001 退货率最高（12.3%），建议优先排查该批次品控问题。`,
      };
      setMessages((prev) => [...prev, aiMsg]);
    }, 800);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend(input);
    }
  };

  return (
    <>
      {/* 悬浮入口按钮 */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="fixed bottom-6 right-6 w-14 h-14 rounded-full bg-primary-600 text-white shadow-lg hover:scale-105 transition-base z-50 flex items-center justify-center text-xl"
      >
        💬
      </button>

      {/* 对话面板 */}
      {isOpen && (
        <div className="fixed bottom-24 right-6 w-[380px] h-[600px] bg-white rounded-xl shadow-modal flex flex-col z-50 animate-fadeIn">
          {/* 标题栏 */}
          <div className="h-12 px-4 flex items-center justify-between border-b border-neutral-100 bg-neutral-50 rounded-t-xl">
            <span className="font-medium text-neutral-900">智能分析助手</span>
            <button
              onClick={() => setIsOpen(false)}
              className="text-neutral-500 hover:text-neutral-700 transition-base"
            >
              ✕
            </button>
          </div>

          {/* 快捷指令 */}
          <div className="px-3 py-2 border-b border-neutral-100 flex gap-2 overflow-x-auto">
            {quickActions.map((action) => (
              <button
                key={action}
                onClick={() => handleSend(action)}
                className="shrink-0 h-7 px-3 bg-neutral-100 rounded-full text-xs text-neutral-700 hover:bg-primary-50 hover:text-primary-600 transition-base"
              >
                {action}
              </button>
            ))}
          </div>

          {/* 消息区 */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3">
            {messages.map((msg) => (
              <ChatMessage key={msg.id} message={msg} />
            ))}
            <div ref={messagesEndRef} />
          </div>

          {/* 输入栏 */}
          <div className="h-14 px-3 border-t border-neutral-100 flex items-center gap-2">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="输入你的问题..."
              className="flex-1 h-9 px-3 bg-neutral-50 rounded-md text-sm outline-none focus:bg-white focus:border-primary-600 border border-transparent transition-base"
            />
            <button
              onClick={() => handleSend(input)}
              className="h-9 px-4 bg-primary-600 text-white rounded-md text-sm hover:bg-primary-500 transition-base"
            >
              发送
            </button>
          </div>
        </div>
      )}
    </>
  );
};

export default AIAssistant;
```

### `src/components/ai-assistant/ChatMessage.tsx`

```TypeScript
import React from 'react';
import ReactMarkdown from 'react-markdown';

interface Message {
  role: 'user' | 'ai';
  content: string;
}

const ChatMessage: React.FC<{ message: Message }> = ({ message }) => {
  const isUser = message.role === 'user';

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
      <div
        className={`max-w-[80%] px-3 py-2 text-sm leading-relaxed ${
          isUser
            ? 'bg-primary-600 text-white rounded-lg rounded-tr-sm'
            : 'bg-neutral-50 text-neutral-900 rounded-lg rounded-tl-sm'
        }`}
      >
        {isUser ? (
          message.content
        ) : (
          <ReactMarkdown
            components={{
              p: ({ children }) => <p className="mb-1 last:mb-0">{children}</p>,
              code: ({ children }) => (
                <code className="bg-neutral-100 px-1 rounded text-xs">{children}</code>
              ),
            }}
          >
            {message.content}
          </ReactMarkdown>
        )}
      </div>
    </div>
  );
};

export default ChatMessage;
```

## 五、核心页面示例：概览页

### `src/pages/Dashboard.tsx`

```TypeScript
import React from 'react';
import ReactECharts from 'echarts-for-react';
import StatCard from '../components/common/StatCard';
import { chartColors } from '../config/theme';

const Dashboard: React.FC = () => {
  const trendOption = {
    grid: { top: 20, right: 20, bottom: 30, left: 50 },
    tooltip: { trigger: 'axis' },
    legend: { data: ['好评率', '退货率', '投诉声量'], right: 20, top: 0, textStyle: { fontSize: 12 } },
    xAxis: {
      type: 'category',
      data: ['08-09', '08-10', '08-11', '08-12', '08-13', '08-14', '08-15'],
      axisLine: { lineStyle: { color: '#F2F3F5' } },
      axisLabel: { color: '#86909C', fontSize: 12 },
    },
    yAxis: [
      {
        type: 'value',
        max: 100,
        axisLabel: { color: '#86909C', fontSize: 12, formatter: '{value}%' },
        splitLine: { lineStyle: { color: '#F2F3F5', type: 'dashed' } },
      },
    ],
    series: [
      {
        name: '好评率',
        type: 'line',
        smooth: true,
        data: [92.3, 91.8, 92.1, 90.5, 91.2, 92.0, 92.5],
        lineStyle: { color: chartColors[2], width: 2 },
        itemStyle: { color: chartColors[2] },
      },
      {
        name: '退货率',
        type: 'line',
        smooth: true,
        data: [7.2, 7.8, 8.1, 9.5, 9.2, 8.9, 8.9],
        lineStyle: { color: chartColors[3], width: 2 },
        itemStyle: { color: chartColors[3] },
      },
      {
        name: '投诉声量',
        type: 'bar',
        data: [42, 38, 51, 67, 58, 49, 45],
        itemStyle: { color: chartColors[0], borderRadius: [2, 2, 0, 0] },
        barWidth: 12,
      },
    ],
  };

  return (
    <div className="space-y-6">
      {/* KPI 指标卡 */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard label="总声量" value="1,101" trend="+12.5%" trendUp={false} />
        <StatCard label="好评率" value="92.5%" trend="+0.8%" trendUp={true} />
        <StatCard label="退货率" value="8.9%" trend="+1.2%" trendUp={false} />
        <StatCard label="待处理改进" value="26" trend="-3" trendUp={true} />
      </div>

      {/* 趋势图 */}
      <div className="bg-white rounded-lg shadow-card p-6">
        <h3 className="text-base font-medium text-neutral-900 mb-4">近7天体验指标趋势</h3>
        <ReactECharts option={trendOption} style={{ height: 300 }} />
      </div>

      {/* TOP 问题 + 商品排行 */}
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-white rounded-lg shadow-card p-6">
          <h3 className="text-base font-medium text-neutral-900 mb-4">TOP 5 问题主题</h3>
          <div className="space-y-3">
            {['噪音问题', '漏水故障', '包装破损', '按键失灵', '异味'].map((item, i) => (
              <div key={item} className="flex items-center justify-between">
                <div className="flex items-center">
                  <span className="w-5 h-5 rounded-full bg-primary-50 text-primary-600 text-xs flex items-center justify-center mr-3">{i + 1}</span>
                  <span className="text-sm text-neutral-700">{item}</span>
                </div>
                <span className="text-sm font-number text-neutral-900">128 条</span>
              </div>
            ))}
          </div>
        </div>
        <div className="bg-white rounded-lg shadow-card p-6">
          <h3 className="text-base font-medium text-neutral-900 mb-4">高退货率商品 TOP5</h3>
          <div className="space-y-3">
            {[
              { name: '加湿器 B001', rate: '12.3%' },
              { name: '煮蛋器 C023', rate: '10.1%' },
              { name: '电热壶 D012', rate: '9.5%' },
              { name: '酸奶机 A008', rate: '8.7%' },
              { name: '料理机 E005', rate: '7.9%' },
            ].map((item, i) => (
              <div key={item.name} className="flex items-center justify-between">
                <div className="flex items-center">
                  <span className="w-5 h-5 rounded-full bg-danger-50 text-danger text-xs flex items-center justify-center mr-3">{i + 1}</span>
                  <span className="text-sm text-neutral-700">{item.name}</span>
                </div>
                <span className="text-sm font-number text-danger">{item.rate}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
```

### `src/components/common/StatCard.tsx`

```TypeScript
import React from 'react';

interface Props {
  label: string;
  value: string;
  trend: string;
  trendUp: boolean;
}

const StatCard: React.FC<Props> = ({ label, value, trend, trendUp }) => {
  return (
    <div className="bg-white rounded-lg shadow-card p-5 hover:shadow-cardHover transition-base">
      <p className="text-sm text-neutral-500 mb-2">{label}</p>
      <p className="text-2xl font-semibold font-number text-neutral-900 mb-1">{value}</p>
      <p className={`text-xs font-number ${trendUp ? 'text-success' : 'text-danger'}`}>
        {trendUp ? '↑' : '↓'} {trend} 较上周
      </p>
    </div>
  );
};

export default StatCard;
```

## 六、Tailwind 配置文件补充

`tailwind.config.js`

```JavaScript
/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#F2F7FF',
          100: '#E8F3FF',
          500: '#4080FF',
          600: '#165DFF',
        },
        neutral: {
          50: '#F7F8FA',
          100: '#F2F3F5',
          300: '#C9CDD4',
          500: '#86909C',
          700: '#4E5969',
          900: '#1D2129',
        },
        success: '#00B42A',
        warning: '#FF7D00',
        danger: '#F53F3F',
      },
      borderRadius: {
        md: '6px',
        lg: '8px',
        xl: '12px',
      },
      boxShadow: {
        card: '0 2px 8px rgba(0, 0, 0, 0.06)',
        cardHover: '0 4px 12px rgba(0, 0, 0, 0.08)',
        modal: '0 8px 24px rgba(0, 0, 0, 0.12)',
      },
    },
  },
  plugins: [],
};
```

---

## 使用说明

1. 基于 `Vite + React + TypeScript` 初始化项目，安装 `tailwindcss`、`echarts`、`echarts-for-react`、`react-router-dom`、`react-markdown` 依赖

2. 把上述代码按目录结构放入对应文件

3. 在 `App.tsx` 中引入 Sidebar、Header、AIAssistant 和路由配置

4. 后端接口对接：把 AI 对话、数据查询的模拟逻辑替换为真实 API 请求即可

需要我补充哪一页的完整代码（比如数据录入管线、改进跟踪双视图、效果曲线），或者需要把 AI 对接改成调用具体的大模型接口，直接说就行。

> （注：部分内容可能由 AI 生成）
