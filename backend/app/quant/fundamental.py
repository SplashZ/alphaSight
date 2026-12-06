from __future__ import annotations

from typing import Any, Optional

from app.schemas.report import FinancialPeriod, FundamentalMetrics, QuoteSnapshot


def _percentile_rank(series: list[float], current: Optional[float]) -> Optional[float]:
    if current is None or not series:
        return None
    valid = [x for x in series if x is not None and x > 0]
    if len(valid) < 10 or current <= 0:
        return None
    below = sum(1 for x in valid if x <= current)
    return round(below / len(valid) * 100.0, 1)


def compute_fundamental_metrics(
    quote: QuoteSnapshot,
    financial_rows: list[dict[str, Any]],
    valuation_history: list[dict[str, Any]],
) -> FundamentalMetrics:
    periods: list[FinancialPeriod] = []
    for r in financial_rows:
        try:
            periods.append(FinancialPeriod.model_validate(r))
        except Exception:
            continue

    pe_ttm = quote.pe_ttm
    pb = quote.pb
    ps_ttm = None

    if valuation_history:
        last_val = valuation_history[-1]
        if pe_ttm is None:
            pe_ttm = last_val.get("pe_ttm")
        if pb is None:
            pb = last_val.get("pb")
        ps_ttm = last_val.get("ps_ttm")

    pe_series = [
        float(v["pe_ttm"])
        for v in valuation_history
        if v.get("pe_ttm") is not None and float(v["pe_ttm"]) > 0
    ]
    pb_series = [
        float(v["pb"])
        for v in valuation_history
        if v.get("pb") is not None and float(v["pb"]) > 0
    ]
    pe_pct = _percentile_rank(pe_series, pe_ttm)
    pb_pct = _percentile_rank(pb_series, pb)

    latest = periods[-1] if periods else None
    cash_flow_to_profit = None
    if (
        latest
        and latest.operating_cash_flow is not None
        and latest.net_profit is not None
        and abs(latest.net_profit) > 1e-4
    ):
        cash_flow_to_profit = round(latest.operating_cash_flow / latest.net_profit, 2)

    tags: list[str] = []
    if latest:
        if latest.roe is not None:
            if latest.roe >= 15:
                tags.append(f"高ROE({latest.roe:.1f}%)")
            elif latest.roe < 5:
                tags.append(f"ROE偏低({latest.roe:.1f}%)")
        if latest.revenue_yoy is not None:
            if latest.revenue_yoy >= 20:
                tags.append(f"营收高增(+{latest.revenue_yoy:.1f}%)")
            elif latest.revenue_yoy > 0:
                tags.append(f"营收正增长(+{latest.revenue_yoy:.1f}%)")
            elif latest.revenue_yoy <= -10:
                tags.append(f"营收下滑({latest.revenue_yoy:.1f}%)")
        if latest.net_profit_yoy is not None:
            if latest.net_profit_yoy >= 25:
                tags.append(f"净利高增(+{latest.net_profit_yoy:.1f}%)")
            elif latest.net_profit_yoy <= -20:
                tags.append(f"净利显著承压({latest.net_profit_yoy:.1f}%)")
        if latest.gross_margin is not None and latest.gross_margin >= 40:
            tags.append(f"高毛利率({latest.gross_margin:.1f}%)")
        if latest.debt_ratio is not None:
            if latest.debt_ratio >= 75:
                tags.append(f"资产负债率偏高({latest.debt_ratio:.1f}%)")
            elif latest.debt_ratio <= 40:
                tags.append(f"财务杠杆稳健({latest.debt_ratio:.1f}%)")
        if cash_flow_to_profit is not None:
            if cash_flow_to_profit >= 1.0 and (latest.net_profit or 0) > 0:
                tags.append("盈利现金流质量高")
            elif cash_flow_to_profit < 0 and (latest.net_profit or 0) > 0:
                tags.append("经营现金流为负需留意")

    if pe_pct is not None:
        if pe_pct <= 25:
            tags.append(f"PE处于近3年低位({pe_pct:.0f}%分位)")
        elif pe_pct >= 75:
            tags.append(f"PE处于近3年高位({pe_pct:.0f}%分位)")
    if pe_ttm is not None and pe_ttm < 0:
        tags.append("当前TTM亏损")

    return FundamentalMetrics(
        pe_ttm=round(pe_ttm, 2) if pe_ttm is not None else None,
        pb=round(pb, 2) if pb is not None else None,
        ps_ttm=round(ps_ttm, 2) if ps_ttm is not None else None,
        pe_percentile_3y=pe_pct,
        pb_percentile_3y=pb_pct,
        latest_period=latest.period if latest else "",
        revenue_latest=latest.revenue if latest else None,
        revenue_yoy=latest.revenue_yoy if latest else None,
        net_profit_latest=latest.net_profit if latest else None,
        net_profit_yoy=latest.net_profit_yoy if latest else None,
        roe=latest.roe if latest else None,
        gross_margin=latest.gross_margin if latest else None,
        net_margin=latest.net_margin if latest else None,
        debt_ratio=latest.debt_ratio if latest else None,
        operating_cash_flow=latest.operating_cash_flow if latest else None,
        cash_flow_to_profit=cash_flow_to_profit,
        eps=latest.eps if latest else None,
        bps=latest.bps if latest else None,
        quality_tags=tags[:6],
        periods=periods,
    )
