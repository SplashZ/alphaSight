from __future__ import annotations

from typing import Any, Literal

from app.schemas.report import (
    BusinessDeepDive,
    BusinessLineInsight,
    BusinessProfile,
    CapitalMetrics,
    DimensionAnalysis,
    FlagshipProductInsight,
    FundamentalMetrics,
    HorizonStrategy,
    InvestmentAdvice,
    KeyPriceLevels,
    NewsItem,
    QuoteSnapshot,
    StockIdentity,
    TechnicalMetrics,
    UpcomingEventAlert,
)


def _clamp(v: float, lo: int = 10, hi: int = 95) -> int:
    return int(max(lo, min(hi, round(v))))


def _stance(score: int) -> Literal["看多", "偏多", "中性", "偏空", "看空"]:
    if score >= 78:
        return "看多"
    if score >= 62:
        return "偏多"
    if score >= 45:
        return "中性"
    if score >= 30:
        return "偏空"
    return "看空"


def _rating(score: int) -> Literal["强烈关注", "逢低关注", "中性观望", "谨慎回避"]:
    if score >= 80:
        return "强烈关注"
    if score >= 65:
        return "逢低关注"
    if score >= 45:
        return "中性观望"
    return "谨慎回避"


def build_quant_dimension(
    dim: Literal["fundamental", "technical", "capital", "news"],
    stock: StockIdentity,
    quote: QuoteSnapshot,
    fundamental: FundamentalMetrics,
    technical: TechnicalMetrics,
    capital: CapitalMetrics,
    news_items: list[NewsItem],
) -> DimensionAnalysis:
    if dim == "fundamental":
        score = 55
        highlights: list[str] = []
        risks: list[str] = []
        if fundamental.roe is not None:
            if fundamental.roe >= 15:
                score += 12
                highlights.append(f"净资产收益率(ROE)达 {fundamental.roe:.1f}%，资本回报能力优秀")
            elif fundamental.roe >= 8:
                score += 4
                highlights.append(f"ROE 为 {fundamental.roe:.1f}%，盈利能力处于稳健区间")
            else:
                score -= 8
                risks.append(f"ROE 仅 {fundamental.roe:.1f}%，净资产盈利效率偏弱")
        if fundamental.revenue_yoy is not None:
            if fundamental.revenue_yoy >= 15:
                score += 10
                highlights.append(f"最新报告期营收同比 +{fundamental.revenue_yoy:.1f}%，成长动能较强")
            elif fundamental.revenue_yoy < -5:
                score -= 10
                risks.append(f"最新报告期营收同比 {fundamental.revenue_yoy:.1f}%，收入端承压")
        if fundamental.net_profit_yoy is not None:
            if fundamental.net_profit_yoy >= 20:
                score += 10
                highlights.append(f"归母净利润同比 +{fundamental.net_profit_yoy:.1f}%，利润弹性突出")
            elif fundamental.net_profit_yoy < -15:
                score -= 12
                risks.append(f"归母净利润同比 {fundamental.net_profit_yoy:.1f}%，盈利增速承压")
        if fundamental.pe_percentile_3y is not None:
            if fundamental.pe_percentile_3y <= 30:
                score += 8
                highlights.append(f"PE(TTM) 处于近 3 年 {fundamental.pe_percentile_3y:.0f}% 低分位，安全边际较好")
            elif fundamental.pe_percentile_3y >= 75:
                score -= 8
                risks.append(f"PE(TTM) 处于近 3 年 {fundamental.pe_percentile_3y:.0f}% 高分位，估值消化压力偏大")
        if fundamental.debt_ratio is not None and fundamental.debt_ratio >= 75:
            score -= 6
            risks.append(f"资产负债率 {fundamental.debt_ratio:.1f}%，需关注偿债与财务杠杆")

        s = _clamp(score)
        return DimensionAnalysis(
            dimension="fundamental",
            title="基本面与估值分析",
            score=s,
            stance=_stance(s),
            summary=(
                f"{stock.name}最新报告期({fundamental.latest_period or '暂缺'}) PE(TTM) 为 "
                f"{fundamental.pe_ttm if fundamental.pe_ttm is not None else 'N/A'}，PB 为 "
                f"{fundamental.pb if fundamental.pb is not None else 'N/A'}，基本面量化综合评分 {s} 分。"
            ),
            key_tags=fundamental.quality_tags[:4] or ["基本面量化评估"],
            highlights=highlights or ["具备基础经营数据，建议结合定期报告跟踪盈利兑现"],
            risks=risks or ["行业周期波动及后续财报增速不及预期风险"],
            detailed_analysis=(
                f"当前基于量化规则评估：{stock.name}（{stock.ts_code}）最新披露财报期为 "
                f"{fundamental.latest_period or '未知'}，营业收入 {fundamental.revenue_latest or 'N/A'} 亿元"
                f"（同比 {fundamental.revenue_yoy if fundamental.revenue_yoy is not None else 'N/A'}%），"
                f"归母净利润 {fundamental.net_profit_latest or 'N/A'} 亿元"
                f"（同比 {fundamental.net_profit_yoy if fundamental.net_profit_yoy is not None else 'N/A'}%），"
                f"毛利率 {fundamental.gross_margin if fundamental.gross_margin is not None else 'N/A'}%，"
                f"ROE {fundamental.roe if fundamental.roe is not None else 'N/A'}%。"
                "配置大模型 API Key 后可获得结合行业逻辑的深度 AI 基本面研报。"
            ),
            confidence="中" if fundamental.periods else "低",
        )

    if dim == "technical":
        score = 52
        highlights = []
        risks = []
        if technical.ma_alignment == "标准多头排列":
            score += 18
            highlights.append("均线呈标准多头排列，中短期趋势向上")
        elif technical.ma_alignment == "标准空头排列":
            score -= 18
            risks.append("均线呈空头排列，上方均线阻力较重")
        elif "多头" in technical.ma_alignment or "站上" in technical.ma_alignment:
            score += 8
            highlights.append(f"均线结构偏积极：{technical.ma_alignment}")
        else:
            score -= 5
            risks.append(f"均线结构偏弱或震荡：{technical.ma_alignment}")

        if "金叉" in technical.macd_signal or "多头红柱" in technical.macd_signal:
            score += 10
            highlights.append(f"MACD 指标偏多：{technical.macd_signal}")
        elif "死叉" in technical.macd_signal or "空头绿柱" in technical.macd_signal:
            score -= 10
            risks.append(f"MACD 动能偏弱：{technical.macd_signal}")

        if technical.rsi6 is not None:
            if technical.rsi6 >= 80:
                score -= 5
                risks.append(f"RSI(6) 达 {technical.rsi6}，短线存在超买回踩风险")
            elif technical.rsi6 <= 25:
                highlights.append(f"RSI(6) 为 {technical.rsi6}，进入短线超卖观察区")

        s = _clamp(score)
        return DimensionAnalysis(
            dimension="technical",
            title="技术面与量价形态",
            score=s,
            stance=_stance(s),
            summary=(
                f"当前处于「{technical.trend_state}」，{technical.ma_alignment}，"
                f"MACD 显示{technical.macd_signal}，参考支撑 {technical.primary_support} / 压力 {technical.primary_resistance}。"
            ),
            key_tags=technical.patterns[:4] or [technical.trend_state, technical.ma_alignment],
            highlights=highlights or ["量价结构保持正常波动，关注关键均线得失"],
            risks=risks or ["若有效跌破主要支撑位需警惕趋势转弱"],
            detailed_analysis=(
                f"技术面硬计算显示：{stock.name}最新收盘价 {technical.latest_close}，"
                f"MA5/MA20/MA60 分别为 {technical.ma5}/{technical.ma20}/{technical.ma60}，"
                f"近 20 日涨跌幅 {technical.return_20d_pct}%，布林带位于「{technical.boll_position}」，"
                f"KDJ 状态为「{technical.kdj_state}」。下方主要支撑位参考 {technical.support_levels}，"
                f"上方主要压力位参考 {technical.resistance_levels}，ATR(14) 波动幅度约 {technical.atr14}。"
            ),
            confidence="高" if technical.latest_close is not None else "低",
        )

    if dim == "capital":
        score = 52
        highlights = []
        risks = []
        if capital.main_net_5d is not None:
            if capital.main_net_5d > 0:
                score += 14 if capital.main_net_5d > 5000 else 7
                highlights.append(f"近 5 日主力资金累计净流入 {capital.main_net_5d:.0f} 万元")
            else:
                score -= 14 if capital.main_net_5d < -5000 else 7
                risks.append(f"近 5 日主力资金累计净流出 {abs(capital.main_net_5d):.0f} 万元")
        if capital.margin_balance_change_5d_pct is not None:
            if capital.margin_balance_change_5d_pct > 2:
                score += 6
                highlights.append(f"融资余额近 5 日增长 +{capital.margin_balance_change_5d_pct:.1f}%")
            elif capital.margin_balance_change_5d_pct < -2:
                score -= 5
                risks.append(f"融资余额近 5 日回落 {capital.margin_balance_change_5d_pct:.1f}%")
        if capital.dragon_tiger_count_30d > 0:
            highlights.append(f"近 30 日上榜龙虎榜 {capital.dragon_tiger_count_30d} 次，资金关注度高")

        s = _clamp(score)
        return DimensionAnalysis(
            dimension="capital",
            title="资金面与筹码结构",
            score=s,
            stance=_stance(s),
            summary=(
                f"近 5 日主力净流入 {capital.main_net_5d if capital.main_net_5d is not None else 'N/A'} 万元，"
                f"近 20 日净流入 {capital.main_net_20d if capital.main_net_20d is not None else 'N/A'} 万元，"
                f"最新换手率 {capital.latest_turnover if capital.latest_turnover is not None else 'N/A'}%。"
            ),
            key_tags=capital.capital_signals[:4] or ["资金面量化评估"],
            highlights=highlights or ["资金面整体平稳，暂无极端失血迹象"],
            risks=risks or ["需警惕高位放量滞涨或主力持续派发信号"],
            detailed_analysis=(
                f"资金与筹码硬指标统计：近 5/10/20 日主力资金净流入分别为 "
                f"{capital.main_net_5d}/{capital.main_net_10d}/{capital.main_net_20d} 万元，"
                f"5 日平均换手率 {capital.turnover_5d_avg}% vs 20 日平均换手率 {capital.turnover_20d_avg}%。"
                f"最新融资余额 {capital.margin_balance if capital.margin_balance is not None else 'N/A'} 亿元。"
            ),
            confidence="中" if capital.daily_flows else "低",
        )

    # news
    pos_kw = ("增长", "预增", "突破", "中标", "回购", "分红", "获批", "新高", "利好", "增持")
    neg_kw = ("下滑", "亏损", "减持", "处罚", "诉讼", "警示", "下跌", "风险", "质押", "立案")
    pos_cnt = 0
    neg_cnt = 0
    for item in news_items:
        text = f"{item.title} {item.summary}"
        p_hit = any(k in text for k in pos_kw)
        n_hit = any(k in text for k in neg_kw)
        if p_hit and not n_hit:
            item.sentiment = "positive"
            pos_cnt += 1
        elif n_hit and not p_hit:
            item.sentiment = "negative"
            neg_cnt += 1
        else:
            item.sentiment = "neutral"

    score = _clamp(55 + (pos_cnt - neg_cnt) * 6)
    return DimensionAnalysis(
        dimension="news",
        title="消息面与舆情催化",
        score=score,
        stance=_stance(score),
        summary=f"近期共抓取 {len(news_items)} 条相关新闻与公告，其中偏正面 {pos_cnt} 条、偏负面 {neg_cnt} 条。",
        key_tags=[f"资讯{len(news_items)}条", f"正面{pos_cnt}", f"负面{neg_cnt}"],
        highlights=[n.title for n in news_items if n.sentiment == "positive"][:3]
        or ["近期舆情整体平稳，未出现明显重大突发利空"],
        risks=[n.title for n in news_items if n.sentiment == "negative"][:3]
        or ["消息面变化较快，建议持续关注定期报告与临时公告"],
        detailed_analysis=(
            f"在纯量化快速模式下，系统基于关键词规则对近期 {len(news_items)} 条个股新闻及上市公司公告进行了情绪初筛。"
            "配置大模型 API Key 后，消息面分析师将对公告语义、业绩预期差与行业催化做深度解读。"
        ),
        confidence="中" if news_items else "低",
    )


def build_quant_advice(
    stock: StockIdentity,
    quote: QuoteSnapshot,
    technical: TechnicalMetrics,
    dimensions: dict[str, DimensionAnalysis],
) -> InvestmentAdvice:
    weights = {"fundamental": 0.32, "technical": 0.28, "capital": 0.22, "news": 0.18}
    weighted = sum(dimensions[k].score * w for k, w in weights.items() if k in dimensions)
    overall = _clamp(weighted)
    rating = _rating(overall)

    curr = quote.price or technical.latest_close or 0.0
    sup = technical.primary_support or round(curr * 0.94, 2)
    res = technical.primary_resistance or round(curr * 1.06, 2)
    stop = technical.suggested_stop_loss or round(sup * 0.97, 2)

    sup_lo = round(min(sup, curr) * 0.985, 2)
    sup_hi = round(min(sup * 1.01, curr), 2)
    res_lo = round(max(res * 0.99, curr), 2)
    res_hi = round(max(res, curr) * 1.015, 2)

    bulls: list[str] = []
    bears: list[str] = []
    for d in dimensions.values():
        if d.highlights:
            bulls.append(f"【{d.title[:3]}】{d.highlights[0]}")
        if d.risks:
            bears.append(f"【{d.title[:3]}】{d.risks[0]}")

    return InvestmentAdvice(
        overall_score=overall,
        rating=rating,
        one_line_verdict=f"量化综合评分 {overall}/100（{rating}），当前{technical.trend_state}，建议结合关键价位分批跟踪。",
        executive_summary=(
            f"{stock.name}（{stock.ts_code}）当前在基本面({dimensions['fundamental'].score}分)、"
            f"技术面({dimensions['technical'].score}分)、资金面({dimensions['capital'].score}分)与"
            f"消息面({dimensions['news'].score}分)四维加权得分为 {overall} 分，综合评级为「{rating}」。"
            "当前为量化基准评估模式，建议在右上角设置中配置大模型 API Key 以启用 4 维度多智能体深度交叉研判。"
        ),
        cross_validation=(
            f"基本面立场「{dimensions['fundamental'].stance}」，技术面立场「{dimensions['technical'].stance}」，"
            f"资金面立场「{dimensions['capital'].stance}」，消息面立场「{dimensions['news'].stance}」。"
            "需重点观察量价突破与主力资金是否同步形成共振。"
        ),
        bull_points=bulls[:4],
        bear_points=bears[:4],
        horizon_strategies=[
            HorizonStrategy(
                horizon="短线 (1-2周)",
                action="依托支撑位观察量价" if overall >= 60 else "谨慎观望为主",
                rationale=f"当前{technical.trend_state}，{technical.macd_signal}，短线紧盯 {sup_lo}~{sup_hi} 支撑表现与主力资金流向。",
            ),
            HorizonStrategy(
                horizon="中线 (1-3月)",
                action="逢回踩分批跟踪" if overall >= 65 else "等待趋势明朗",
                rationale="结合季报业绩增速、估值历史分位与 20/60 日均线方向，确认基本面与趋势共振后再提升仓位。",
            ),
            HorizonStrategy(
                horizon="长线 (6月+)",
                action="聚焦基本面与估值安全边际",
                rationale="长期回报核心取决于 ROE 持续性、现金流质量及行业景气周期，建议跟踪后续财报兑现度。",
            ),
        ],
        key_price_levels=KeyPriceLevels(
            current_price=round(curr, 2),
            support_zone=[sup_lo, sup_hi],
            resistance_zone=[res_lo, res_hi],
            stop_loss_ref=round(stop, 2),
            note="基于近期枢轴点、关键均线与 ATR(14) 波动幅度客观测算，仅供风控与交易节奏参考。",
        ),
        catalysts=[
            "后续定期财报业绩增速与盈利质量兑现",
            "所属行业景气度及政策催化落地",
            "主力资金持续净流入并放量突破上方压力区",
        ],
        risk_warnings=[
            "大盘系统性风格切换与流动性收缩风险",
            "若有效跌破技术支撑及参考止损位，需防范趋势下行风险",
        ],
    )


def build_quant_business_insight(
    stock: StockIdentity,
    business_profile: BusinessProfile,
    fundamental: FundamentalMetrics,
    news_items: list[NewsItem],
) -> BusinessDeepDive:
    """Deterministic business breakdown & industry-aware event alerts when LLM is unavailable."""
    segs = [s for s in business_profile.revenue_segments if s.name not in ("其他", "其他业务", "补充")]
    other_segs = [s for s in business_profile.revenue_segments if s not in segs]
    ordered_segs = segs + other_segs

    core_list: list[BusinessLineInsight] = []
    growth_list: list[BusinessLineInsight] = []

    for s in ordered_segs[:3]:
        parts = []
        if s.revenue_ratio_pct is not None:
            parts.append(f"占比 {s.revenue_ratio_pct:.1f}%")
        if s.gross_margin_pct is not None:
            parts.append(f"毛利率 {s.gross_margin_pct:.1f}%")
        if s.yoy_growth_pct is not None:
            parts.append(f"同比 {'+' if s.yoy_growth_pct > 0 else ''}{s.yoy_growth_pct:.1f}%")
        hint = " / ".join(parts) or "主营披露项"
        is_fast = (s.yoy_growth_pct is not None and s.yoy_growth_pct >= 20.0)
        stage = (
            "高速增长放量期"
            if is_fast
            else ("稳健核心压舱石" if (s.revenue_ratio_pct or 0) >= 35 else "协同配套业务")
        )
        line = BusinessLineInsight(
            name=s.name,
            role="高增长引擎" if (is_fast and (s.revenue_ratio_pct or 0) < 50) else "主营核心",
            revenue_share_hint=hint,
            development_stage=stage,
            current_status=(
                f"最新报告期（{s.period or business_profile.revenue_segments_period}）实现收入 "
                f"{f'{s.revenue_yi:.2f} 亿元' if s.revenue_yi is not None else '未单独披露'}，"
                f"当前在公司营收盘子中承担{'核心收入来源' if (s.revenue_ratio_pct or 0) >= 30 else '重要结构补充'}角色。"
            ),
            growth_drivers_and_risks=(
                "受益于下游景气与份额提升，重点观察毛利率与订单持续性。"
                if is_fast
                else "核心看行业需求周期、产能利用率及定价能力变化。"
            ),
        )
        if line.role == "高增长引擎":
            growth_list.append(line)
        else:
            core_list.append(line)

    # Also promote fastest-growing segment into high_growth_businesses if none triggered above
    if not growth_list:
        by_yoy = [s for s in ordered_segs if s.yoy_growth_pct is not None]
        by_yoy.sort(key=lambda x: x.yoy_growth_pct or -999, reverse=True)
        if by_yoy and (by_yoy[0].yoy_growth_pct or 0) > 8:
            top = by_yoy[0]
            growth_list.append(
                BusinessLineInsight(
                    name=top.name,
                    role="高增长引擎",
                    revenue_share_hint=(
                        f"占比 {top.revenue_ratio_pct or '--'}% / 同比 +{top.yoy_growth_pct:.1f}%"
                    ),
                    development_stage="增速领先板块",
                    current_status=(
                        f"在最新披露的主营构成中同比增速居前（+{top.yoy_growth_pct:.1f}%），"
                        "是拉动公司整体收入与估值弹性的关键边际增量。"
                    ),
                    growth_drivers_and_risks="需持续跟踪后续季报该业务占比是否继续抬升以及盈利兑现度。",
                )
            )

    if not core_list:
        core_list.append(
            BusinessLineInsight(
                name=stock.industry or "核心主营业务",
                role="主营核心",
                revenue_share_hint=f"最新期总营收 {fundamental.revenue_latest or '--'} 亿元",
                development_stage="常规经营周期",
                current_status=business_profile.main_business_scope[:160]
                or f"{stock.name}深耕{stock.industry or '所属细分'}领域，配置大模型 API Key 可获得结合财报经营评述的深度业务拆解。",
                growth_drivers_and_risks="建议跟踪定期报告中主营收入结构与毛利率演变。",
            )
        )

    # Industry-aware upcoming event reminders
    ind_text = f"{stock.industry} {business_profile.sub_industry} {business_profile.main_business_scope}"
    alerts: list[UpcomingEventAlert] = []

    if any(k in ind_text for k in ("半导体", "芯片", "集成电路", "算力", "人工智能", "服务器", "软件", "光模块", "电子", "通信")):
        alerts.append(
            UpcomingEventAlert(
                event_title="美国对华科技/半导体出口管制与实体清单审查节点",
                expected_window="季度/年度政策审查窗口（持续高频跟踪）",
                category="地缘与贸易政策",
                impact_direction="双向催化",
                importance="高",
                affected_business=core_list[0].name,
                impact_mechanism="若美方收紧先进制程设备、EDA 或算力芯片出口禁令，短期可能扰动海外供应链，但中长期将直接加速国内晶圆厂、设备材料与国产算力的替代采购进程。",
                watch_signal="重点关注美国商务部 BIS 规则修订公告、国内头部晶圆厂/算力厂商国产化导入进展。",
            )
        )
        alerts.append(
            UpcomingEventAlert(
                event_title="国内外互联网与云大厂新一轮 AI 资本开支（CapEx）指引",
                expected_window="季度财报季（每季度末至次月集中披露）",
                category="产业链资本开支",
                impact_direction="潜在利好",
                importance="高",
                affected_business=growth_list[0].name if growth_list else core_list[0].name,
                impact_mechanism="阿里、腾讯、字节、华为及海外云巨头若扩大 AI 基础设施与数据中心资本开支，将直接拉动上游芯片制造、算力配套与电子元器件订单能见度。",
                watch_signal="跟踪大厂季报 CapEx 同比增速、智算中心招投标规模与公司季度合同负债变化。",
            )
        )
    elif any(k in ind_text for k in ("电池", "新能源", "汽车", "光伏", "风电", "储能", "电力")):
        alerts.append(
            UpcomingEventAlert(
                event_title="欧美新能源关税、碳足迹壁垒与海外本土化政策节点",
                expected_window="半年度贸易复审与海外建厂投产窗口",
                category="地缘与贸易政策",
                impact_direction="潜在利空",
                importance="高",
                affected_business="海外出口及全球化业务",
                impact_mechanism="欧美关税调整或本土化补贴门槛变化直接影响出海毛利率与订单节奏，具备海外本地产能布局的企业相对具备抗冲击优势。",
                watch_signal="跟踪欧盟/美国贸易裁决公告、公司海外工厂产能爬坡及海外营收占比变动。",
            )
        )
        alerts.append(
            UpcomingEventAlert(
                event_title="国内以旧换新补贴延续与电网/车企年度招标扩产周期",
                expected_window="政策年度窗口及季度排产节点",
                category="产业链资本开支",
                impact_direction="潜在利好",
                importance="高",
                affected_business=core_list[0].name,
                impact_mechanism="补贴政策与下游主机厂/电网投资节奏决定行业排产景气与上游材料价格弹性。",
                watch_signal="跟踪月度行业装机/销量数据、排产环比变动及碳酸锂等上游成本曲线。",
            )
        )
    elif any(k in ind_text for k in ("医药", "制药", "生物", "医疗")):
        alerts.append(
            UpcomingEventAlert(
                event_title="国家医保目录谈判、集采续约与创新药出海审批节点",
                expected_window="年度医保谈判及临床里程碑窗口",
                category="国内政策与监管",
                impact_direction="双向催化",
                importance="高",
                affected_business=core_list[0].name,
                impact_mechanism="集采降价压制仿制药存量利润，而创新药纳入医保或达成海外 BD 授权则带来显著业绩与估值重构。",
                watch_signal="关注国家医保局政策目录、NMPA/FDA 审评进展及重磅管线临床数据读出。",
            )
        )
    elif any(k in ind_text for k in ("酒", "消费", "食品", "家电", "零售")):
        alerts.append(
            UpcomingEventAlert(
                event_title="核心消费旺季动销（春节/中秋/大促）与促消费政策窗口",
                expected_window="传统节日旺季与重要政策会议窗口",
                category="国内政策与监管",
                impact_direction="双向催化",
                importance="高",
                affected_business=core_list[0].name,
                impact_mechanism="宏观消费刺激力度与旺季终端开瓶/动销直接决定渠道库存去化速度与核心单品批价稳定性。",
                watch_signal="重点盯防渠道批价走势、经销商库存周转天数及公司季度合同负债（预收款）。",
            )
        )
    else:
        alerts.append(
            UpcomingEventAlert(
                event_title="宏观政策会议与下游重点行业资本开支节奏窗口",
                expected_window="季度政策窗口与行业招标季",
                category="产业链资本开支",
                impact_direction="双向催化",
                importance="高",
                affected_business=core_list[0].name,
                impact_mechanism="宏观财政/货币发力节奏及下游头部客户资本开支计划直接影响公司新签订单与收入确认进度。",
                watch_signal="跟踪行业招投标景气度、PMI/社融等宏观先行指标及公司大额订单公告。",
            )
        )

    # Always include earnings / disclosure node alert
    alerts.append(
        UpcomingEventAlert(
            event_title="定期财报、业绩预告及主营业务增速兑现窗口",
            expected_window="下一财报披露窗口（年报/季报及业绩快报期）",
            category="公司经营与财报",
            impact_direction="双向催化",
            importance="高",
            affected_business="主营及高增长业务整体",
            impact_mechanism="市场将根据最新营收增速、毛利率变化与经营现金流检验高增长业务是否兑现预期，容易触发估值重估或预期修正。",
            watch_signal="关注业绩预告/快报、分产品毛利率变化及管理层对下一季度的指引口径。",
        )
    )

    overseas = [r for r in business_profile.region_segments if any(k in r.name for k in ("海外", "国外", "境外", "欧美", "出口"))]
    if overseas and (overseas[0].revenue_ratio_pct or 0) >= 15:
        alerts.append(
            UpcomingEventAlert(
                event_title=f"海外营收敞口（约 {overseas[0].revenue_ratio_pct:.1f}%）相关的汇率与贸易壁垒波动",
                expected_window="持续跟踪（汇率变动及目标市场贸易政策期）",
                category="地缘与贸易政策",
                impact_direction="双向催化",
                importance="中",
                affected_business=overseas[0].name,
                impact_mechanism="公司海外收入占比较高，人民币汇率波动、关税调整及海外地缘摩擦将直接影响汇兑损益与出口竞争力。",
                watch_signal="关注美元兑人民币汇率趋势、目标出口区域关税政策及公司海外订单增速。",
            )
        )

    overview = (
        business_profile.management_review[:200]
        if business_profile.management_review
        else (
            business_profile.company_intro[:180]
            or f"{stock.name}（{stock.ts_code}）属于{business_profile.sub_industry or stock.industry or 'A股'}板块。"
        )
    )

    # Build flagship product insight from highest-margin & primary granular segments + F10 core competitiveness
    flagship_products: list[FlagshipProductInsight] = []
    comp_texts = [c.content for c in business_profile.core_competitiveness if c.content]
    tech_excerpt = comp_texts[0][:220] if comp_texts else business_profile.main_business_scope[:220]
    rank = business_profile.industry_rank
    rank_desc = ""
    if rank:
        parts = []
        if rank.total_cap_rank:
            parts.append(f"总市值同行业第 {rank.total_cap_rank}")
        if rank.revenue_rank:
            parts.append(f"营收第 {rank.revenue_rank}")
        if rank.net_profit_rank:
            parts.append(f"净利润第 {rank.net_profit_rank}")
        rank_desc = "、".join(parts)

    if ordered_segs:
        # Pick top revenue product and (if distinct) highest gross margin product
        primary_seg = ordered_segs[0]
        gm_candidates = [s for s in ordered_segs if s.gross_margin_pct is not None]
        highest_gm_seg = (
            max(gm_candidates, key=lambda s: s.gross_margin_pct or -1.0)
            if gm_candidates
            else primary_seg
        )
        chosen_pairs: list[tuple[Any, Literal["技术含量最高", "利润率最高", "技术与利润双核心"]]] = []
        if highest_gm_seg.name == primary_seg.name:
            chosen_pairs.append((primary_seg, "技术与利润双核心"))
        else:
            chosen_pairs.append((primary_seg, "技术含量最高"))
            chosen_pairs.append((highest_gm_seg, "利润率最高"))

        for seg, tag in chosen_pairs:
            gm_val = seg.gross_margin_pct if seg.gross_margin_pct is not None else fundamental.gross_margin
            flagship_products.append(
                FlagshipProductInsight(
                    product_name=seg.name,
                    tag=tag,
                    gross_margin_and_profitability=(
                        f"该业务最新披露营收占比 {seg.revenue_ratio_pct or '--'}%，"
                        f"毛利率约 {f'{gm_val:.1f}%' if gm_val is not None else '未单独披露'}，"
                        f"公司整体销售净利率 {f'{fundamental.net_margin:.1f}%' if fundamental.net_margin is not None else '--'}"
                        f"{f'（同行业均值 {rank.industry_avg_net_margin:.1f}%）' if rank and rank.industry_avg_net_margin is not None else ''}。"
                    ),
                    tech_level_detail=tech_excerpt
                    or f"{stock.name}核心主营产品线，具体制程/代际参数建议配置大模型 API Key 开启深度产业研报剖析。",
                    domestic_position_and_share=(
                        f"所属细分赛道：{business_profile.sub_industry or stock.industry}。"
                        + (f"在 A 股同行业上市公司中{rank_desc}。" if rank_desc else "")
                        + "（当前为量化基准模式，配置大模型 API Key 后将结合券商研报与行业数据库补充具体国内市占率与竞品拆解）"
                    ),
                    global_position_and_benchmarks=(
                        "当前处于纯量化规则模式，尚未调用大模型进行跨国龙头（欧美日韩头部企业）技术代际与全球市占率横向对标；"
                        "点击右上角「配置模型」填入 API Key 后即可输出精确对标国际龙头的深度评估。"
                    ),
                    key_customers_and_moat=(
                        comp_texts[1][:140]
                        if len(comp_texts) > 1
                        else "依托高强度研发投入、长期客户产线认证壁垒及核心供应链绑定构建护城河。"
                    ),
                )
            )

    peer_summary = ""
    if rank:
        peer_names = [p.name for p in rank.peers if not p.is_self][:4]
        peer_summary = (
            f"基于 {rank.report_type or '最新财报'} A 股同业对标：{stock.name} {rank_desc or '处于行业重点梯队'}；"
            f"公司 ROE 为 {f'{fundamental.roe:.1f}' if fundamental.roe is not None else '--'}%"
            f"（行业均值 {f'{rank.industry_avg_roe:.1f}' if rank.industry_avg_roe is not None else '--'}%），"
            f"销售净利率 {f'{fundamental.net_margin:.1f}' if fundamental.net_margin is not None else '--'}%"
            f"（行业均值 {f'{rank.industry_avg_net_margin:.1f}' if rank.industry_avg_net_margin is not None else '--'}%），"
            f"行业中值 PE(TTM) 约 {f'{rank.industry_median_pe:.1f}' if rank.industry_median_pe is not None else '--'} 倍。"
            + (f"核心 A 股可比同行包括：{'、'.join(peer_names)}。" if peer_names else "")
        )

    return BusinessDeepDive(
        overview=overview,
        flagship_products=flagship_products,
        core_businesses=core_list[:3],
        high_growth_businesses=growth_list[:2],
        industry_position_and_moat=(
            f"所属细分行业：{business_profile.sub_industry or stock.industry or '待补充'}。"
            + (f"核心竞争力要点：{business_profile.core_competitiveness[0].keyword}。" if business_profile.core_competitiveness else "")
            + "配置大模型 API Key 后将输出更深入的技术代际、国内外市场份额及跨国巨头对比分析。"
        ),
        peer_comparison_summary=peer_summary,
        upcoming_event_alerts=alerts[:5],
    )
