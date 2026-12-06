from __future__ import annotations

from typing import Any, Optional

from app.schemas.report import CapitalFlowDay, CapitalMetrics, KLineBar


def _sum_net(flows: list[CapitalFlowDay], n: int) -> Optional[float]:
    chunk = [f.main_net_inflow for f in flows[-n:] if f.main_net_inflow is not None]
    if not chunk:
        return None
    return round(sum(chunk), 2)


def compute_capital_metrics(
    kline_bars: list[KLineBar],
    capital_flow_rows: list[dict[str, Any]],
    margin_records: list[dict[str, Any]],
    dragon_tiger_records: list[dict[str, Any]],
) -> CapitalMetrics:
    flows: list[CapitalFlowDay] = []
    for r in capital_flow_rows:
        try:
            flows.append(CapitalFlowDay.model_validate(r))
        except Exception:
            continue
    flows.sort(key=lambda x: x.date)
    flows = flows[-20:]

    main_5d = _sum_net(flows, 5)
    main_10d = _sum_net(flows, 10)
    main_20d = _sum_net(flows, 20)

    pcts_5d = [f.main_net_inflow_pct for f in flows[-5:] if f.main_net_inflow_pct is not None]
    main_5d_pct_avg = round(sum(pcts_5d) / len(pcts_5d), 2) if pcts_5d else None

    turnovers = [b.turnover_rate for b in kline_bars if b.turnover_rate is not None]
    latest_turn = round(turnovers[-1], 2) if turnovers else None
    turn_5d = round(sum(turnovers[-5:]) / len(turnovers[-5:]), 2) if turnovers else None
    turn_20d = round(sum(turnovers[-20:]) / len(turnovers[-20:]), 2) if turnovers else None

    margin_balance: Optional[float] = None
    margin_change_5d_pct: Optional[float] = None
    if margin_records:
        # margin_records sorted descending by date
        latest_m = margin_records[0]
        margin_balance = latest_m.get("rz_balance_yi")
        if len(margin_records) >= 5:
            prev_m = margin_records[4].get("rz_balance_yi")
            if margin_balance is not None and prev_m not in (None, 0):
                margin_change_5d_pct = round(
                    (margin_balance - prev_m) / abs(prev_m) * 100.0, 2
                )

    signals: list[str] = []
    if main_5d is not None:
        if main_5d > 5000:
            signals.append(f"近5日主力大幅净流入({main_5d / 1e4:.2f}亿元)")
        elif main_5d > 0:
            signals.append(f"近5日主力小幅净流入({main_5d:.0f}万元)")
        elif main_5d < -5000:
            signals.append(f"近5日主力明显净流出({main_5d / 1e4:.2f}亿元)")
        else:
            signals.append(f"近5日主力小幅净流出({main_5d:.0f}万元)")

    if turn_5d is not None and turn_20d is not None and turn_20d > 0:
        ratio = turn_5d / turn_20d
        if ratio >= 1.5:
            signals.append(f"近期换手显著放大(5日均{turn_5d:.2f}% vs 20日均{turn_20d:.2f}%)")
        elif ratio <= 0.65:
            signals.append(f"近期交投缩量/筹码趋稳(5日均换手{turn_5d:.2f}%)")
    if latest_turn is not None and latest_turn >= 10.0:
        signals.append(f"高换手博弈特征(最新换手率{latest_turn:.2f}%)")

    if margin_change_5d_pct is not None:
        if margin_change_5d_pct >= 3.0:
            signals.append(f"近5日融资余额增加+{margin_change_5d_pct:.1f}%（杠杆资金加仓）")
        elif margin_change_5d_pct <= -3.0:
            signals.append(f"近5日融资余额减少{margin_change_5d_pct:.1f}%（杠杆资金去化）")

    lhb_count = len(dragon_tiger_records)
    if lhb_count > 0:
        signals.append(f"近30日登上龙虎榜{lhb_count}次（游资/机构博弈活跃）")

    return CapitalMetrics(
        main_net_5d=main_5d,
        main_net_10d=main_10d,
        main_net_20d=main_20d,
        main_net_5d_pct_avg=main_5d_pct_avg,
        latest_turnover=latest_turn,
        turnover_5d_avg=turn_5d,
        turnover_20d_avg=turn_20d,
        margin_balance=margin_balance,
        margin_balance_change_5d_pct=margin_change_5d_pct,
        dragon_tiger_count_30d=lhb_count,
        dragon_tiger_records=dragon_tiger_records[:5],
        capital_signals=signals[:6],
        daily_flows=flows,
    )
