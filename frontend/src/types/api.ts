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
  exposure_score: number;
  return_rate_score: number | null;
  opportunity_type: string | null;
  opportunity_score: number;
  rank: number;
  // V2-M6 机会跟踪：关联建议
  suggestion_id?: number | null;
  suggestion_status?: string | null;
}

// ---------- V2-M2 F5 商品页 ----------

export interface Product {
  id: number;
  product_id: string;
  store_id: string | null;
  product_title: string | null;
  image_url: string | null;
  product_url: string | null;
  price_min: number | null;
  price_max: number | null;
  sales_count: number | null;
  good_review_rate: number | null;
  return_rate: number | null;
  stats_start: string | null;
  stats_end: string | null;
  specs: Record<string, string>;
  owner: string | null;
  notes: string | null;
}

export interface ProductOpportunity {
  id: number;
  topic_id: number | null;
  topic_name: string | null;
  topic_category: string | null;
  product_id: string | null;
  product_name: string | null;
  voice_count: number | null;
  opportunity_score: number;
  return_rate_score: number | null;
  share_pct: number;
  status: string | null;
}

export interface ProductSuggestion {
  id: number;
  title: string | null;
  problem_desc: string | null;
  priority: string | null;
  status: string | null;
  measures: string[];
  expected_benefit: string | null;
  opportunity_id: number | null;
}

export interface ProductDetail extends Product {
  metrics: {
    voice_count: number;
    complaint_count: number;
    rated_count: number;
    good_review_rate: number | null;
    return_rate: number | null;
    review_source: "na" | "real";
  };
  opportunities: ProductOpportunity[];
  suggestions: ProductSuggestion[];
}

// ---------- V2-M2 F6 体验度量 ----------

export interface MetricsOverview {
  source: "real" | "na";
  window: { key: string; start: string | null; end: string | null };
  review: {
    rated_count: number;
    good_count: number;
    mid_count: number;
    bad_count: number;
    good_rate: number | null;
    mid_rate: number | null;
    bad_rate: number | null;
  };
  voice_total: number;
  complaint_count: number;
  complaint_rate: number | null;
  order_total: number;
  refunded_count: number;
  pending_refund_count: number;
  return_rate: number | null;
  return_rate_with_pending: number | null;
}

export interface Suggestion {
  id: number;
  opportunity_id: number | null;
  topic_id: number | null;
  product_id: string | null;
  title: string | null;
  problem_desc: string | null;
  root_cause_hypothesis: string | null;
  measures: string[];
  expected_benefit: string | null;
  evidence_voice_ids: number[];
  evidence_texts: { voice_id: number; text: string; channel?: string }[];
  quantified_target: { metric?: string; baseline?: number; target?: number };
  involved_departments: string[];
  priority: string | null;
  status: string | null;
  source: string | null;
  is_human_edited: boolean;
  created_at?: string | null;
  // V2-M4 F11/F12
  priority_score?: number | null;
  priority_basis?: PriorityBasis | null;
  oa_ticket_no?: string | null;
  pushed_at?: string | null;
}

export interface PriorityFactor {
  points: number;
  score?: number | null;
  frequency?: number | null;
  impact?: number | null;
  severity?: number | null;
  trend?: number | null;
  return_rate_score?: number | null;
  trend_score?: number | null;
  rate_pct?: number | null;
  orders_total?: number | null;
  refunded?: number | null;
  pending?: number | null;
  good_rate?: number | null;
  rated?: number | null;
  defaulted?: boolean;
  solvability_score?: number | null;
}

export interface PriorityBasis {
  weights: Record<string, number>;
  factors: {
    opportunity: PriorityFactor;
    trend_worsening: PriorityFactor;
    return_rate: PriorityFactor;
    review_impact: PriorityFactor;
    solvability: PriorityFactor;
  };
  thresholds: { P0: number; P1: number };
  level: string;
}

// V2-M4 F11 优先级行动清单
export interface DecisionAction {  id: number;
  opportunity_id: number | null;
  topic_id: number | null;
  product_id: string | null;
  title: string | null;
  problem_desc: string | null;
  measures: string[];
  expected_benefit: string | null;
  quantified_target: { metric?: string; baseline?: number; target?: number };
  involved_departments: string[];
  priority: string | null;
  status: string | null;
  priority_score: number | null;
  priority_basis: PriorityBasis | null;
  opportunity_score: number | null;
  return_rate_pct: number | null;
  trend_score: number | null;
  solvability_score: number | null;
  oa_ticket_no: string | null;
  pushed_at: string | null;
}

// ---------- V2-M4 F12 反馈闭环 ----------

export interface OaConfig {
  webhook_url: string;
  token_masked: string;
  has_token: boolean;
  push_template: string;
}

export interface OaPushResult {
  oa_ticket_no: string;
  pushed: boolean;
  note: string | null;
  suggestion_id: number | null;
  task_id: number | null;
  status: string;
}

export interface PushLog {
  id: number;
  direction: "push" | "callback";
  target: string;
  suggestion_id: number | null;
  task_id: number | null;
  oa_ticket_no: string | null;
  status: string;
  payload: Record<string, any>;
  created_at: string | null;
}

// ---------- V2-M4 F2 产品统计时间跨度 ----------

export interface ProductSetting {
  id: number;
  product_id: string;
  product_title: string | null;
  store_id: string | null;
  stats_start_date: string | null;
  stats_window_days: number | null;
  use_custom_window: boolean;
  notes: string | null;
  updated_at: string | null;
}

export interface SuggestionPage {
  total: number;
  page: number;
  page_size: number;
  items: Suggestion[];
}

export type EffectVerdict = "pending" | "observing" | "effective" | "ineffective";

export interface ClosedLoopEffect {
  task_id: number;
  task_title: string;
  status: string;
  baseline_metric: { metric?: string; baseline?: number | null; target?: number | null };
  suggestion_title: string | null;
  suggestion_id: number | null;
  product_id: string | null;
  // V2-M3 F9 时效验证
  measure_landed_date: string | null;
  effect_window_days: number | null;
  effect_metric: string | null;
  effect_verdict: EffectVerdict | null;
  // V2-M4 M5 数据来源标注
  data_source?: "demo" | "auto";
  metrics: { date: string; share_pct: number | null; delta: number | null; source?: string }[];
}

// ---------- V2-M3 F9 效果曲线 ----------

export interface TrendPoint {
  date: string;
  value: number | null;
  base_count: number;
}

export interface TrendLandmark {
  task_id: number;
  task_title: string;
  date: string;
  effect_metric: string | null;
  effect_window_days: number | null;
  effect_verdict: EffectVerdict | null;
  baseline: number | null;
}

export interface MetricsTrend {
  product_id: string;
  metric: string;
  window: { key: string; start: string | null; end: string | null };
  data_source?: "auto" | "na" | "demo";
  points: TrendPoint[];
  landmarks: TrendLandmark[];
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
    experience_metrics?: {
      good_review_rate: number | null;
      mid_review_rate: number | null;
      bad_review_rate: number | null;
      rated_count: number;
      return_rate: number | null;
      return_rate_with_pending: number | null;
      order_total: number;
      refunded_count: number;
      pending_refund_count: number;
      review_note?: string | null;
      order_note?: string | null;
    };
    closed_loop: { status_counts: Record<string, number>; task_effects: { task_title: string; status: string; baseline_metric: object; delta: number | null; data_source?: string }[] };
  };
}

// ---------- V2-M5 SKU×主题 退货归因 ----------

export interface SkuTopicSku {
  sku_name: string;
  order_count: number;
  refunded: number;
  pending: number;
  return_rate: number | null;
  return_rate_with_pending: number | null;
}

export interface SkuTopicProduct {
  product_id: string;
  product_title: string;
  order_total: number;
  refunded: number;
  pending: number;
  return_rate: number | null;
  return_rate_with_pending: number | null;
  voice_count: number;
  // 商品级主题声量（原声无颜色字段，SKU 级不可观测——诚实分层口径）
  topic_voices: Record<string, number>;
  skus: SkuTopicSku[];
}

export interface SkuTopicTopic {
  id: number;
  name: string;
  category: string;
  voice_count: number;
  product_dist: Record<string, number>;
}

export interface SkuTopicReport {
  window: { key: string; start: string | null; end: string | null };
  overall: {
    order_total: number;
    refunded: number;
    pending: number;
    return_rate: number | null;
    return_rate_with_pending: number | null;
    voice_total: number;
    complaint_count: number;
    membership_total: number;
    sku_with_orders: number;
  };
  topics: SkuTopicTopic[];
  products: SkuTopicProduct[];
}
