from __future__ import annotations

import asyncio
import datetime as dt
import logging
import re
import threading
import time
from typing import Any, Optional

import akshare as ak
import httpx
import pandas as pd
from pypinyin import Style, lazy_pinyin

from app.config import env_settings
from app.db.repository import StockRepository
from app.providers.base import BaseMarketProvider, RawMarketBundle
from app.providers.search import search_web_news
from app.schemas.report import (
    BusinessProfile,
    CompetitivenessPoint,
    DataCompleteness,
    IndustryRankSummary,
    NewsItem,
    PeerBenchmark,
    QuoteSnapshot,
    ResearchReportItem,
    RevenueSegment,
    StockIdentity,
)

logger = logging.getLogger(__name__)

_BAOSTOCK_LOCK = threading.Lock()
_HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Referer": "https://quote.eastmoney.com/",
}

# Seed blue-chip list used only if live dictionary fetch fails completely
_SEED_STOCKS = [
    ("600519", "贵州茅台", "酿酒行业"),
    ("000001", "平安银行", "银行"),
    ("300750", "宁德时代", "电池"),
    ("002594", "比亚迪", "汽车整车"),
    ("601318", "中国平安", "保险"),
    ("600036", "招商银行", "银行"),
    ("000858", "五粮液", "酿酒行业"),
    ("000333", "美的集团", "家电行业"),
    ("600900", "长江电力", "电力行业"),
    ("601899", "紫金矿业", "贵金属"),
    ("600276", "恒瑞医药", "化学制药"),
    ("300059", "东方财富", "证券"),
    ("601138", "工业富联", "消费电子"),
    ("002475", "立讯精密", "消费电子"),
    ("688981", "中芯国际", "半导体"),
    ("600030", "中信证券", "证券"),
    ("601857", "中国石油", "石油行业"),
    ("600941", "中国移动", "通信服务"),
    ("002415", "海康威视", "计算机设备"),
    ("688111", "金山办公", "软件开发"),
]


def _safe_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        if pd.isna(val):
            return None
        return float(val)
    s = str(val).strip().replace(",", "").replace("%", "")
    if not s or s in ("-", "--", "nan", "NaN", "None", "False", "True"):
        return None
    # Handle Chinese units like 12.3亿 / 456万
    multiplier = 1.0
    if s.endswith("亿"):
        multiplier = 1e8
        s = s[:-1]
    elif s.endswith("万"):
        multiplier = 1e4
        s = s[:-1]
    try:
        return float(s) * multiplier
    except ValueError:
        return None


def _to_yi(val: Any) -> Optional[float]:
    """Convert raw RMB or Chinese-unit string to 亿元 (1e8 RMB)."""
    if val is None:
        return None
    if isinstance(val, str):
        s = val.strip().replace(",", "")
        if not s or s in ("-", "--", "nan", "None", "False"):
            return None
        if s.endswith("亿"):
            v = _safe_float(s[:-1])
            return round(v, 4) if v is not None else None
        if s.endswith("万"):
            v = _safe_float(s[:-1])
            return round(v / 1e4, 4) if v is not None else None
    v = _safe_float(val)
    if v is None:
        return None
    return round(v / 1e8, 4) if abs(v) > 1e5 else round(v, 4)


def _pinyin_initials(name: str) -> str:
    try:
        parts = lazy_pinyin(name, style=Style.FIRST_LETTER)
        return "".join(p.lower() for p in parts if p.isalnum())
    except Exception:
        return ""


def normalize_ashare_code(raw: str) -> Optional[tuple[str, str, str]]:
    """Return (symbol6, exchange, ts_code) if raw looks like an A-share code."""
    cleaned = raw.strip().upper()
    cleaned = re.sub(r"^(SH|SZ|BJ)", "", cleaned)
    cleaned = re.sub(r"\.(SH|SZ|BJ)$", "", cleaned)
    if not re.fullmatch(r"\d{6}", cleaned):
        return None
    if cleaned.startswith(("6", "900")):
        ex = "SH"
    elif cleaned.startswith(("0", "2", "3")):
        ex = "SZ"
    elif cleaned.startswith(("4", "8", "92")):
        ex = "BJ"
    else:
        ex = "SH"
    return cleaned, ex, f"{cleaned}.{ex}"


def _market_prefixes(symbol: str, exchange: str) -> tuple[str, str, str]:
    """Return (em_secid, sina_prefix_code, em_market_str)."""
    if exchange == "SH":
        return f"1.{symbol}", f"sh{symbol}", "sh"
    if exchange == "BJ":
        return f"0.{symbol}", f"bj{symbol}", "bj"
    return f"0.{symbol}", f"sz{symbol}", "sz"


class AShareProvider(BaseMarketProvider):
    market_code = "CN_A"

    def __init__(self, repo: StockRepository) -> None:
        self.repo = repo
        self._dict_lock = asyncio.Lock()

    # ------------------------------------------------------------------
    # Dictionary & Search
    # ------------------------------------------------------------------
    async def refresh_dictionary(self, force: bool = False) -> int:
        async with self._dict_lock:
            count, last_ts = self.repo.get_dictionary_stats()
            age = time.time() - last_ts
            if not force and count >= 1000 and age < env_settings.cache_dict_ttl_seconds:
                return count

            items: list[StockIdentity] = []
            # Source 1: Fast async EastMoney paginated clist (~2s for 5,300+ A-shares)
            try:
                items = await asyncio.wait_for(self._fetch_dict_eastmoney_http(), timeout=15.0)
            except Exception as exc:
                logger.warning("EastMoney HTTP dictionary fetch failed: %s", exc)

            # Source 2: Fast AKShare spot fallback
            if len(items) < 500:
                try:
                    items = await asyncio.wait_for(
                        asyncio.to_thread(self._fetch_dict_akshare), timeout=20.0
                    )
                except Exception as exc:
                    logger.warning("AKShare dictionary fetch failed: %s", exc)

            if not items and count == 0:
                logger.warning("Falling back to seed A-share dictionary")
                for sym, name, ind in _SEED_STOCKS:
                    norm = normalize_ashare_code(sym)
                    if norm:
                        s, ex, ts = norm
                        items.append(
                            StockIdentity(
                                symbol=s,
                                ts_code=ts,
                                name=name,
                                market="CN_A",
                                exchange=ex,
                                industry=ind,
                                pinyin=_pinyin_initials(name),
                            )
                        )

            if items:
                return self.repo.upsert_stock_dictionary(items)
            return count

    async def _fetch_dict_eastmoney_http(self) -> list[StockIdentity]:
        """Fetch all A-share stocks via EastMoney clist API concurrently (~1-2s)."""
        url = "https://push2.eastmoney.com/api/qt/clist/get"
        base_params = {
            "po": "1",
            "np": "1",
            "fltt": "2",
            "invt": "2",
            "fid": "f12",
            "fs": "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23,m:0+t:81+s:2048",
            "fields": "f2,f3,f12,f14,f100",
        }
        async with httpx.AsyncClient(timeout=8.0, headers=_HTTP_HEADERS) as client:
            first_resp = await client.get(url, params={**base_params, "pn": "1", "pz": "100"})
            first_resp.raise_for_status()
            first_data = first_resp.json().get("data") or {}
            total = int(first_data.get("total") or 0)
            first_diff = first_data.get("diff") or []
            if not first_diff:
                return []

            page_size = len(first_diff)
            total_pages = min(80, (total + page_size - 1) // max(page_size, 1))

            sem = asyncio.Semaphore(8)

            async def _fetch_page(pn: int) -> list[dict[str, Any]]:
                async with sem:
                    try:
                        r = await client.get(
                            url, params={**base_params, "pn": str(pn), "pz": str(page_size)}
                        )
                        r.raise_for_status()
                        return (r.json().get("data") or {}).get("diff") or []
                    except Exception:
                        return []

            rest_pages = await asyncio.gather(
                *[_fetch_page(pn) for pn in range(2, total_pages + 1)]
            )

        all_rows = list(first_diff)
        for chunk in rest_pages:
            all_rows.extend(chunk)

        items: list[StockIdentity] = []
        seen: set[str] = set()
        for row in all_rows:
            code = str(row.get("f12") or "").strip()
            name = str(row.get("f14") or "").strip()
            norm = normalize_ashare_code(code)
            if not norm or not name or norm[0] in seen:
                continue
            s, ex, ts = norm
            seen.add(s)
            items.append(
                StockIdentity(
                    symbol=s,
                    ts_code=ts,
                    name=name,
                    market="CN_A",
                    exchange=ex,
                    industry=str(row.get("f100") or "").strip(),
                    pinyin=_pinyin_initials(name),
                    latest_price=_safe_float(row.get("f2")),
                    change_pct=_safe_float(row.get("f3")),
                )
            )
        return items

    def _fetch_dict_akshare(self) -> list[StockIdentity]:
        items: list[StockIdentity] = []
        # Fallback: EastMoney spot table via AKShare
        df = ak.stock_zh_a_spot_em()
        if df is not None and not df.empty:
            for _, row in df.iterrows():
                code = str(row.get("代码", "")).strip()
                name = str(row.get("名称", "")).strip()
                norm = normalize_ashare_code(code)
                if not norm or not name:
                    continue
                s, ex, ts = norm
                items.append(
                    StockIdentity(
                        symbol=s,
                        ts_code=ts,
                        name=name,
                        market="CN_A",
                        exchange=ex,
                        pinyin=_pinyin_initials(name),
                        latest_price=_safe_float(row.get("最新价")),
                        change_pct=_safe_float(row.get("涨跌幅")),
                    )
                )
        return items

    async def search(self, query: str, limit: int = 15) -> list[StockIdentity]:
        q = query.strip()
        if not q:
            return []
        count, _ = self.repo.get_dictionary_stats()
        if count == 0:
            await self.refresh_dictionary()

        # Support composite inputs like "600519 贵州茅台"
        code_match = re.search(r"(?<!\d)(\d{6})(?!\d)", q)
        effective_q = code_match.group(1) if code_match else q

        results = self.repo.search_stocks(effective_q, limit=limit)
        if not results:
            norm = normalize_ashare_code(effective_q)
            if norm:
                probed = await self._probe_single_stock(*norm)
                if probed:
                    self.repo.upsert_stock_dictionary([probed])
                    return [probed]
        return results

    async def resolve(self, query: str) -> Optional[StockIdentity]:
        q = query.strip()
        if not q:
            return None

        # 1. Exact or embedded 6-digit code check (handles "600519 贵州茅台" / "600519.SH")
        code_match = re.search(r"(?<!\d)(\d{6})(?!\d)", q)
        norm = normalize_ashare_code(code_match.group(1) if code_match else q)
        if norm:
            sym, ex, ts = norm
            found = self.repo.get_stock_by_symbol(sym)
            if found:
                return found
            probed = await self._probe_single_stock(sym, ex, ts)
            if probed:
                self.repo.upsert_stock_dictionary([probed])
                return probed
            return StockIdentity(symbol=sym, ts_code=ts, name=sym, exchange=ex)

        # 2. Ensure dictionary exists and search by name / pinyin
        count, _ = self.repo.get_dictionary_stats()
        if count < 100:
            await self.refresh_dictionary()
        matches = self.repo.search_stocks(q, limit=5)
        if not matches and " " in q:
            matches = self.repo.search_stocks(q.split()[0], limit=5)
        if matches:
            for m in matches:
                if m.name == q or m.symbol == q or m.ts_code.upper() == q.upper():
                    return m
            return matches[0]
        return None

    async def _probe_single_stock(
        self, symbol: str, exchange: str, ts_code: str
    ) -> Optional[StockIdentity]:
        quote, extra = await self._fetch_quote_tencent(symbol, exchange)
        name = extra.get("name") or ""
        industry = extra.get("industry") or ""
        if not name:
            em_q, em_extra = await self._fetch_quote_eastmoney(symbol, exchange)
            name = em_extra.get("name") or ""
            industry = em_extra.get("industry") or industry
            if quote.price is None:
                quote = em_q
        if not name:
            return None
        return StockIdentity(
            symbol=symbol,
            ts_code=ts_code,
            name=name,
            market="CN_A",
            exchange=exchange,
            industry=industry,
            pinyin=_pinyin_initials(name),
            latest_price=quote.price,
            change_pct=quote.change_pct,
        )

    # ------------------------------------------------------------------
    # Full Multi-Source Bundle Fetch
    # ------------------------------------------------------------------
    async def fetch_bundle(
        self,
        stock: StockIdentity,
        force_refresh: bool = False,
        search_provider: str = "none",
        search_api_key: str = "",
    ) -> RawMarketBundle:
        if force_refresh:
            self.repo.clear_symbol_cache(stock.symbol)

        tasks = {
            "quote": self._get_quote(stock, force_refresh),
            "kline": self._get_kline(stock, force_refresh),
            "financials": self._get_financials(stock, force_refresh),
            "valuation": self._get_valuation_history(stock, force_refresh),
            "capital": self._get_capital_flow(stock, force_refresh),
            "margin": self._get_margin_records(stock, force_refresh),
            "dragon_tiger": self._get_dragon_tiger(stock, force_refresh),
            "business": self._get_business_profile(stock, force_refresh),
            "news": self._get_news_and_announcements(
                stock, force_refresh, search_provider, search_api_key
            ),
        }

        keys = list(tasks.keys())
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        resolved: dict[str, Any] = {}
        for k, res in zip(keys, results):
            if isinstance(res, Exception):
                logger.warning("Module %s failed for %s: %s", k, stock.symbol, res)
                resolved[k] = None
            else:
                resolved[k] = res

        quote_data, stock_meta = resolved["quote"] or (QuoteSnapshot(), {})
        if stock_meta.get("name") and (not stock.name or stock.name == stock.symbol):
            stock.name = stock_meta["name"]
            stock.pinyin = _pinyin_initials(stock.name)
        if stock_meta.get("industry"):
            stock.industry = stock_meta["industry"]

        kline_rows: list[dict[str, Any]] = resolved["kline"] or []
        financial_periods: list[dict[str, Any]] = resolved["financials"] or []
        valuation_history: list[dict[str, Any]] = resolved["valuation"] or []
        capital_flows: list[dict[str, Any]] = resolved["capital"] or []
        margin_records: list[dict[str, Any]] = resolved["margin"] or []
        dragon_tiger_records: list[dict[str, Any]] = resolved["dragon_tiger"] or []
        business_profile: BusinessProfile = resolved["business"] or BusinessProfile()
        news_items: list[NewsItem] = resolved["news"] or []

        if not stock.industry and business_profile.sub_industry:
            stock.industry = business_profile.sub_industry.split("-")[-1]

        # Backfill quote from latest K-line bar if live quote missed price
        if quote_data.price is None and kline_rows:
            last = kline_rows[-1]
            prev = kline_rows[-2] if len(kline_rows) >= 2 else last
            close_p = float(last["close"])
            prev_c = float(prev["close"])
            chg = round(close_p - prev_c, 4)
            chg_pct = round((chg / prev_c) * 100, 2) if prev_c else 0.0
            quote_data = QuoteSnapshot(
                price=close_p,
                open=float(last["open"]),
                high=float(last["high"]),
                low=float(last["low"]),
                prev_close=prev_c,
                change_amount=chg,
                change_pct=chg_pct,
                volume=float(last.get("volume", 0)),
                amount=float(last.get("amount", 0)),
                turnover_rate=_safe_float(last.get("turnover_rate")),
                trade_date=str(last["date"]),
                source="kline_fallback",
            )

        # Backfill 52w high/low from K-line if missing
        if kline_rows:
            recent_250 = kline_rows[-250:]
            if quote_data.high_52w is None:
                quote_data.high_52w = round(max(float(r["high"]) for r in recent_250), 2)
            if quote_data.low_52w is None:
                quote_data.low_52w = round(min(float(r["low"]) for r in recent_250), 2)

        # Update dictionary with latest industry/price
        stock.latest_price = quote_data.price
        stock.change_pct = quote_data.change_pct
        self.repo.upsert_stock_dictionary([stock])

        # Compute completeness report
        completeness = self._evaluate_completeness(
            quote_data,
            kline_rows,
            financial_periods,
            valuation_history,
            capital_flows,
            margin_records,
            news_items,
        )

        return RawMarketBundle(
            stock=stock,
            quote=quote_data,
            kline_rows=kline_rows,
            financial_periods=financial_periods,
            valuation_history=valuation_history,
            capital_flows=capital_flows,
            margin_records=margin_records,
            dragon_tiger_records=dragon_tiger_records,
            business_profile=business_profile,
            news_items=news_items,
            completeness=completeness,
        )

    def _evaluate_completeness(
        self,
        quote: QuoteSnapshot,
        kline: list[dict[str, Any]],
        financials: list[dict[str, Any]],
        valuation: list[dict[str, Any]],
        capital: list[dict[str, Any]],
        margin: list[dict[str, Any]],
        news: list[NewsItem],
    ) -> DataCompleteness:
        weights = [
            ("实时/最新行情", quote.price is not None, 20, ""),
            ("历史日K线", len(kline) >= 20, 25, "历史K线数据不足20个交易日"),
            ("财务报表指标", len(financials) >= 1, 20, "暂未获取到财务报告数据（可能为次新股或接口限流）"),
            ("主力资金流向", len(capital) >= 3, 15, "主力资金流向数据暂缺"),
            ("个股新闻与公告", len(news) >= 1, 12, "近期新闻与公告暂缺"),
            ("历史估值分位", len(valuation) >= 20, 4, "历史PE/PB分位暂缺（非核心阻塞项）"),
            ("融资融券数据", len(margin) >= 1, 4, "非两融标的或两融数据暂缺"),
        ]
        score = 0
        available: list[str] = []
        missing: list[str] = []
        notes: list[str] = []
        for label, ok, w, miss_note in weights:
            if ok:
                score += w
                available.append(label)
            else:
                missing.append(label)
                if miss_note:
                    notes.append(miss_note)
        return DataCompleteness(
            score=min(100, score),
            available_modules=available,
            missing_modules=missing,
            notes=notes,
        )

    # ------------------------------------------------------------------
    # 1. Quote Snapshot (Tencent + EastMoney + AKShare info)
    # ------------------------------------------------------------------
    async def _get_quote(
        self, stock: StockIdentity, force_refresh: bool
    ) -> tuple[QuoteSnapshot, dict[str, Any]]:
        cache_key = f"quote:{stock.symbol}"
        if not force_refresh:
            cached = self.repo.get_cache(cache_key)
            if cached:
                return QuoteSnapshot.model_validate(cached["quote"]), cached.get("meta", {})

        # Query Tencent & EastMoney concurrently for best coverage (industry + PE/PB + cap)
        em_task = self._fetch_quote_eastmoney(stock.symbol, stock.exchange)
        tx_task = self._fetch_quote_tencent(stock.symbol, stock.exchange)
        (em_q, em_meta), (tx_q, tx_meta) = await asyncio.gather(em_task, tx_task)

        # Merge: prefer EastMoney where present, fill gaps with Tencent
        merged_dict = em_q.model_dump()
        tx_dict = tx_q.model_dump()
        for k, v in tx_dict.items():
            if merged_dict.get(k) in (None, "") and v not in (None, ""):
                merged_dict[k] = v

        quote = QuoteSnapshot.model_validate(merged_dict)
        if quote.source == "":
            quote.source = tx_q.source or em_q.source
        meta = {
            "name": em_meta.get("name") or tx_meta.get("name") or stock.name,
            "industry": em_meta.get("industry") or stock.industry or "",
        }

        if quote.price is not None:
            self.repo.set_cache(
                cache_key,
                {"quote": quote.model_dump(), "meta": meta},
                env_settings.cache_quote_ttl_seconds,
            )
            return quote, meta

        stale = self.repo.get_cache(cache_key, allow_stale=True)
        if stale:
            return QuoteSnapshot.model_validate(stale["quote"]), stale.get("meta", {})
        return quote, meta

    async def _fetch_quote_eastmoney(
        self, symbol: str, exchange: str
    ) -> tuple[QuoteSnapshot, dict[str, Any]]:
        secid, _, _ = _market_prefixes(symbol, exchange)
        url = "https://push2.eastmoney.com/api/qt/stock/get"
        params = {
            "secid": secid,
            "fltt": "2",
            "invt": "2",
            "fields": (
                "f43,f44,f45,f46,f47,f48,f50,f57,f58,f60,"
                "f116,f117,f127,f162,f167,f168,f169,f170,f171"
            ),
        }
        try:
            async with httpx.AsyncClient(timeout=8.0, headers=_HTTP_HEADERS) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                payload = resp.json()
            d = payload.get("data")
            if not isinstance(d, dict):
                return QuoteSnapshot(), {}
            price = _safe_float(d.get("f43"))
            total_cap = _safe_float(d.get("f116"))
            float_cap = _safe_float(d.get("f117"))
            quote = QuoteSnapshot(
                price=price,
                high=_safe_float(d.get("f44")),
                low=_safe_float(d.get("f45")),
                open=_safe_float(d.get("f46")),
                volume=_safe_float(d.get("f47")),
                amount=_safe_float(d.get("f48")),
                volume_ratio=_safe_float(d.get("f50")),
                prev_close=_safe_float(d.get("f60")),
                total_market_cap=round(total_cap / 1e8, 2) if total_cap else None,
                float_market_cap=round(float_cap / 1e8, 2) if float_cap else None,
                pe_ttm=_safe_float(d.get("f162")),
                pb=_safe_float(d.get("f167")),
                turnover_rate=_safe_float(d.get("f168")),
                change_amount=_safe_float(d.get("f169")),
                change_pct=_safe_float(d.get("f170")),
                amplitude=_safe_float(d.get("f171")),
                trade_date=dt.date.today().isoformat(),
                source="eastmoney",
            )
            meta = {
                "name": str(d.get("f58") or "").strip(),
                "industry": str(d.get("f127") or "").strip(),
            }
            return quote, meta
        except Exception as exc:
            logger.debug("EastMoney quote fetch failed for %s: %s", symbol, exc)
            return QuoteSnapshot(), {}

    async def _fetch_quote_tencent(
        self, symbol: str, exchange: str
    ) -> tuple[QuoteSnapshot, dict[str, Any]]:
        _, sina_code, _ = _market_prefixes(symbol, exchange)
        url = f"https://qt.gtimg.cn/q={sina_code}"
        try:
            async with httpx.AsyncClient(timeout=8.0, headers=_HTTP_HEADERS) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                text = resp.content.decode("gbk", errors="ignore")
            m = re.search(r'"([^"]+)"', text)
            if not m:
                return QuoteSnapshot(), {}
            parts = m.group(1).split("~")
            if len(parts) < 47:
                return QuoteSnapshot(), {}

            def idx(i: int) -> Optional[float]:
                return _safe_float(parts[i]) if i < len(parts) else None

            raw_dt = parts[30] if len(parts) > 30 else ""
            trade_date = (
                f"{raw_dt[:4]}-{raw_dt[4:6]}-{raw_dt[6:8]}"
                if len(raw_dt) >= 8 and raw_dt[:8].isdigit()
                else dt.date.today().isoformat()
            )
            amount_wan = idx(37)
            quote = QuoteSnapshot(
                price=idx(3),
                prev_close=idx(4),
                open=idx(5),
                volume=idx(6),
                change_amount=idx(31),
                change_pct=idx(32),
                high=idx(33),
                low=idx(34),
                amount=round(amount_wan * 1e4, 2) if amount_wan is not None else None,
                turnover_rate=idx(38),
                pe_ttm=idx(39),
                amplitude=idx(43),
                float_market_cap=idx(44),
                total_market_cap=idx(45),
                pb=idx(46),
                volume_ratio=idx(49),
                trade_date=trade_date,
                source="tencent",
            )
            meta = {"name": parts[1].strip()}
            return quote, meta
        except Exception as exc:
            logger.debug("Tencent quote fetch failed for %s: %s", symbol, exc)
            return QuoteSnapshot(), {}

    # ------------------------------------------------------------------
    # 2. Historical Daily K-Line (EastMoney HTTP / AKShare / Sina / Baostock)
    # ------------------------------------------------------------------
    async def _get_kline(self, stock: StockIdentity, force_refresh: bool) -> list[dict[str, Any]]:
        cache_key = f"kline:{stock.symbol}"
        if not force_refresh:
            cached = self.repo.get_cache(cache_key)
            if cached:
                return cached

        end_date = dt.date.today()
        start_date = end_date - dt.timedelta(days=420)
        start_str = start_date.strftime("%Y%m%d")
        end_str = end_date.strftime("%Y%m%d")

        rows: list[dict[str, Any]] = []

        # Source 1: AKShare stock_zh_a_hist
        try:
            rows = await asyncio.wait_for(
                asyncio.to_thread(self._fetch_kline_ak_em, stock.symbol, start_str, end_str),
                timeout=14.0,
            )
        except Exception as exc:
            logger.info("AKShare EM kline failed for %s: %s", stock.symbol, exc)

        # Source 2: Direct EastMoney kline HTTP
        if not rows:
            try:
                rows = await self._fetch_kline_eastmoney_http(
                    stock.symbol, stock.exchange, start_str, end_str
                )
            except Exception as exc:
                logger.info("Direct EM kline failed for %s: %s", stock.symbol, exc)

        # Source 3: AKShare Sina daily
        if not rows:
            try:
                _, sina_code, _ = _market_prefixes(stock.symbol, stock.exchange)
                rows = await asyncio.wait_for(
                    asyncio.to_thread(self._fetch_kline_ak_sina, sina_code, start_str, end_str),
                    timeout=14.0,
                )
            except Exception as exc:
                logger.info("AKShare Sina kline failed for %s: %s", stock.symbol, exc)

        # Source 4: Baostock fallback
        if not rows:
            try:
                rows = await asyncio.wait_for(
                    asyncio.to_thread(
                        self._fetch_kline_baostock,
                        stock.symbol,
                        stock.exchange,
                        start_date.isoformat(),
                        end_date.isoformat(),
                    ),
                    timeout=18.0,
                )
            except Exception as exc:
                logger.info("Baostock kline failed for %s: %s", stock.symbol, exc)

        if rows:
            self.repo.set_cache(cache_key, rows, env_settings.cache_quote_ttl_seconds)
            return rows

        return self.repo.get_cache(cache_key, allow_stale=True) or []

    def _fetch_kline_ak_em(
        self, symbol: str, start_str: str, end_str: str
    ) -> list[dict[str, Any]]:
        df = ak.stock_zh_a_hist(
            symbol=symbol,
            period="daily",
            start_date=start_str,
            end_date=end_str,
            adjust="qfq",
        )
        if df is None or df.empty:
            return []
        rows: list[dict[str, Any]] = []
        for _, r in df.iterrows():
            rows.append(
                {
                    "date": str(r["日期"])[:10],
                    "open": float(r["开盘"]),
                    "close": float(r["收盘"]),
                    "high": float(r["最高"]),
                    "low": float(r["最低"]),
                    "volume": float(r.get("成交量", 0) or 0),
                    "amount": float(r.get("成交额", 0) or 0),
                    "turnover_rate": _safe_float(r.get("换手率")),
                }
            )
        return rows

    async def _fetch_kline_eastmoney_http(
        self, symbol: str, exchange: str, start_str: str, end_str: str
    ) -> list[dict[str, Any]]:
        secid, _, _ = _market_prefixes(symbol, exchange)
        url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        params = {
            "secid": secid,
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "klt": "101",
            "fqt": "1",
            "beg": start_str,
            "end": end_str,
        }
        async with httpx.AsyncClient(timeout=10.0, headers=_HTTP_HEADERS) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
        klines = (data.get("data") or {}).get("klines") or []
        rows: list[dict[str, Any]] = []
        for item in klines:
            p = item.split(",")
            if len(p) < 7:
                continue
            rows.append(
                {
                    "date": p[0],
                    "open": float(p[1]),
                    "close": float(p[2]),
                    "high": float(p[3]),
                    "low": float(p[4]),
                    "volume": float(p[5]),
                    "amount": float(p[6]),
                    "turnover_rate": _safe_float(p[10]) if len(p) > 10 else None,
                }
            )
        return rows

    def _fetch_kline_ak_sina(
        self, sina_code: str, start_str: str, end_str: str
    ) -> list[dict[str, Any]]:
        df = ak.stock_zh_a_daily(
            symbol=sina_code, start_date=start_str, end_date=end_str, adjust="qfq"
        )
        if df is None or df.empty:
            return []
        rows: list[dict[str, Any]] = []
        for _, r in df.iterrows():
            turnover = _safe_float(r.get("turnover"))
            rows.append(
                {
                    "date": str(r["date"])[:10],
                    "open": float(r["open"]),
                    "close": float(r["close"]),
                    "high": float(r["high"]),
                    "low": float(r["low"]),
                    "volume": float(r.get("volume", 0) or 0),
                    "amount": float(r.get("amount", 0) or 0),
                    "turnover_rate": round(turnover * 100, 2) if turnover is not None else None,
                }
            )
        return rows

    def _fetch_kline_baostock(
        self, symbol: str, exchange: str, start_iso: str, end_iso: str
    ) -> list[dict[str, Any]]:
        import baostock as bs

        bs_code = f"{exchange.lower()}.{symbol}"
        with _BAOSTOCK_LOCK:
            lg = bs.login()
            if lg.error_code != "0":
                return []
            try:
                rs = bs.query_history_k_data_plus(
                    bs_code,
                    "date,open,high,low,close,volume,amount,turn",
                    start_date=start_iso,
                    end_date=end_iso,
                    frequency="d",
                    adjustflag="2",
                )
                rows: list[dict[str, Any]] = []
                while rs.error_code == "0" and rs.next():
                    r = rs.get_row_data()
                    if len(r) < 8 or not r[4]:
                        continue
                    rows.append(
                        {
                            "date": r[0],
                            "open": float(r[1]),
                            "high": float(r[2]),
                            "low": float(r[3]),
                            "close": float(r[4]),
                            "volume": _safe_float(r[5]) or 0.0,
                            "amount": _safe_float(r[6]) or 0.0,
                            "turnover_rate": _safe_float(r[7]),
                        }
                    )
                return rows
            finally:
                bs.logout()

    # ------------------------------------------------------------------
    # 3. Fundamental Financials & Valuation History
    # ------------------------------------------------------------------
    async def _get_financials(
        self, stock: StockIdentity, force_refresh: bool
    ) -> list[dict[str, Any]]:
        cache_key = f"financials:{stock.symbol}"
        if not force_refresh:
            cached = self.repo.get_cache(cache_key)
            if cached:
                return cached

        periods: list[dict[str, Any]] = []
        try:
            periods = await asyncio.wait_for(
                asyncio.to_thread(self._fetch_financials_sina, stock.symbol), timeout=16.0
            )
        except Exception as exc:
            logger.info("Sina financial abstract failed for %s: %s", stock.symbol, exc)

        if not periods:
            try:
                periods = await asyncio.wait_for(
                    asyncio.to_thread(self._fetch_financials_ths, stock.symbol), timeout=16.0
                )
            except Exception as exc:
                logger.info("THS financial abstract failed for %s: %s", stock.symbol, exc)

        if periods:
            self.repo.set_cache(cache_key, periods, env_settings.cache_fundamental_ttl_seconds)
            return periods
        return self.repo.get_cache(cache_key, allow_stale=True) or []

    def _fetch_financials_sina(self, symbol: str) -> list[dict[str, Any]]:
        df = ak.stock_financial_abstract(symbol=symbol)
        if df is None or df.empty or "指标" not in df.columns:
            return []

        date_cols = [c for c in df.columns if re.fullmatch(r"\d{8}", str(c))]
        date_cols = sorted(date_cols, reverse=True)[:12]
        if not date_cols:
            return []

        df_idx = df.set_index("指标")

        def lookup(col: str, candidates: list[str]) -> Any:
            for name in candidates:
                if name in df_idx.index:
                    val = df_idx.loc[name, col]
                    if isinstance(val, pd.Series):
                        val = val.iloc[0]
                    if val is not None and not pd.isna(val):
                        return val
            return None

        raw_map: dict[str, dict[str, Any]] = {}
        for col in date_cols:
            period_label = f"{col[:4]}-{col[4:6]}-{col[6:]}"
            rev = _to_yi(lookup(col, ["营业总收入", "营业收入"]))
            net_p = _to_yi(lookup(col, ["归母净利润", "净利润"]))
            deduct_p = _to_yi(lookup(col, ["扣非净利润", "扣除非经常性损益后的净利润"]))
            ocf = _to_yi(lookup(col, ["经营现金流量净额", "经营活动产生的现金流量净额"]))
            raw_map[col] = {
                "period": period_label,
                "revenue": rev,
                "revenue_yoy": _safe_float(lookup(col, ["营业总收入同比增长率", "营业收入同比增长率"])),
                "net_profit": net_p,
                "net_profit_yoy": _safe_float(lookup(col, ["归母净利润同比增长率", "净利润同比增长率"])),
                "deduct_net_profit": deduct_p,
                "gross_margin": _safe_float(lookup(col, ["毛利率", "销售毛利率"])),
                "net_margin": _safe_float(lookup(col, ["销售净利率", "净利率"])),
                "roe": _safe_float(lookup(col, ["净资产收益率(ROE)", "净资产收益率", "加权净资产收益率"])),
                "debt_ratio": _safe_float(lookup(col, ["资产负债率"])),
                "operating_cash_flow": ocf,
                "eps": _safe_float(lookup(col, ["基本每股收益"])),
                "bps": _safe_float(lookup(col, ["每股净资产"])),
            }

        # Fill YoY growth from same quarter prior year if missing
        for col, item in raw_map.items():
            prev_col = f"{int(col[:4]) - 1}{col[4:]}"
            prev = raw_map.get(prev_col)
            if prev:
                if (
                    item["revenue_yoy"] is None
                    and item["revenue"] is not None
                    and prev["revenue"] not in (None, 0)
                ):
                    item["revenue_yoy"] = round(
                        (item["revenue"] - prev["revenue"]) / abs(prev["revenue"]) * 100, 2
                    )
                if (
                    item["net_profit_yoy"] is None
                    and item["net_profit"] is not None
                    and prev["net_profit"] not in (None, 0)
                ):
                    item["net_profit_yoy"] = round(
                        (item["net_profit"] - prev["net_profit"]) / abs(prev["net_profit"]) * 100,
                        2,
                    )

        # Keep latest 8 periods in chronological order (oldest -> newest)
        ordered = [raw_map[c] for c in sorted(date_cols[:8])]
        return ordered

    def _fetch_financials_ths(self, symbol: str) -> list[dict[str, Any]]:
        df = ak.stock_financial_abstract_ths(symbol=symbol, indicator="按报告期")
        if df is None or df.empty:
            return []
        df = df.sort_values(by="报告期", ascending=True).tail(8)
        periods: list[dict[str, Any]] = []
        for _, r in df.iterrows():
            periods.append(
                {
                    "period": str(r.get("报告期", "")),
                    "revenue": _to_yi(r.get("营业总收入")),
                    "revenue_yoy": _safe_float(r.get("营业总收入同比增长率")),
                    "net_profit": _to_yi(r.get("净利润")),
                    "net_profit_yoy": _safe_float(r.get("净利润同比增长率")),
                    "deduct_net_profit": _to_yi(r.get("扣非净利润")),
                    "gross_margin": _safe_float(r.get("销售毛利率")),
                    "net_margin": _safe_float(r.get("销售净利率")),
                    "roe": _safe_float(r.get("净资产收益率")),
                    "debt_ratio": _safe_float(r.get("资产负债率")),
                    "operating_cash_flow": None,
                    "eps": _safe_float(r.get("基本每股收益")),
                    "bps": _safe_float(r.get("每股净资产")),
                }
            )
        return periods

    async def _get_valuation_history(
        self, stock: StockIdentity, force_refresh: bool
    ) -> list[dict[str, Any]]:
        cache_key = f"valuation:{stock.symbol}"
        if not force_refresh:
            cached = self.repo.get_cache(cache_key)
            if cached is not None:
                return cached

        rows: list[dict[str, Any]] = []
        try:
            rows = await asyncio.wait_for(
                asyncio.to_thread(self._fetch_valuation_em, stock.symbol), timeout=12.0
            )
        except Exception as exc:
            logger.debug("Valuation history fetch failed for %s: %s", stock.symbol, exc)

        if rows:
            self.repo.set_cache(cache_key, rows, env_settings.cache_fundamental_ttl_seconds)
            return rows
        return self.repo.get_cache(cache_key, allow_stale=True) or []

    def _fetch_valuation_em(self, symbol: str) -> list[dict[str, Any]]:
        df = ak.stock_value_em(symbol=symbol)
        if df is None or df.empty:
            return []
        df = df.tail(750)  # ~3 years
        rows: list[dict[str, Any]] = []
        for _, r in df.iterrows():
            rows.append(
                {
                    "date": str(r.get("数据日期", ""))[:10],
                    "pe_ttm": _safe_float(r.get("PE(TTM)")),
                    "pb": _safe_float(r.get("市净率")),
                    "ps_ttm": _safe_float(r.get("市销率")),
                }
            )
        return rows

    # ------------------------------------------------------------------
    # 4. Capital Flow, Margin Trading & Dragon-Tiger List
    # ------------------------------------------------------------------
    async def _get_capital_flow(
        self, stock: StockIdentity, force_refresh: bool
    ) -> list[dict[str, Any]]:
        cache_key = f"capital:{stock.symbol}"
        if not force_refresh:
            cached = self.repo.get_cache(cache_key)
            if cached:
                return cached

        _, _, em_market = _market_prefixes(stock.symbol, stock.exchange)
        rows: list[dict[str, Any]] = []
        # Source 1: Fast direct EastMoney single-stock capital flow HTTP API
        try:
            rows = await self._fetch_capital_eastmoney_http(stock.symbol, stock.exchange)
        except Exception as exc:
            logger.info("Direct EM capital flow failed for %s: %s", stock.symbol, exc)

        # Source 2: AKShare fallback
        if not rows:
            try:
                rows = await asyncio.wait_for(
                    asyncio.to_thread(self._fetch_capital_ak, stock.symbol, em_market), timeout=12.0
                )
            except Exception as exc:
                logger.info("AKShare capital flow fetch failed for %s: %s", stock.symbol, exc)

        if rows:
            self.repo.set_cache(cache_key, rows, env_settings.cache_quote_ttl_seconds)
            return rows
        return self.repo.get_cache(cache_key, allow_stale=True) or []

    async def _fetch_capital_eastmoney_http(
        self, symbol: str, exchange: str
    ) -> list[dict[str, Any]]:
        secid, _, _ = _market_prefixes(symbol, exchange)
        url = "https://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
        params = {
            "lmt": "30",
            "klt": "101",
            "secid": secid,
            "fields1": "f1,f2,f3,f7",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65",
        }
        async with httpx.AsyncClient(timeout=8.0, headers=_HTTP_HEADERS) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
        klines = (data.get("data") or {}).get("klines") or []
        rows: list[dict[str, Any]] = []
        for item in klines:
            p = item.split(",")
            if len(p) < 13:
                continue

            def to_wan(s: str) -> Optional[float]:
                v = _safe_float(s)
                return round(v / 1e4, 2) if v is not None else None

            rows.append(
                {
                    "date": p[0][:10],
                    "main_net_inflow": to_wan(p[1]),
                    "small_net": to_wan(p[2]),
                    "medium_net": to_wan(p[3]),
                    "large_net": to_wan(p[4]),
                    "super_large_net": to_wan(p[5]),
                    "main_net_inflow_pct": _safe_float(p[6]),
                    "close": _safe_float(p[11]),
                    "change_pct": _safe_float(p[12]),
                }
            )
        return rows

    def _fetch_capital_ak(self, symbol: str, market: str) -> list[dict[str, Any]]:
        df = ak.stock_individual_fund_flow(stock=symbol, market=market)
        if df is None or df.empty:
            return []
        df = df.tail(30)
        rows: list[dict[str, Any]] = []
        for _, r in df.iterrows():
            def to_wan(v: Any) -> Optional[float]:
                f = _safe_float(v)
                return round(f / 1e4, 2) if f is not None else None

            rows.append(
                {
                    "date": str(r.get("日期", ""))[:10],
                    "close": _safe_float(r.get("收盘价")),
                    "change_pct": _safe_float(r.get("涨跌幅")),
                    "main_net_inflow": to_wan(r.get("主力净流入-净额")),
                    "main_net_inflow_pct": _safe_float(r.get("主力净流入-净占比")),
                    "super_large_net": to_wan(r.get("超大单净流入-净额")),
                    "large_net": to_wan(r.get("大单净流入-净额")),
                    "medium_net": to_wan(r.get("中单净流入-净额")),
                    "small_net": to_wan(r.get("小单净流入-净额")),
                }
            )
        return rows

    async def _get_margin_records(
        self, stock: StockIdentity, force_refresh: bool
    ) -> list[dict[str, Any]]:
        cache_key = f"margin:{stock.symbol}"
        if not force_refresh:
            cached = self.repo.get_cache(cache_key)
            if cached is not None:
                return cached

        url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
        params = {
            "reportName": "RPTA_WEB_RZRQ_GGMX",
            "columns": "DATE,SCODE,RZYE,RZMRE,RQYE,RZRQYE",
            "filter": f'(SCODE="{stock.symbol}")',
            "sortColumns": "DATE",
            "sortTypes": "-1",
            "pageNumber": "1",
            "pageSize": "10",
        }
        rows: list[dict[str, Any]] = []
        try:
            async with httpx.AsyncClient(timeout=8.0, headers=_HTTP_HEADERS) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
            items = (data.get("result") or {}).get("data") or []
            for it in items:
                rows.append(
                    {
                        "date": str(it.get("DATE", ""))[:10],
                        "rz_balance_yi": _to_yi(it.get("RZYE")),
                        "rz_buy_yi": _to_yi(it.get("RZMRE")),
                        "rq_balance_yi": _to_yi(it.get("RQYE")),
                        "total_margin_yi": _to_yi(it.get("RZRQYE")),
                    }
                )
        except Exception as exc:
            logger.debug("Margin fetch failed for %s: %s", stock.symbol, exc)

        self.repo.set_cache(cache_key, rows, env_settings.cache_news_ttl_seconds)
        return rows

    async def _get_dragon_tiger(
        self, stock: StockIdentity, force_refresh: bool
    ) -> list[dict[str, Any]]:
        cache_key = f"lhb:{stock.symbol}"
        if not force_refresh:
            cached = self.repo.get_cache(cache_key)
            if cached is not None:
                return cached

        since = (dt.date.today() - dt.timedelta(days=30)).isoformat()
        url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
        params = {
            "reportName": "RPT_DAILYBILLBOARD_DETAILSNEW",
            "columns": "TRADE_DATE,SECURITY_CODE,EXPLANATION,BILLBOARD_NET_AMT,CHANGE_RATE,TURNOVERRATE",
            "filter": f'(SECURITY_CODE="{stock.symbol}")(TRADE_DATE>=\'{since}\')',
            "sortColumns": "TRADE_DATE",
            "sortTypes": "-1",
            "pageNumber": "1",
            "pageSize": "10",
        }
        rows: list[dict[str, Any]] = []
        try:
            async with httpx.AsyncClient(timeout=8.0, headers=_HTTP_HEADERS) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
            items = (data.get("result") or {}).get("data") or []
            for it in items:
                net_amt = _safe_float(it.get("BILLBOARD_NET_AMT"))
                rows.append(
                    {
                        "date": str(it.get("TRADE_DATE", ""))[:10],
                        "reason": str(it.get("EXPLANATION") or ""),
                        "net_buy_wan": round(net_amt / 1e4, 2) if net_amt is not None else None,
                        "change_pct": _safe_float(it.get("CHANGE_RATE")),
                        "turnover_rate": _safe_float(it.get("TURNOVERRATE")),
                    }
                )
        except Exception as exc:
            logger.debug("Dragon-tiger fetch failed for %s: %s", stock.symbol, exc)

        self.repo.set_cache(cache_key, rows, env_settings.cache_news_ttl_seconds)
        return rows

    # ------------------------------------------------------------------
    # 4.5 Business Profile, Core Competitiveness, Peers & Research (F10)
    # ------------------------------------------------------------------
    async def _get_business_profile(
        self, stock: StockIdentity, force_refresh: bool
    ) -> BusinessProfile:
        cache_key = f"business_v2:{stock.symbol}"
        if not force_refresh:
            cached = self.repo.get_cache(cache_key)
            if cached:
                return BusinessProfile.model_validate(cached)

        f10_code = f"{stock.exchange}{stock.symbol}"
        f10_headers = {
            **_HTTP_HEADERS,
            "Referer": "https://emweb.securities.eastmoney.com/",
        }
        report_headers = {
            **_HTTP_HEADERS,
            "Referer": "https://data.eastmoney.com/",
        }
        ba_data: dict[str, Any] = {}
        cs_data: dict[str, Any] = {}
        cc_data: dict[str, Any] = {}
        ind_data: dict[str, Any] = {}
        rep_data: dict[str, Any] = {}

        today = dt.date.today()
        begin_str = (today - dt.timedelta(days=450)).isoformat()
        end_str = today.isoformat()

        try:
            async with httpx.AsyncClient(timeout=10.0, headers=f10_headers) as client:
                r_ba, r_cs, r_cc, r_ind, r_rep = await asyncio.gather(
                    client.get(
                        "https://emweb.securities.eastmoney.com/PC_HSF10/BusinessAnalysis/PageAjax",
                        params={"code": f10_code},
                    ),
                    client.get(
                        "https://emweb.securities.eastmoney.com/PC_HSF10/CompanySurvey/PageAjax",
                        params={"code": f10_code},
                    ),
                    client.get(
                        "https://emweb.securities.eastmoney.com/PC_HSF10/CoreConception/PageAjax",
                        params={"code": f10_code},
                    ),
                    client.get(
                        "https://emweb.securities.eastmoney.com/PC_HSF10/IndustryAnalysis/PageAjax",
                        params={"code": f10_code},
                    ),
                    client.get(
                        "https://reportapi.eastmoney.com/report/list",
                        params={
                            "pageNo": "1",
                            "pageSize": "10",
                            "code": stock.symbol,
                            "qType": "0",
                            "beginTime": begin_str,
                            "endTime": end_str,
                        },
                        headers=report_headers,
                    ),
                    return_exceptions=True,
                )
                if not isinstance(r_ba, Exception) and r_ba.status_code == 200:
                    ba_data = r_ba.json() or {}
                if not isinstance(r_cs, Exception) and r_cs.status_code == 200:
                    cs_data = r_cs.json() or {}
                if not isinstance(r_cc, Exception) and r_cc.status_code == 200:
                    cc_data = r_cc.json() or {}
                if not isinstance(r_ind, Exception) and r_ind.status_code == 200:
                    ind_data = r_ind.json() or {}
                if not isinstance(r_rep, Exception) and r_rep.status_code == 200:
                    rep_data = r_rep.json() or {}
        except Exception as exc:
            logger.debug("EastMoney F10 fetch failed for %s: %s", stock.symbol, exc)

        jbzl_raw = cs_data.get("jbzl")
        jbzl = (
            jbzl_raw[0]
            if isinstance(jbzl_raw, list) and jbzl_raw
            else (jbzl_raw if isinstance(jbzl_raw, dict) else {})
        )
        zyfw_list = ba_data.get("zyfw") or []
        jyps_list = ba_data.get("jyps") or []
        zygcfx_list = ba_data.get("zygcfx") or []

        sub_industry = str(jbzl.get("EM2016") or "").strip()
        company_intro = re.sub(r"\s+", " ", str(jbzl.get("ORG_PROFILE") or "")).strip()[:1000]
        main_scope = re.sub(
            r"\s+",
            " ",
            str(
                (zyfw_list[0].get("BUSINESS_SCOPE") if zyfw_list else "")
                or jbzl.get("BUSINESS_SCOPE")
                or jbzl.get("MAIN_BUSINESS")
                or ""
            ),
        ).strip()[:1100]

        review_period = ""
        review_text = ""
        if jyps_list and isinstance(jyps_list[0], dict):
            review_period = str(jyps_list[0].get("REPORT_DATE") or "")[:10]
            review_text = re.sub(
                r"\s+", " ", str(jyps_list[0].get("BUSINESS_REVIEW") or "")
            ).strip()[:2800]

        rev_period, rev_segments = self._parse_revenue_segments(zygcfx_list, preferred_types=("2", "1"))
        _, region_segments = self._parse_revenue_segments(zygcfx_list, preferred_types=("3",))
        competitiveness = self._parse_core_competitiveness(cc_data.get("hxtc") or [])
        industry_rank = self._parse_industry_analysis(stock.symbol, ind_data)
        research_reports = self._parse_research_reports(rep_data.get("data") or [])

        profile = BusinessProfile(
            sub_industry=sub_industry,
            company_intro=company_intro,
            main_business_scope=main_scope,
            management_review_period=review_period,
            management_review=review_text,
            revenue_segments_period=rev_period,
            revenue_segments=rev_segments,
            region_segments=region_segments,
            core_competitiveness=competitiveness,
            industry_rank=industry_rank,
            research_reports=research_reports,
        )

        if profile.company_intro or profile.revenue_segments or profile.management_review:
            self.repo.set_cache(
                cache_key,
                profile.model_dump(),
                env_settings.cache_fundamental_ttl_seconds,
            )
            return profile

        stale = self.repo.get_cache(cache_key, allow_stale=True)
        if stale:
            return BusinessProfile.model_validate(stale)
        return profile

    def _parse_core_competitiveness(
        self, hxtc_list: list[dict[str, Any]]
    ) -> list[CompetitivenessPoint]:
        priority_cats = ("主营业务", "行业背景", "核心竞争力", "产品研发", "技术优势", "科研投入")
        points: list[CompetitivenessPoint] = []
        for item in hxtc_list:
            cat = str(item.get("KEY_CLASSIF") or "").strip()
            kw = str(item.get("KEYWORD") or "").strip()
            content = re.sub(r"\s+", " ", str(item.get("MAINPOINT_CONTENT") or "")).strip()
            if not content or cat == "经营范围":
                continue
            if cat in priority_cats or len(points) < 8:
                points.append(
                    CompetitivenessPoint(
                        category=cat or "核心要点",
                        keyword=kw[:100],
                        content=content[:420],
                    )
                )
        # Prioritize core competitiveness & business items
        points.sort(
            key=lambda p: priority_cats.index(p.category) if p.category in priority_cats else 99
        )
        return points[:8]

    def _parse_industry_analysis(
        self, symbol: str, ind_data: dict[str, Any]
    ) -> Optional[IndustryRankSummary]:
        if not ind_data:
            return None

        gsgm = ind_data.get("gsgm") or []
        self_rank_row = next(
            (r for r in gsgm if str(r.get("CORRE_SECURITY_CODE") or "") == symbol),
            gsgm[0] if gsgm else {},
        )

        # Peer valuation & DuPont metrics map keyed by stock code
        peer_map: dict[str, dict[str, Any]] = {}
        industry_avg_roe = None
        industry_avg_net_margin = None
        industry_median_pe = None

        for r in ind_data.get("dbfxbj") or []:
            code = str(r.get("CORRE_SECURITY_CODE") or "").strip()
            name = str(r.get("CORRE_SECURITY_NAME") or "").strip()
            if name == "行业平均" or code == "行业平均":
                industry_avg_roe = _safe_float(r.get("ROEPJ_L1") or r.get("ROE_AVG"))
                industry_avg_net_margin = _safe_float(r.get("XSJLL_L1") or r.get("XSJLL_AVG"))
                continue
            if not code or not re.fullmatch(r"\d{6}", code):
                continue
            entry = peer_map.setdefault(code, {"code": code, "name": name})
            entry["roe"] = _safe_float(r.get("ROEPJ_L1") or r.get("ROE_AVG"))
            entry["net_margin"] = _safe_float(r.get("XSJLL_L1") or r.get("XSJLL_AVG"))

        for r in ind_data.get("gzbj") or []:
            code = str(r.get("CORRE_SECURITY_CODE") or "").strip()
            name = str(r.get("CORRE_SECURITY_NAME") or "").strip()
            if name == "行业中值" or code == "行业中值":
                industry_median_pe = _safe_float(r.get("PE_TTM") or r.get("PE"))
                continue
            if not code or not re.fullmatch(r"\d{6}", code):
                continue
            entry = peer_map.setdefault(code, {"code": code, "name": name})
            entry["pe_ttm"] = _safe_float(r.get("PE_TTM") or r.get("PE"))
            entry["pb"] = _safe_float(r.get("PB_MRQ") or r.get("PB"))

        for r in ind_data.get("gsgm_zsz") or gsgm:
            code = str(r.get("CORRE_SECURITY_CODE") or "").strip()
            name = str(r.get("CORRE_SECURITY_NAME") or "").strip()
            if not code or not re.fullmatch(r"\d{6}", code):
                continue
            entry = peer_map.setdefault(code, {"code": code, "name": name})
            entry["total_cap_yi"] = _to_yi(r.get("TOTAL_CAP"))
            entry["revenue_yi"] = _to_yi(r.get("TOTAL_OPERATEINCOME"))
            entry["net_profit_yi"] = _to_yi(r.get("NETPROFIT"))

        peers: list[PeerBenchmark] = []
        for code, p in peer_map.items():
            peers.append(
                PeerBenchmark(
                    code=code,
                    name=p.get("name") or code,
                    total_cap_yi=round(p["total_cap_yi"], 1) if p.get("total_cap_yi") is not None else None,
                    revenue_yi=round(p["revenue_yi"], 2) if p.get("revenue_yi") is not None else None,
                    net_profit_yi=round(p["net_profit_yi"], 2) if p.get("net_profit_yi") is not None else None,
                    pe_ttm=round(p["pe_ttm"], 1) if p.get("pe_ttm") is not None else None,
                    pb=round(p["pb"], 2) if p.get("pb") is not None else None,
                    roe=round(p["roe"], 1) if p.get("roe") is not None else None,
                    net_margin=round(p["net_margin"], 1) if p.get("net_margin") is not None else None,
                    is_self=(code == symbol),
                )
            )
        peers.sort(key=lambda x: (not x.is_self, -(x.total_cap_yi or 0.0)))

        def _int_or_none(v: Any) -> Optional[int]:
            f = _safe_float(v)
            return int(f) if f is not None else None

        return IndustryRankSummary(
            report_type=str(self_rank_row.get("REPORT_TYPE") or ""),
            total_cap_rank=_int_or_none(self_rank_row.get("TOTAL_CAP_RANK")),
            revenue_rank=_int_or_none(self_rank_row.get("TOTAL_OPERATEINCOME_RANK")),
            net_profit_rank=_int_or_none(self_rank_row.get("NETPROFIT_RANK")),
            industry_avg_roe=round(industry_avg_roe, 1) if industry_avg_roe is not None else None,
            industry_avg_net_margin=(
                round(industry_avg_net_margin, 1) if industry_avg_net_margin is not None else None
            ),
            industry_median_pe=round(industry_median_pe, 1) if industry_median_pe is not None else None,
            peers=peers[:6],
        )

    def _parse_research_reports(
        self, rep_list: list[dict[str, Any]]
    ) -> list[ResearchReportItem]:
        items: list[ResearchReportItem] = []
        for r in rep_list[:8]:
            title = str(r.get("title") or "").strip()
            if not title:
                continue
            items.append(
                ResearchReportItem(
                    title=title,
                    org_name=str(r.get("orgSName") or "").strip(),
                    publish_date=str(r.get("publishDate") or "")[:10],
                    rating_name=str(r.get("emRatingName") or r.get("sRatingName") or "").strip(),
                )
            )
        return items

    def _parse_revenue_segments(
        self,
        zygcfx_list: list[dict[str, Any]],
        preferred_types: tuple[str, ...],
    ) -> tuple[str, list[RevenueSegment]]:
        if not zygcfx_list:
            return "", []

        type_labels = {"1": "行业", "2": "产品", "3": "地区"}
        chosen_type = None
        dates_by_type: dict[str, list[str]] = {}
        for row in zygcfx_list:
            t = str(row.get("MAINOP_TYPE") or "")
            d = str(row.get("REPORT_DATE") or "")[:10]
            if t in preferred_types and d:
                dates_by_type.setdefault(t, []).append(d)

        for t in preferred_types:
            if dates_by_type.get(t):
                chosen_type = t
                break
        if not chosen_type:
            return "", []

        all_dates = sorted(set(dates_by_type[chosen_type]), reverse=True)
        # Prefer the most recent reporting period that has >=2 granular segments
        # (avoids monolithic 100% summary rows like "半导体设备相关产品 100%" when prior quarter has real product split)
        latest_date = all_dates[0]
        for candidate_date in all_dates[:4]:
            cand_rows = [
                r
                for r in zygcfx_list
                if str(r.get("MAINOP_TYPE") or "") == chosen_type
                and str(r.get("REPORT_DATE") or "")[:10] == candidate_date
            ]
            if len(cand_rows) >= 2:
                latest_date = candidate_date
                break

        # Match same reporting period prior year for accurate per-segment YoY growth
        prior_year_date = f"{int(latest_date[:4]) - 1}{latest_date[4:]}"

        latest_rows = [
            r
            for r in zygcfx_list
            if str(r.get("MAINOP_TYPE") or "") == chosen_type
            and str(r.get("REPORT_DATE") or "")[:10] == latest_date
        ]
        prior_map: dict[str, float] = {}
        for r in zygcfx_list:
            if (
                str(r.get("MAINOP_TYPE") or "") == chosen_type
                and str(r.get("REPORT_DATE") or "")[:10] == prior_year_date
            ):
                nm = str(r.get("ITEM_NAME") or "").strip()
                inc = _safe_float(r.get("MAIN_BUSINESS_INCOME"))
                if nm and inc is not None:
                    prior_map[nm] = inc

        segments: list[RevenueSegment] = []
        for r in latest_rows:
            name = str(r.get("ITEM_NAME") or "").strip()
            if not name:
                continue
            inc_raw = _safe_float(r.get("MAIN_BUSINESS_INCOME"))
            ratio_raw = _safe_float(r.get("MBI_RATIO"))
            gm_raw = _safe_float(r.get("GROSS_RPOFIT_RATIO"))

            yoy: Optional[float] = None
            prev_inc = prior_map.get(name)
            if inc_raw is not None and prev_inc is not None and abs(prev_inc) > 1e-4:
                yoy = round((inc_raw - prev_inc) / abs(prev_inc) * 100.0, 1)

            segments.append(
                RevenueSegment(
                    period=latest_date,
                    category=type_labels[chosen_type],  # type: ignore[arg-type]
                    name=name,
                    revenue_yi=round(inc_raw / 1e8, 2) if inc_raw is not None else None,
                    revenue_ratio_pct=round(ratio_raw * 100.0, 1) if ratio_raw is not None else None,
                    gross_margin_pct=round(gm_raw * 100.0, 1) if gm_raw is not None else None,
                    yoy_growth_pct=yoy,
                )
            )

        segments.sort(key=lambda x: x.revenue_ratio_pct or 0.0, reverse=True)
        return latest_date, segments[:10]

    # ------------------------------------------------------------------
    # 5. News, Announcements & Optional Web Search
    # ------------------------------------------------------------------
    async def _get_news_and_announcements(
        self,
        stock: StockIdentity,
        force_refresh: bool,
        search_provider: str,
        search_api_key: str,
    ) -> list[NewsItem]:
        cache_key = f"news:{stock.symbol}:{search_provider}"
        if not force_refresh:
            cached = self.repo.get_cache(cache_key)
            if cached:
                return [NewsItem.model_validate(x) for x in cached]

        em_news_task = asyncio.wait_for(
            asyncio.to_thread(self._fetch_news_ak, stock.symbol), timeout=12.0
        )
        ann_task = self._fetch_announcements_em(stock.symbol)
        web_task = search_web_news(
            stock.name or stock.symbol,
            stock.symbol,
            provider=search_provider if search_provider in ("none", "tavily", "bocha") else "none",  # type: ignore[arg-type]
            api_key=search_api_key,
        )

        res = await asyncio.gather(em_news_task, ann_task, web_task, return_exceptions=True)
        combined: list[NewsItem] = []
        seen_titles: set[str] = set()
        for chunk in res:
            if isinstance(chunk, Exception) or not chunk:
                continue
            for item in chunk:
                key = item.title.strip()
                if key and key not in seen_titles:
                    seen_titles.add(key)
                    combined.append(item)

        combined.sort(key=lambda x: x.published_at, reverse=True)
        combined = combined[:20]

        if combined:
            self.repo.set_cache(
                cache_key,
                [x.model_dump() for x in combined],
                env_settings.cache_news_ttl_seconds,
            )
            return combined

        stale = self.repo.get_cache(cache_key, allow_stale=True)
        if stale:
            return [NewsItem.model_validate(x) for x in stale]
        return []

    def _fetch_news_ak(self, symbol: str) -> list[NewsItem]:
        df = ak.stock_news_em(symbol=symbol)
        if df is None or df.empty:
            return []
        items: list[NewsItem] = []
        for _, r in df.head(12).iterrows():
            title = str(r.get("新闻标题", "")).strip()
            if not title:
                continue
            items.append(
                NewsItem(
                    title=title,
                    published_at=str(r.get("发布时间", ""))[:19],
                    source=str(r.get("文章来源", "东方财富")),
                    summary=str(r.get("新闻内容", "")).strip()[:280],
                    url=str(r.get("新闻链接", "")),
                    category="news",
                )
            )
        return items

    async def _fetch_announcements_em(self, symbol: str) -> list[NewsItem]:
        url = "https://np-anotice-stock.eastmoney.com/api/security/ann"
        params = {
            "sr": "-1",
            "page_size": "8",
            "page_index": "1",
            "ann_type": "A",
            "client_source": "web",
            "stock_list": symbol,
            "f_node": "0",
            "s_node": "0",
        }
        try:
            async with httpx.AsyncClient(timeout=8.0, headers=_HTTP_HEADERS) as client:
                resp = await client.get(url, params=params)
                resp.raise_for_status()
                data = resp.json()
            lst = (data.get("data") or {}).get("list") or []
            items: list[NewsItem] = []
            for it in lst[:8]:
                title = str(it.get("title") or "").strip()
                if not title:
                    continue
                art_code = str(it.get("art_code") or "")
                ann_url = (
                    f"https://data.eastmoney.com/notices/detail/{symbol}/{art_code}.html"
                    if art_code
                    else ""
                )
                items.append(
                    NewsItem(
                        title=title,
                        published_at=str(it.get("notice_date") or "")[:19],
                        source="上市公司公告",
                        summary=title,
                        url=ann_url,
                        category="announcement",
                    )
                )
            return items
        except Exception as exc:
            logger.debug("Announcement fetch failed for %s: %s", symbol, exc)
            return []
