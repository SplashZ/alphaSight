from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional

from app.schemas.report import (
    BusinessProfile,
    DataCompleteness,
    NewsItem,
    QuoteSnapshot,
    StockIdentity,
)


@dataclass
class RawMarketBundle:
    """Raw market data bundle collected for a single stock across modules."""

    stock: StockIdentity
    quote: QuoteSnapshot
    kline_rows: list[dict[str, Any]] = field(default_factory=list)
    financial_periods: list[dict[str, Any]] = field(default_factory=list)
    valuation_history: list[dict[str, Any]] = field(default_factory=list)
    capital_flows: list[dict[str, Any]] = field(default_factory=list)
    margin_records: list[dict[str, Any]] = field(default_factory=list)
    dragon_tiger_records: list[dict[str, Any]] = field(default_factory=list)
    business_profile: BusinessProfile = field(default_factory=BusinessProfile)
    news_items: list[NewsItem] = field(default_factory=list)
    completeness: DataCompleteness = field(default_factory=DataCompleteness)


class BaseMarketProvider(ABC):
    """Abstract interface for market providers (CN_A now, extensible to HK / US)."""

    market_code: str = "BASE"

    @abstractmethod
    async def refresh_dictionary(self, force: bool = False) -> int:
        """Refresh the stock symbol/name dictionary."""

    @abstractmethod
    async def search(self, query: str, limit: int = 15) -> list[StockIdentity]:
        """Search stocks by code, name, or pinyin."""

    @abstractmethod
    async def resolve(self, query: str) -> Optional[StockIdentity]:
        """Resolve a user query (code or name) to a canonical StockIdentity."""

    @abstractmethod
    async def fetch_bundle(
        self,
        stock: StockIdentity,
        force_refresh: bool = False,
        search_provider: str = "none",
        search_api_key: str = "",
    ) -> RawMarketBundle:
        """Fetch quote, kline, financials, capital flow, and news with fallback."""
