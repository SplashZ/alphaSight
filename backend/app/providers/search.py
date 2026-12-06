from __future__ import annotations

import logging
from typing import Literal

import httpx

from app.schemas.report import NewsItem
from app.security import redact_secrets

logger = logging.getLogger(__name__)


async def search_web_news(
    stock_name: str,
    symbol: str,
    provider: Literal["none", "tavily", "bocha"] = "none",
    api_key: str = "",
    max_results: int = 6,
) -> list[NewsItem]:
    """Optional web search augmentation for stock news and catalysts."""
    if provider == "none" or not api_key.strip():
        return []

    query = f"{stock_name} {symbol} 最新消息 研报 业绩 公告"
    try:
        if provider == "tavily":
            return await _search_tavily(query, api_key.strip(), max_results)
        if provider == "bocha":
            return await _search_bocha(query, api_key.strip(), max_results)
    except Exception as exc:
        safe_err = redact_secrets(str(exc), [api_key])
        logger.warning("Web search (%s) failed for %s: %s", provider, symbol, safe_err)
    return []


async def _search_tavily(query: str, api_key: str, max_results: int) -> list[NewsItem]:
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "topic": "news",
                "search_depth": "basic",
                "max_results": max_results,
                "days": 30,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    items: list[NewsItem] = []
    for r in data.get("results", [])[:max_results]:
        title = (r.get("title") or "").strip()
        if not title:
            continue
        items.append(
            NewsItem(
                title=title,
                published_at=(r.get("published_date") or "")[:19],
                source="Tavily Search",
                summary=(r.get("content") or "").strip()[:300],
                url=r.get("url") or "",
                category="web_search",
            )
        )
    return items


async def _search_bocha(query: str, api_key: str, max_results: int) -> list[NewsItem]:
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            "https://api.bochaai.com/v1/web-search",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "query": query,
                "freshness": "oneMonth",
                "summary": True,
                "count": max_results,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    web_pages = (data.get("data") or {}).get("webPages", {}).get("value", [])
    items: list[NewsItem] = []
    for r in web_pages[:max_results]:
        title = (r.get("name") or "").strip()
        if not title:
            continue
        items.append(
            NewsItem(
                title=title,
                published_at=(r.get("datePublished") or "")[:19],
                source=r.get("siteName") or "Bocha Search",
                summary=(r.get("summary") or r.get("snippet") or "").strip()[:300],
                url=r.get("url") or "",
                category="web_search",
            )
        )
    return items
