from __future__ import annotations

import math
from pathlib import Path

from app.db.database import init_db
from app.db.repository import StockRepository
from app.providers.ashare import normalize_ashare_code
from app.quant.capital import compute_capital_metrics
from app.quant.fundamental import compute_fundamental_metrics
from app.quant.technical import compute_technical_analysis
from app.schemas.report import (
    CapitalMetrics,
    DataCompleteness,
    FundamentalMetrics,
    InvestmentAdvice,
    KeyPriceLevels,
    QuoteSnapshot,
    StockAnalysisReport,
    StockIdentity,
    TechnicalMetrics,
)


def _make_synthetic_kline(n: int = 140) -> list[dict]:
    rows = []
    price = 100.0
    for i in range(n):
        # Smooth upward trend with oscillation
        delta = 0.25 + math.sin(i / 6.0) * 1.4
        open_p = price
        close_p = max(10.0, price + delta)
        high_p = max(open_p, close_p) + 1.2
        low_p = min(open_p, close_p) - 1.1
        rows.append(
            {
                "date": f"2026-{(i // 28) + 1:02d}-{(i % 28) + 1:02d}",
                "open": round(open_p, 2),
                "close": round(close_p, 2),
                "high": round(high_p, 2),
                "low": round(low_p, 2),
                "volume": 100000 + (i % 7) * 15000,
                "amount": 1.2e8,
                "turnover_rate": 1.8 + (i % 5) * 0.3,
            }
        )
        price = close_p
    return rows


def test_normalize_ashare_code() -> None:
    assert normalize_ashare_code("600519") == ("600519", "SH", "600519.SH")
    assert normalize_ashare_code("sz000001") == ("000001", "SZ", "000001.SZ")
    assert normalize_ashare_code("300750.SZ") == ("300750", "SZ", "300750.SZ")
    assert normalize_ashare_code("830799") == ("830799", "BJ", "830799.BJ")
    assert normalize_ashare_code("贵州茅台") is None


def test_technical_quant_computation() -> None:
    rows = _make_synthetic_kline(140)
    bars, metrics = compute_technical_analysis(rows)
    assert len(bars) == 140
    assert metrics.latest_close is not None
    assert metrics.ma5 is not None
    assert metrics.ma60 is not None
    assert metrics.ma120 is not None
    assert metrics.dif is not None and metrics.dea is not None
    assert metrics.rsi6 is not None and 0 <= metrics.rsi6 <= 100
    assert metrics.kdj_k is not None and metrics.kdj_d is not None
    assert metrics.atr14 is not None and metrics.atr14 > 0
    assert len(metrics.support_levels) >= 1
    assert len(metrics.resistance_levels) >= 1
    assert metrics.suggested_stop_loss is not None
    assert metrics.suggested_stop_loss < metrics.latest_close


def test_fundamental_and_capital_quant() -> None:
    quote = QuoteSnapshot(price=1500.0, pe_ttm=22.5, pb=7.2)
    fin_rows = [
        {
            "period": "2025-12-31",
            "revenue": 1500.0,
            "revenue_yoy": 16.5,
            "net_profit": 750.0,
            "net_profit_yoy": 18.2,
            "gross_margin": 91.2,
            "net_margin": 50.0,
            "roe": 32.5,
            "debt_ratio": 19.0,
            "operating_cash_flow": 820.0,
        }
    ]
    val_hist = [{"date": f"2025-01-{i:02d}", "pe_ttm": 18.0 + i * 0.5, "pb": 6.0 + i * 0.1} for i in range(1, 25)]
    f_metrics = compute_fundamental_metrics(quote, fin_rows, val_hist)
    assert f_metrics.pe_percentile_3y is not None
    assert f_metrics.cash_flow_to_profit is not None and f_metrics.cash_flow_to_profit > 1.0
    assert any("高ROE" in t for t in f_metrics.quality_tags)

    bars, _ = compute_technical_analysis(_make_synthetic_kline(40))
    flows = [
        {"date": f"2026-03-{i:02d}", "close": 100.0 + i, "change_pct": 1.2, "main_net_inflow": 1500.0, "main_net_inflow_pct": 5.5}
        for i in range(1, 15)
    ]
    c_metrics = compute_capital_metrics(bars, flows, [{"rz_balance_yi": 105.0}] * 4 + [{"rz_balance_yi": 100.0}], [])
    assert c_metrics.main_net_5d == 7500.0
    assert c_metrics.margin_balance_change_5d_pct == 5.0


def test_sqlite_repository_dictionary_and_cache(tmp_path: Path) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)
    repo = StockRepository(db_file)
    repo.upsert_stock_dictionary(
        [
            StockIdentity(
                symbol="600519",
                ts_code="600519.SH",
                name="贵州茅台",
                exchange="SH",
                industry="酿酒行业",
                pinyin="gzmt",
                latest_price=1500.0,
                change_pct=1.25,
            ),
            StockIdentity(
                symbol="300750",
                ts_code="300750.SZ",
                name="宁德时代",
                exchange="SZ",
                industry="电池",
                pinyin="ndsd",
                latest_price=240.0,
                change_pct=-0.8,
            ),
        ]
    )
    assert len(repo.search_stocks("gzmt")) == 1
    assert repo.search_stocks("茅台")[0].symbol == "600519"
    assert repo.search_stocks("300750")[0].name == "宁德时代"

    repo.set_cache("kline:600519", [{"close": 1500.0}], ttl_seconds=60)
    assert repo.get_cache("kline:600519") == [{"close": 1500.0}]
    repo.clear_symbol_cache("600519")
    assert repo.get_cache("kline:600519") is None

    # Saving two reports for the same stock should deduplicate by symbol and keep the latest
    stock = StockIdentity(symbol="688012", ts_code="688012.SH", name="中微公司", exchange="SH")
    for rid, ts, score in [("rep1", "2026-12-05 22:00:00", 60), ("rep2", "2026-12-05 22:10:00", 78)]:
        rep = StockAnalysisReport(
            report_id=rid,
            created_at=ts,
            stock=stock,
            quote=QuoteSnapshot(price=200.0),
            data_completeness=DataCompleteness(),
            technical=TechnicalMetrics(),
            fundamental=FundamentalMetrics(),
            capital=CapitalMetrics(),
            advice=InvestmentAdvice(
                overall_score=score,
                rating="逢低关注",
                one_line_verdict="ok",
                executive_summary="ok",
                cross_validation="ok",
                key_price_levels=KeyPriceLevels(current_price=200.0),
            ),
        )
        repo.save_report(rep)
    saved = repo.list_reports()
    assert len(saved) == 1
    assert saved[0].report_id == "rep2"
    assert saved[0].overall_score == 78
