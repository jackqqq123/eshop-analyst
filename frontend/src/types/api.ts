/** 后端 API 类型定义（与 app/api/routers 对齐） */

export interface VoiceStats {
  total: number;
  complaint_count: number;
  sentiment_dist: Record<string, number>;
  per_product: { product_id: string; product_title: string; count: number }[];
  daily_trend: Record<string, number>;
}

export interface Overview {
  total: number;
  complaint_count: number;
  complaint_share: number;
  per_product: { product_id: string; product_title: string; count: number; share: number }[];
  sentiment_dist: Record<string, number>;
  daily_trend: Record<string, number>;
  topics_count: number;
  suggestions_count: number;
  closed_loop_done: number;
  closed_loop_total: number;
}

export interface Topic {
  id: number;
  topic_no: number;
  name: string;
  description: string;
  category: string;
  keywords: { word: string; weight: number }[];
  representative_text: { voice_id: number; text: string; score: number }[];
  voice_count: number;
  share_pct: number;
  sentiment_dist: Record<string, number>;
  daily_trend: Record<string, number>;
  product_dist: Record<string, number>;
  severity_llm: number;
  solvability_llm: number;
  status: string;
}

export interface Opportunity {
  id: number;
  topic_id: number;
  product_id: string;
  product_name: string;
  topic_name: string;
  voice_count: number;
  share_pct: number;
  frequency_score: number;
  impact_score: number;
  severity_score: number;
  trend_score: number;
  solvability_score: number;
  opportunity_score: number;
  rank: number;
}

export interface Suggestion {
  id: number;
  opportunity_id: number;
  topic_id: number;
  product_id: string;
  title: string;
  problem_desc: string;
  root_cause_hypothesis: string;
  measures: string[];
  expected_benefit: string;
  involved_departments: string[];
  priority: string;
  status: string;
  source: string;
  is_human_edited: boolean;
}

export interface ClosedLoopEffect {
  task_id: number;
  task_title: string;
  status: string;
  baseline_metric: { metric: string; baseline: number; target: number };
  suggestion_title: string | null;
  metrics: { date: string; share_pct: number | null; delta: number | null }[];
}

export interface ReportItem {
  id: number;
  report_type: string;
  title: string;
  period_start: string;
  period_end: string;
  status: string;
}

export interface ReportDetail {
  id: number;
  title: string;
  narrative: string;
  data: {
    total_voices: number;
    per_product: { product_id: string; product_title: string; count: number }[];
    top_topics: { name: string; category: string; voice_count: number; share_pct: number; sentiment_dist: Record<string, number> }[];
    suggestions: { title: string; priority: string; status: string; measures: string[] }[];
    closed_loop: { status_counts: Record<string, number>; task_effects: { task_title: string; status: string; baseline_metric: object; delta: number | null }[] };
  };
}
