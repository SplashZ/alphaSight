from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


class StockIdentity(BaseModel):
    symbol: str
    ts_code: str
    name: str
    market: str = "CN_A"
    exchange: str = ""
    industry: str = ""
    pinyin: str = ""
    latest_price: Optional[float] = None
    change_pct: Optional[float] = None


class QuoteSnapshot(BaseModel):
    price: Optional[float] = None
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    prev_close: Optional[float] = None
    change_amount: Optional[float] = None
    change_pct: Optional[float] = None
    volume: Optional[float] = None
    amount: Optional[float] = None
    turnover_rate: Optional[float] = None
    amplitude: Optional[float] = None
    volume_ratio: Optional[float] = None
    pe_ttm: Optional[float] = None
    pb: Optional[float] = None
    total_market_cap: Optional[float] = None
    float_market_cap: Optional[float] = None
    high_52w: Optional[float] = None
    low_52w: Optional[float] = None
    trade_date: str = ""
    source: str = ""


class KLineBar(BaseModel):
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float = 0.0
    amount: float = 0.0
    turnover_rate: Optional[float] = None
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    ma60: Optional[float] = None
    ma120: Optional[float] = None
    dif: Optional[float] = None
    dea: Optional[float] = None
    macd: Optional[float] = None
    rsi6: Optional[float] = None
    rsi12: Optional[float] = None
    rsi24: Optional[float] = None
    kdj_k: Optional[float] = None
    kdj_d: Optional[float] = None
    kdj_j: Optional[float] = None
    boll_upper: Optional[float] = None
    boll_mid: Optional[float] = None
    boll_lower: Optional[float] = None


class TechnicalMetrics(BaseModel):
    latest_close: Optional[float] = None
    trend_state: str = "数据不足"
    ma_alignment: str = "未知"
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    ma60: Optional[float] = None
    ma120: Optional[float] = None
    dif: Optional[float] = None
    dea: Optional[float] = None
    macd_hist: Optional[float] = None
    macd_signal: str = "中性"
    rsi6: Optional[float] = None
    rsi12: Optional[float] = None
    rsi24: Optional[float] = None
    rsi_state: str = "中性"
    kdj_k: Optional[float] = None
    kdj_d: Optional[float] = None
    kdj_j: Optional[float] = None
    kdj_state: str = "中性"
    boll_upper: Optional[float] = None
    boll_mid: Optional[float] = None
    boll_lower: Optional[float] = None
    boll_position: str = "中轨附近"
    atr14: Optional[float] = None
    volatility_20d_pct: Optional[float] = None
    volume_ratio_5d: Optional[float] = None
    return_5d_pct: Optional[float] = None
    return_20d_pct: Optional[float] = None
    return_60d_pct: Optional[float] = None
    return_120d_pct: Optional[float] = None
    support_levels: list[float] = Field(default_factory=list)
    resistance_levels: list[float] = Field(default_factory=list)
    primary_support: Optional[float] = None
    primary_resistance: Optional[float] = None
    suggested_stop_loss: Optional[float] = None
    patterns: list[str] = Field(default_factory=list)


class FinancialPeriod(BaseModel):
    period: str
    revenue: Optional[float] = None  # 亿元
    revenue_yoy: Optional[float] = None  # %
    net_profit: Optional[float] = None  # 亿元
    net_profit_yoy: Optional[float] = None  # %
    deduct_net_profit: Optional[float] = None  # 亿元
    gross_margin: Optional[float] = None  # %
    net_margin: Optional[float] = None  # %
    roe: Optional[float] = None  # %
    debt_ratio: Optional[float] = None  # %
    operating_cash_flow: Optional[float] = None  # 亿元
    eps: Optional[float] = None
    bps: Optional[float] = None


class FundamentalMetrics(BaseModel):
    pe_ttm: Optional[float] = None
    pb: Optional[float] = None
    ps_ttm: Optional[float] = None
    dividend_yield: Optional[float] = None
    pe_percentile_3y: Optional[float] = None
    pb_percentile_3y: Optional[float] = None
    latest_period: str = ""
    revenue_latest: Optional[float] = None
    revenue_yoy: Optional[float] = None
    net_profit_latest: Optional[float] = None
    net_profit_yoy: Optional[float] = None
    roe: Optional[float] = None
    gross_margin: Optional[float] = None
    net_margin: Optional[float] = None
    debt_ratio: Optional[float] = None
    operating_cash_flow: Optional[float] = None
    cash_flow_to_profit: Optional[float] = None
    eps: Optional[float] = None
    bps: Optional[float] = None
    quality_tags: list[str] = Field(default_factory=list)
    periods: list[FinancialPeriod] = Field(default_factory=list)


class CapitalFlowDay(BaseModel):
    date: str
    close: Optional[float] = None
    change_pct: Optional[float] = None
    main_net_inflow: Optional[float] = None  # 万元
    main_net_inflow_pct: Optional[float] = None  # %
    super_large_net: Optional[float] = None  # 万元
    large_net: Optional[float] = None  # 万元
    medium_net: Optional[float] = None  # 万元
    small_net: Optional[float] = None  # 万元


class CapitalMetrics(BaseModel):
    main_net_5d: Optional[float] = None  # 万元
    main_net_10d: Optional[float] = None  # 万元
    main_net_20d: Optional[float] = None  # 万元
    main_net_5d_pct_avg: Optional[float] = None
    latest_turnover: Optional[float] = None
    turnover_5d_avg: Optional[float] = None
    turnover_20d_avg: Optional[float] = None
    margin_balance: Optional[float] = None  # 亿元
    margin_balance_change_5d_pct: Optional[float] = None
    dragon_tiger_count_30d: int = 0
    dragon_tiger_records: list[dict[str, Any]] = Field(default_factory=list)
    capital_signals: list[str] = Field(default_factory=list)
    daily_flows: list[CapitalFlowDay] = Field(default_factory=list)


class NewsItem(BaseModel):
    title: str
    published_at: str = ""
    source: str = ""
    summary: str = ""
    url: str = ""
    category: Literal["news", "announcement", "web_search"] = "news"
    sentiment: Optional[Literal["positive", "neutral", "negative"]] = None


class RevenueSegment(BaseModel):
    period: str = ""
    category: Literal["产品", "行业", "地区"] = "产品"
    name: str
    revenue_yi: Optional[float] = None
    revenue_ratio_pct: Optional[float] = None
    gross_margin_pct: Optional[float] = None
    yoy_growth_pct: Optional[float] = None


class CompetitivenessPoint(BaseModel):
    category: str = ""
    keyword: str = ""
    content: str = ""


class PeerBenchmark(BaseModel):
    code: str = ""
    name: str
    total_cap_yi: Optional[float] = None
    revenue_yi: Optional[float] = None
    net_profit_yi: Optional[float] = None
    pe_ttm: Optional[float] = None
    pb: Optional[float] = None
    roe: Optional[float] = None
    net_margin: Optional[float] = None
    is_self: bool = False


class IndustryRankSummary(BaseModel):
    report_type: str = ""
    total_cap_rank: Optional[int] = None
    revenue_rank: Optional[int] = None
    net_profit_rank: Optional[int] = None
    industry_avg_roe: Optional[float] = None
    industry_avg_net_margin: Optional[float] = None
    industry_median_pe: Optional[float] = None
    peers: list[PeerBenchmark] = Field(default_factory=list)


class ResearchReportItem(BaseModel):
    title: str
    org_name: str = ""
    publish_date: str = ""
    rating_name: str = ""


class BusinessProfile(BaseModel):
    sub_industry: str = ""
    company_intro: str = ""
    main_business_scope: str = ""
    management_review_period: str = ""
    management_review: str = ""
    revenue_segments_period: str = ""
    revenue_segments: list[RevenueSegment] = Field(default_factory=list)
    region_segments: list[RevenueSegment] = Field(default_factory=list)
    core_competitiveness: list[CompetitivenessPoint] = Field(default_factory=list)
    industry_rank: Optional[IndustryRankSummary] = None
    research_reports: list[ResearchReportItem] = Field(default_factory=list)


class FlagshipProductInsight(BaseModel):
    product_name: str
    tag: Literal["技术含量最高", "利润率最高", "技术与利润双核心"] = "技术与利润双核心"
    gross_margin_and_profitability: str = ""
    tech_level_detail: str
    domestic_position_and_share: str
    global_position_and_benchmarks: str
    key_customers_and_moat: str = ""


class BusinessLineInsight(BaseModel):
    name: str
    role: Literal["主营核心", "高增长引擎"] = "主营核心"
    revenue_share_hint: str = ""
    development_stage: str = ""
    current_status: str
    growth_drivers_and_risks: str = ""


class UpcomingEventAlert(BaseModel):
    event_title: str
    expected_window: str
    category: Literal[
        "地缘与贸易政策",
        "产业链资本开支",
        "国内政策与监管",
        "公司经营与财报",
        "行业技术与周期",
    ] = "公司经营与财报"
    impact_direction: Literal["潜在利好", "潜在利空", "双向催化"] = "双向催化"
    importance: Literal["高", "中"] = "高"
    affected_business: str = ""
    impact_mechanism: str
    watch_signal: str = ""


class BusinessDeepDive(BaseModel):
    overview: str
    flagship_products: list[FlagshipProductInsight] = Field(default_factory=list)
    core_businesses: list[BusinessLineInsight] = Field(default_factory=list)
    high_growth_businesses: list[BusinessLineInsight] = Field(default_factory=list)
    industry_position_and_moat: str = ""
    peer_comparison_summary: str = ""
    upcoming_event_alerts: list[UpcomingEventAlert] = Field(default_factory=list)


class DataCompleteness(BaseModel):
    score: int = Field(default=100, ge=0, le=100)
    available_modules: list[str] = Field(default_factory=list)
    missing_modules: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class DimensionAnalysis(BaseModel):
    dimension: Literal["fundamental", "technical", "capital", "news"]
    title: str
    score: int = Field(ge=0, le=100)
    stance: Literal["看多", "偏多", "中性", "偏空", "看空"]
    summary: str
    key_tags: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    detailed_analysis: str
    confidence: Literal["高", "中", "低"] = "中"


class HorizonStrategy(BaseModel):
    horizon: str
    action: str
    rationale: str


class KeyPriceLevels(BaseModel):
    current_price: float
    support_zone: list[float] = Field(default_factory=list)
    resistance_zone: list[float] = Field(default_factory=list)
    stop_loss_ref: Optional[float] = None
    note: str = ""


class InvestmentAdvice(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    rating: Literal["强烈关注", "逢低关注", "中性观望", "谨慎回避"]
    one_line_verdict: str
    executive_summary: str
    cross_validation: str
    bull_points: list[str] = Field(default_factory=list)
    bear_points: list[str] = Field(default_factory=list)
    horizon_strategies: list[HorizonStrategy] = Field(default_factory=list)
    key_price_levels: KeyPriceLevels
    catalysts: list[str] = Field(default_factory=list)
    risk_warnings: list[str] = Field(default_factory=list)
    disclaimer: str = (
        "免责声明：本报告由量化程序与大语言模型基于公开市场数据自动生成，仅供投资研究与信息参考，"
        "不构成任何具体的证券买卖建议或收益承诺。股市有风险，投资需结合自身风险承受能力独立决策。"
    )


class StockAnalysisReport(BaseModel):
    report_id: str
    created_at: str
    stock: StockIdentity
    quote: QuoteSnapshot
    data_completeness: DataCompleteness
    technical: TechnicalMetrics
    fundamental: FundamentalMetrics
    capital: CapitalMetrics
    business_profile: BusinessProfile = Field(default_factory=BusinessProfile)
    business_insight: Optional[BusinessDeepDive] = None
    news_items: list[NewsItem] = Field(default_factory=list)
    kline: list[KLineBar] = Field(default_factory=list)
    dimensions: dict[str, DimensionAnalysis] = Field(default_factory=dict)
    advice: InvestmentAdvice
    llm_model: str = ""
    analysis_mode: Literal["llm", "quant_only"] = "llm"


class ReportSummaryItem(BaseModel):
    report_id: str
    created_at: str
    symbol: str
    ts_code: str
    name: str
    industry: str = ""
    latest_price: Optional[float] = None
    change_pct: Optional[float] = None
    overall_score: int
    rating: str
    one_line_verdict: str = ""
    analysis_mode: str = "llm"


class AnalyzeRequest(BaseModel):
    query: str = Field(..., min_length=1, description="股票代码、名称或拼音")
    force_refresh: bool = False
    quant_only: bool = False


class SettingsUpdateRequest(BaseModel):
    llm_base_url: str
    llm_api_key: Optional[str] = None
    llm_model: str
    llm_temperature: float = Field(default=0.2, ge=0.0, le=1.5)
    llm_timeout_seconds: int = Field(default=90, ge=15, le=300)
    search_provider: Literal["none", "tavily", "bocha"] = "none"
    search_api_key: Optional[str] = None


class SettingsResponse(BaseModel):
    llm_base_url: str
    llm_api_key_masked: str
    has_llm_api_key: bool
    llm_model: str
    llm_temperature: float
    llm_timeout_seconds: int
    search_provider: Literal["none", "tavily", "bocha"]
    search_api_key_masked: str
    has_search_api_key: bool
    presets: list[dict[str, Any]]
