export interface StockIdentity {
  symbol: string;
  ts_code: string;
  name: string;
  market: string;
  exchange: string;
  industry: string;
  pinyin: string;
  latest_price: number | null;
  change_pct: number | null;
}

export interface QuoteSnapshot {
  price: number | null;
  open: number | null;
  high: number | null;
  low: number | null;
  prev_close: number | null;
  change_amount: number | null;
  change_pct: number | null;
  volume: number | null;
  amount: number | null;
  turnover_rate: number | null;
  amplitude: number | null;
  volume_ratio: number | null;
  pe_ttm: number | null;
  pb: number | null;
  total_market_cap: number | null;
  float_market_cap: number | null;
  high_52w: number | null;
  low_52w: number | null;
  trade_date: string;
  source: string;
}

export interface KLineBar {
  date: string;
  open: number;
  close: number;
  high: number;
  low: number;
  volume: number;
  amount: number;
  turnover_rate: number | null;
  ma5: number | null;
  ma10: number | null;
  ma20: number | null;
  ma60: number | null;
  ma120: number | null;
  dif: number | null;
  dea: number | null;
  macd: number | null;
  rsi6: number | null;
  rsi12: number | null;
  rsi24: number | null;
  kdj_k: number | null;
  kdj_d: number | null;
  kdj_j: number | null;
  boll_upper: number | null;
  boll_mid: number | null;
  boll_lower: number | null;
}

export interface TechnicalMetrics {
  latest_close: number | null;
  trend_state: string;
  ma_alignment: string;
  ma5: number | null;
  ma10: number | null;
  ma20: number | null;
  ma60: number | null;
  ma120: number | null;
  dif: number | null;
  dea: number | null;
  macd_hist: number | null;
  macd_signal: string;
  rsi6: number | null;
  rsi12: number | null;
  rsi24: number | null;
  rsi_state: string;
  kdj_k: number | null;
  kdj_d: number | null;
  kdj_j: number | null;
  kdj_state: string;
  boll_upper: number | null;
  boll_mid: number | null;
  boll_lower: number | null;
  boll_position: string;
  atr14: number | null;
  volatility_20d_pct: number | null;
  volume_ratio_5d: number | null;
  return_5d_pct: number | null;
  return_20d_pct: number | null;
  return_60d_pct: number | null;
  return_120d_pct: number | null;
  support_levels: number[];
  resistance_levels: number[];
  primary_support: number | null;
  primary_resistance: number | null;
  suggested_stop_loss: number | null;
  patterns: string[];
}

export interface FinancialPeriod {
  period: string;
  revenue: number | null;
  revenue_yoy: number | null;
  net_profit: number | null;
  net_profit_yoy: number | null;
  deduct_net_profit: number | null;
  gross_margin: number | null;
  net_margin: number | null;
  roe: number | null;
  debt_ratio: number | null;
  operating_cash_flow: number | null;
  eps: number | null;
  bps: number | null;
}

export interface FundamentalMetrics {
  pe_ttm: number | null;
  pb: number | null;
  ps_ttm: number | null;
  dividend_yield: number | null;
  pe_percentile_3y: number | null;
  pb_percentile_3y: number | null;
  latest_period: string;
  revenue_latest: number | null;
  revenue_yoy: number | null;
  net_profit_latest: number | null;
  net_profit_yoy: number | null;
  roe: number | null;
  gross_margin: number | null;
  net_margin: number | null;
  debt_ratio: number | null;
  operating_cash_flow: number | null;
  cash_flow_to_profit: number | null;
  eps: number | null;
  bps: number | null;
  quality_tags: string[];
  periods: FinancialPeriod[];
}

export interface CapitalFlowDay {
  date: string;
  close: number | null;
  change_pct: number | null;
  main_net_inflow: number | null;
  main_net_inflow_pct: number | null;
  super_large_net: number | null;
  large_net: number | null;
  medium_net: number | null;
  small_net: number | null;
}

export interface CapitalMetrics {
  main_net_5d: number | null;
  main_net_10d: number | null;
  main_net_20d: number | null;
  main_net_5d_pct_avg: number | null;
  latest_turnover: number | null;
  turnover_5d_avg: number | null;
  turnover_20d_avg: number | null;
  margin_balance: number | null;
  margin_balance_change_5d_pct: number | null;
  dragon_tiger_count_30d: number;
  dragon_tiger_records: Array<Record<string, unknown>>;
  capital_signals: string[];
  daily_flows: CapitalFlowDay[];
}

export interface NewsItem {
  title: string;
  published_at: string;
  source: string;
  summary: string;
  url: string;
  category: "news" | "announcement" | "web_search";
  sentiment: "positive" | "neutral" | "negative" | null;
}

export interface RevenueSegment {
  period: string;
  category: "产品" | "行业" | "地区";
  name: string;
  revenue_yi: number | null;
  revenue_ratio_pct: number | null;
  gross_margin_pct: number | null;
  yoy_growth_pct: number | null;
}

export interface CompetitivenessPoint {
  category: string;
  keyword: string;
  content: string;
}

export interface PeerBenchmark {
  code: string;
  name: string;
  total_cap_yi: number | null;
  revenue_yi: number | null;
  net_profit_yi: number | null;
  pe_ttm: number | null;
  pb: number | null;
  roe: number | null;
  net_margin: number | null;
  is_self: boolean;
}

export interface IndustryRankSummary {
  report_type: string;
  total_cap_rank: number | null;
  revenue_rank: number | null;
  net_profit_rank: number | null;
  industry_avg_roe: number | null;
  industry_avg_net_margin: number | null;
  industry_median_pe: number | null;
  peers: PeerBenchmark[];
}

export interface ResearchReportItem {
  title: string;
  org_name: string;
  publish_date: string;
  rating_name: string;
}

export interface BusinessProfile {
  sub_industry: string;
  company_intro: string;
  main_business_scope: string;
  management_review_period: string;
  management_review: string;
  revenue_segments_period: string;
  revenue_segments: RevenueSegment[];
  region_segments: RevenueSegment[];
  core_competitiveness?: CompetitivenessPoint[];
  industry_rank?: IndustryRankSummary | null;
  research_reports?: ResearchReportItem[];
}

export interface FlagshipProductInsight {
  product_name: string;
  tag: "技术含量最高" | "利润率最高" | "技术与利润双核心";
  gross_margin_and_profitability: string;
  tech_level_detail: string;
  domestic_position_and_share: string;
  global_position_and_benchmarks: string;
  key_customers_and_moat: string;
}

export interface BusinessLineInsight {
  name: string;
  role: "主营核心" | "高增长引擎";
  revenue_share_hint: string;
  development_stage: string;
  current_status: string;
  growth_drivers_and_risks: string;
}

export interface UpcomingEventAlert {
  event_title: string;
  expected_window: string;
  category:
    | "地缘与贸易政策"
    | "产业链资本开支"
    | "国内政策与监管"
    | "公司经营与财报"
    | "行业技术与周期";
  impact_direction: "潜在利好" | "潜在利空" | "双向催化";
  importance: "高" | "中";
  affected_business: string;
  impact_mechanism: string;
  watch_signal: string;
}

export interface BusinessDeepDive {
  overview: string;
  flagship_products?: FlagshipProductInsight[];
  core_businesses: BusinessLineInsight[];
  high_growth_businesses: BusinessLineInsight[];
  industry_position_and_moat: string;
  peer_comparison_summary?: string;
  upcoming_event_alerts: UpcomingEventAlert[];
}

export interface DataCompleteness {
  score: number;
  available_modules: string[];
  missing_modules: string[];
  notes: string[];
}

export interface DimensionAnalysis {
  dimension: "fundamental" | "technical" | "capital" | "news";
  title: string;
  score: number;
  stance: "看多" | "偏多" | "中性" | "偏空" | "看空";
  summary: string;
  key_tags: string[];
  highlights: string[];
  risks: string[];
  detailed_analysis: string;
  confidence: "高" | "中" | "低";
}

export interface HorizonStrategy {
  horizon: string;
  action: string;
  rationale: string;
}

export interface KeyPriceLevels {
  current_price: number;
  support_zone: number[];
  resistance_zone: number[];
  stop_loss_ref: number | null;
  note: string;
}

export interface InvestmentAdvice {
  overall_score: number;
  rating: "强烈关注" | "逢低关注" | "中性观望" | "谨慎回避";
  one_line_verdict: string;
  executive_summary: string;
  cross_validation: string;
  bull_points: string[];
  bear_points: string[];
  horizon_strategies: HorizonStrategy[];
  key_price_levels: KeyPriceLevels;
  catalysts: string[];
  risk_warnings: string[];
  disclaimer: string;
}

export interface StockAnalysisReport {
  report_id: string;
  created_at: string;
  stock: StockIdentity;
  quote: QuoteSnapshot;
  data_completeness: DataCompleteness;
  technical: TechnicalMetrics;
  fundamental: FundamentalMetrics;
  capital: CapitalMetrics;
  business_profile?: BusinessProfile;
  business_insight?: BusinessDeepDive | null;
  news_items: NewsItem[];
  kline: KLineBar[];
  dimensions: Record<string, DimensionAnalysis>;
  advice: InvestmentAdvice;
  llm_model: string;
  analysis_mode: "llm" | "quant_only";
}

export interface ReportSummaryItem {
  report_id: string;
  created_at: string;
  symbol: string;
  ts_code: string;
  name: string;
  industry: string;
  latest_price: number | null;
  change_pct: number | null;
  overall_score: number;
  rating: string;
  one_line_verdict: string;
  analysis_mode: string;
}

export interface LLMPreset {
  id: string;
  name: string;
  base_url: string;
  default_model: string;
  models: string[];
}

export interface SettingsResponse {
  llm_base_url: string;
  llm_api_key_masked: string;
  has_llm_api_key: boolean;
  llm_model: string;
  llm_temperature: number;
  llm_timeout_seconds: number;
  search_provider: "none" | "tavily" | "bocha";
  search_api_key_masked: string;
  has_search_api_key: boolean;
  presets: LLMPreset[];
}

export interface SettingsUpdatePayload {
  llm_base_url: string;
  llm_api_key?: string | null;
  llm_model: string;
  llm_temperature: number;
  llm_timeout_seconds: number;
  search_provider: "none" | "tavily" | "bocha";
  search_api_key?: string | null;
}

export interface QuantReadyPayload {
  stock: StockIdentity;
  quote: QuoteSnapshot;
  data_completeness: DataCompleteness;
  technical: TechnicalMetrics;
  fundamental: FundamentalMetrics;
  capital: CapitalMetrics;
  business_profile?: BusinessProfile;
  news_items: NewsItem[];
  kline: KLineBar[];
  analysis_mode: "llm" | "quant_only";
}
