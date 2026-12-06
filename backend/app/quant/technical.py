from __future__ import annotations

import math
from typing import Any, Optional

import numpy as np
import pandas as pd

from app.schemas.report import KLineBar, TechnicalMetrics


def _r(val: Any, digits: int = 2) -> Optional[float]:
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return round(f, digits)
    except (TypeError, ValueError):
        return None


def _compute_rsi(close: pd.Series, period: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.fillna(50.0)


def _compute_kdj(
    high: pd.Series, low: pd.Series, close: pd.Series, n: int = 9
) -> tuple[pd.Series, pd.Series, pd.Series]:
    low_n = low.rolling(window=n, min_periods=1).min()
    high_n = high.rolling(window=n, min_periods=1).max()
    denom = (high_n - low_n).replace(0, np.nan)
    rsv = ((close - low_n) / denom * 100.0).fillna(50.0)

    k_vals = np.zeros(len(rsv))
    d_vals = np.zeros(len(rsv))
    k_prev = 50.0
    d_prev = 50.0
    for i, rv in enumerate(rsv.to_numpy()):
        k_curr = (2.0 / 3.0) * k_prev + (1.0 / 3.0) * rv
        d_curr = (2.0 / 3.0) * d_prev + (1.0 / 3.0) * k_curr
        k_vals[i] = k_curr
        d_vals[i] = d_curr
        k_prev, d_prev = k_curr, d_curr

    k_s = pd.Series(k_vals, index=close.index)
    d_s = pd.Series(d_vals, index=close.index)
    j_s = 3.0 * k_s - 2.0 * d_s
    return k_s, d_s, j_s


def _cluster_levels(levels: list[float], tolerance_pct: float = 0.015) -> list[float]:
    if not levels:
        return []
    sorted_vals = sorted(levels)
    clusters: list[list[float]] = [[sorted_vals[0]]]
    for v in sorted_vals[1:]:
        if abs(v - clusters[-1][-1]) / max(clusters[-1][-1], 1e-6) <= tolerance_pct:
            clusters[-1].append(v)
        else:
            clusters.append([v])
    return [round(sum(c) / len(c), 2) for c in clusters]


def compute_technical_analysis(
    kline_rows: list[dict[str, Any]],
) -> tuple[list[KLineBar], TechnicalMetrics]:
    if not kline_rows:
        return [], TechnicalMetrics()

    df = pd.DataFrame(kline_rows).copy()
    df["date"] = df["date"].astype(str)
    df = df.drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)
    for col in ("open", "close", "high", "low", "volume", "amount"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if "turnover_rate" in df.columns:
        df["turnover_rate"] = pd.to_numeric(df["turnover_rate"], errors="coerce")
    else:
        df["turnover_rate"] = np.nan

    df = df.dropna(subset=["open", "close", "high", "low"]).reset_index(drop=True)
    if df.empty:
        return [], TechnicalMetrics()

    close = df["close"]
    high = df["high"]
    low = df["low"]

    # Moving Averages
    for w in (5, 10, 20, 60, 120):
        df[f"ma{w}"] = close.rolling(window=w, min_periods=w).mean()

    # MACD (12, 26, 9) - A-share convention MACD = 2 * (DIF - DEA)
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    df["dif"] = ema12 - ema26
    df["dea"] = df["dif"].ewm(span=9, adjust=False).mean()
    df["macd"] = 2.0 * (df["dif"] - df["dea"])

    # RSI (6, 12, 24)
    df["rsi6"] = _compute_rsi(close, 6)
    df["rsi12"] = _compute_rsi(close, 12)
    df["rsi24"] = _compute_rsi(close, 24)

    # KDJ (9, 3, 3)
    df["kdj_k"], df["kdj_d"], df["kdj_j"] = _compute_kdj(high, low, close, 9)

    # Bollinger Bands (20, 2)
    df["boll_mid"] = close.rolling(window=20, min_periods=20).mean()
    std20 = close.rolling(window=20, min_periods=20).std()
    df["boll_upper"] = df["boll_mid"] + 2.0 * std20
    df["boll_lower"] = df["boll_mid"] - 2.0 * std20

    # ATR (14)
    prev_close = close.shift(1)
    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr14_series = tr.rolling(window=14, min_periods=14).mean()

    # Build enriched KLineBar list (latest 180 bars for chart rendering)
    chart_df = df.tail(180)
    bars: list[KLineBar] = []
    for _, row in chart_df.iterrows():
        bars.append(
            KLineBar(
                date=str(row["date"]),
                open=round(float(row["open"]), 2),
                close=round(float(row["close"]), 2),
                high=round(float(row["high"]), 2),
                low=round(float(row["low"]), 2),
                volume=round(float(row["volume"] or 0.0), 2),
                amount=round(float(row["amount"] or 0.0), 2),
                turnover_rate=_r(row.get("turnover_rate"), 2),
                ma5=_r(row.get("ma5"), 2),
                ma10=_r(row.get("ma10"), 2),
                ma20=_r(row.get("ma20"), 2),
                ma60=_r(row.get("ma60"), 2),
                ma120=_r(row.get("ma120"), 2),
                dif=_r(row.get("dif"), 3),
                dea=_r(row.get("dea"), 3),
                macd=_r(row.get("macd"), 3),
                rsi6=_r(row.get("rsi6"), 1),
                rsi12=_r(row.get("rsi12"), 1),
                rsi24=_r(row.get("rsi24"), 1),
                kdj_k=_r(row.get("kdj_k"), 1),
                kdj_d=_r(row.get("kdj_d"), 1),
                kdj_j=_r(row.get("kdj_j"), 1),
                boll_upper=_r(row.get("boll_upper"), 2),
                boll_mid=_r(row.get("boll_mid"), 2),
                boll_lower=_r(row.get("boll_lower"), 2),
            )
        )

    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) >= 2 else latest
    latest_close = float(latest["close"])

    ma5 = _r(latest.get("ma5"))
    ma10 = _r(latest.get("ma10"))
    ma20 = _r(latest.get("ma20"))
    ma60 = _r(latest.get("ma60"))
    ma120 = _r(latest.get("ma120"))

    # MA alignment & trend state
    ma_alignment = "均线纠缠/震荡"
    trend_state = "横盘震荡"
    if all(v is not None for v in (ma5, ma10, ma20, ma60)):
        assert ma5 is not None and ma10 is not None and ma20 is not None and ma60 is not None
        if ma5 > ma10 > ma20 > ma60:
            ma_alignment = "标准多头排列"
            trend_state = "强势上升趋势"
        elif ma5 < ma10 < ma20 < ma60:
            ma_alignment = "标准空头排列"
            trend_state = "明显下跌趋势"
        elif latest_close > ma20 > ma60:
            ma_alignment = "中期多头结构"
            trend_state = "震荡上行"
        elif latest_close < ma20 < ma60:
            ma_alignment = "中期空头压制"
            trend_state = "震荡偏弱"
        elif latest_close > ma20:
            ma_alignment = "短期站上20日线"
            trend_state = "弱势反弹/企稳观察"
        else:
            ma_alignment = "受制于20日线下方"
            trend_state = "震荡回调"
    elif ma20 is not None:
        trend_state = "站上20日均线" if latest_close >= ma20 else "位于20日均线下方"

    # MACD Signal
    dif_v = _r(latest.get("dif"), 3)
    dea_v = _r(latest.get("dea"), 3)
    macd_v = _r(latest.get("macd"), 3)
    prev_dif = _r(prev.get("dif"), 3)
    prev_dea = _r(prev.get("dea"), 3)
    macd_signal = "中性"
    if dif_v is not None and dea_v is not None:
        if prev_dif is not None and prev_dea is not None:
            if prev_dif <= prev_dea and dif_v > dea_v:
                macd_signal = "刚形成MACD金叉（零轴上方）" if dif_v > 0 else "刚形成MACD低位金叉"
            elif prev_dif >= prev_dea and dif_v < dea_v:
                macd_signal = "刚形成MACD高位死叉" if dif_v > 0 else "刚形成MACD死叉"
            elif dif_v > dea_v and dif_v > 0:
                macd_signal = "多头红柱区间（零轴上方）"
            elif dif_v > dea_v:
                macd_signal = "红柱反弹（零轴下方）"
            elif dif_v < dea_v and dif_v < 0:
                macd_signal = "空头绿柱区间（零轴下方）"
            else:
                macd_signal = "高位回调绿柱"

    # RSI State
    rsi6 = _r(latest.get("rsi6"), 1)
    rsi12 = _r(latest.get("rsi12"), 1)
    rsi24 = _r(latest.get("rsi24"), 1)
    rsi_state = "中性区间"
    if rsi6 is not None:
        if rsi6 >= 80:
            rsi_state = "短期显著超买"
        elif rsi6 >= 65:
            rsi_state = "偏强多头区"
        elif rsi6 <= 20:
            rsi_state = "短期显著超卖"
        elif rsi6 <= 35:
            rsi_state = "偏弱承压区"

    # KDJ State
    kdj_k = _r(latest.get("kdj_k"), 1)
    kdj_d = _r(latest.get("kdj_d"), 1)
    kdj_j = _r(latest.get("kdj_j"), 1)
    prev_k = _r(prev.get("kdj_k"), 1)
    prev_d = _r(prev.get("kdj_d"), 1)
    kdj_state = "中性"
    if kdj_k is not None and kdj_d is not None and kdj_j is not None:
        if prev_k is not None and prev_d is not None and prev_k <= prev_d and kdj_k > kdj_d:
            kdj_state = "KDJ低位金叉" if kdj_k < 35 else "KDJ金叉"
        elif prev_k is not None and prev_d is not None and prev_k >= prev_d and kdj_k < kdj_d:
            kdj_state = "KDJ高位死叉" if kdj_k > 70 else "KDJ死叉"
        elif kdj_j > 95:
            kdj_state = "J值超买钝化"
        elif kdj_j < 10:
            kdj_state = "J值超卖区"
        elif kdj_k > kdj_d:
            kdj_state = "多头区间"
        else:
            kdj_state = "空头区间"

    # Bollinger position
    boll_upper = _r(latest.get("boll_upper"))
    boll_mid = _r(latest.get("boll_mid"))
    boll_lower = _r(latest.get("boll_lower"))
    boll_position = "布林带中轨附近"
    if boll_upper is not None and boll_mid is not None and boll_lower is not None:
        if latest_close >= boll_upper:
            boll_position = "突破布林带上轨（偏强/防回踩）"
        elif latest_close <= boll_lower:
            boll_position = "跌破布林带下轨（超跌观察）"
        elif latest_close > boll_mid:
            boll_position = "运行于中上轨强势区"
        else:
            boll_position = "运行于中下轨弱势区"

    # Volatility & Returns
    atr14 = _r(atr14_series.iloc[-1], 2) if len(atr14_series) > 0 else None
    ret_series = close.pct_change().dropna()
    volatility_20d_pct = (
        _r(ret_series.tail(20).std() * math.sqrt(252) * 100.0, 1)
        if len(ret_series) >= 10
        else None
    )

    def _ret(n: int) -> Optional[float]:
        if len(close) <= n:
            return None
        base = float(close.iloc[-1 - n])
        if base <= 0:
            return None
        return round((latest_close - base) / base * 100.0, 2)

    vol_5_avg = float(df["volume"].tail(6).iloc[:-1].mean()) if len(df) >= 6 else 0.0
    volume_ratio_5d = (
        round(float(latest["volume"]) / vol_5_avg, 2) if vol_5_avg > 0 else None
    )

    # Support & Resistance detection from recent 60-day pivots + MA20/60 + Bollinger
    recent = df.tail(65).reset_index(drop=True)
    pivot_lows: list[float] = []
    pivot_highs: list[float] = []
    if len(recent) >= 7:
        for i in range(2, len(recent) - 2):
            lo = float(recent.loc[i, "low"])
            hi = float(recent.loc[i, "high"])
            if lo <= min(
                float(recent.loc[i - 2, "low"]),
                float(recent.loc[i - 1, "low"]),
                float(recent.loc[i + 1, "low"]),
                float(recent.loc[i + 2, "low"]),
            ):
                pivot_lows.append(lo)
            if hi >= max(
                float(recent.loc[i - 2, "high"]),
                float(recent.loc[i - 1, "high"]),
                float(recent.loc[i + 1, "high"]),
                float(recent.loc[i + 2, "high"]),
            ):
                pivot_highs.append(hi)

    raw_supports = [p for p in pivot_lows if p < latest_close * 0.995]
    raw_resistances = [p for p in pivot_highs if p > latest_close * 1.005]
    for ref in (ma20, ma60, boll_lower):
        if ref is not None and ref < latest_close * 0.995:
            raw_supports.append(ref)
    for ref in (ma20, ma60, boll_upper):
        if ref is not None and ref > latest_close * 1.005:
            raw_resistances.append(ref)

    # Always guarantee fallback levels using recent 20d/60d low & high
    if not raw_supports:
        raw_supports.append(round(float(recent["low"].tail(20).min()), 2))
    if not raw_resistances:
        raw_resistances.append(round(float(recent["high"].tail(20).max()), 2))

    support_levels = sorted(
        _cluster_levels(raw_supports), reverse=True
    )[:3]  # nearest support first
    resistance_levels = sorted(
        _cluster_levels(raw_resistances)
    )[:3]  # nearest resistance first

    primary_support = support_levels[0] if support_levels else round(latest_close * 0.94, 2)
    primary_resistance = (
        resistance_levels[0] if resistance_levels else round(latest_close * 1.06, 2)
    )

    if atr14 is not None and atr14 > 0:
        stop_by_atr = round(latest_close - 2.0 * atr14, 2)
        stop_by_sup = round(primary_support * 0.975, 2)
        suggested_stop_loss = round(min(stop_by_atr, stop_by_sup), 2)
    else:
        suggested_stop_loss = round(primary_support * 0.97, 2)
    suggested_stop_loss = max(0.01, suggested_stop_loss)

    # Patterns summary
    patterns: list[str] = []
    if ma_alignment in ("标准多头排列", "标准空头排列"):
        patterns.append(ma_alignment)
    if "金叉" in macd_signal or "死叉" in macd_signal:
        patterns.append(macd_signal)
    if "金叉" in kdj_state or "死叉" in kdj_state:
        patterns.append(kdj_state)
    day_chg = (latest_close - float(prev["close"])) / max(float(prev["close"]), 1e-6) * 100.0
    if volume_ratio_5d is not None:
        if volume_ratio_5d >= 1.5 and day_chg > 1.0:
            patterns.append(f"放量上涨（量比{volume_ratio_5d}）")
        elif volume_ratio_5d >= 1.5 and day_chg < -1.0:
            patterns.append(f"放量下跌（量比{volume_ratio_5d}）")
        elif volume_ratio_5d <= 0.7 and day_chg < 0:
            patterns.append(f"缩量回调（量比{volume_ratio_5d}）")
    if len(df) >= 21:
        prev20_high = float(df["high"].iloc[-21:-1].max())
        prev20_low = float(df["low"].iloc[-21:-1].min())
        if latest_close > prev20_high:
            patterns.append("收盘创近20日新高")
        elif latest_close < prev20_low:
            patterns.append("收盘创近20日新低")

    metrics = TechnicalMetrics(
        latest_close=round(latest_close, 2),
        trend_state=trend_state,
        ma_alignment=ma_alignment,
        ma5=ma5,
        ma10=ma10,
        ma20=ma20,
        ma60=ma60,
        ma120=ma120,
        dif=dif_v,
        dea=dea_v,
        macd_hist=macd_v,
        macd_signal=macd_signal,
        rsi6=rsi6,
        rsi12=rsi12,
        rsi24=rsi24,
        rsi_state=rsi_state,
        kdj_k=kdj_k,
        kdj_d=kdj_d,
        kdj_j=kdj_j,
        kdj_state=kdj_state,
        boll_upper=boll_upper,
        boll_mid=boll_mid,
        boll_lower=boll_lower,
        boll_position=boll_position,
        atr14=atr14,
        volatility_20d_pct=volatility_20d_pct,
        volume_ratio_5d=volume_ratio_5d,
        return_5d_pct=_ret(5),
        return_20d_pct=_ret(20),
        return_60d_pct=_ret(60),
        return_120d_pct=_ret(120),
        support_levels=support_levels,
        resistance_levels=resistance_levels,
        primary_support=primary_support,
        primary_resistance=primary_resistance,
        suggested_stop_loss=suggested_stop_loss,
        patterns=patterns,
    )
    return bars, metrics
