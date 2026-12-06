from __future__ import annotations

import json
import logging
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.agents.llm_client import LLMClient
from app.agents.orchestrator import AnalysisOrchestrator
from app.config import LLM_PRESETS, RuntimeConfig
from app.db.repository import StockRepository
from app.providers.ashare import AShareProvider
from app.schemas.report import (
    AnalyzeRequest,
    ReportSummaryItem,
    SettingsResponse,
    SettingsUpdateRequest,
    StockAnalysisReport,
    StockIdentity,
)
from app.security import same_endpoint_origin, validate_llm_base_url

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["stock-research"])

repo = StockRepository()
provider = AShareProvider(repo)
orchestrator = AnalysisOrchestrator(provider, repo)


def _mask_secret(secret: str) -> str:
    s = secret.strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "*" * len(s)
    return f"{s[:4]}{'*' * (len(s) - 8)}{s[-4:]}"


@router.get("/health")
async def health_check() -> dict[str, object]:
    count, _ = repo.get_dictionary_stats()
    cfg = repo.get_runtime_config()
    llm = LLMClient(cfg)
    return {
        "status": "ok",
        "market": provider.market_code,
        "stock_dictionary_count": count,
        "llm_configured": llm.is_configured,
        "llm_model": cfg.llm_model,
    }


@router.get("/stocks/search", response_model=list[StockIdentity])
async def search_stocks(
    q: str = Query(..., min_length=1, description="股票代码、名称或拼音首字母"),
    limit: int = Query(default=12, ge=1, le=30),
) -> list[StockIdentity]:
    return await provider.search(q, limit=limit)


@router.post("/stocks/refresh-dict")
async def refresh_stock_dictionary() -> dict[str, int]:
    count = await provider.refresh_dictionary(force=True)
    return {"count": count}


@router.post("/analyze/stream")
async def analyze_stock_stream(req: AnalyzeRequest) -> StreamingResponse:
    async def event_generator() -> AsyncIterator[str]:
        try:
            async for evt in orchestrator.stream_analysis(
                query=req.query,
                force_refresh=req.force_refresh,
                quant_only=req.quant_only,
            ):
                event_name = evt["event"]
                payload = json.dumps(evt["data"], ensure_ascii=False, default=str)
                yield f"event: {event_name}\ndata: {payload}\n\n"
        except Exception as exc:
            logger.exception("SSE stream failed for query=%s", req.query)
            err = json.dumps({"message": f"分析过程发生异常：{exc}"}, ensure_ascii=False)
            yield f"event: error\ndata: {err}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/analyze", response_model=StockAnalysisReport)
async def analyze_stock_sync(req: AnalyzeRequest) -> StockAnalysisReport:
    final_report = None
    error_msg = None
    async for evt in orchestrator.stream_analysis(
        query=req.query,
        force_refresh=req.force_refresh,
        quant_only=req.quant_only,
    ):
        if evt["event"] == "completed":
            final_report = StockAnalysisReport.model_validate(evt["data"]["report"])
        elif evt["event"] == "error":
            error_msg = evt["data"].get("message", "分析失败")

    if error_msg:
        raise HTTPException(status_code=400, detail=error_msg)
    if final_report is None:
        raise HTTPException(status_code=500, detail="分析未返回完整报告")
    return final_report


@router.get("/reports", response_model=list[ReportSummaryItem])
async def list_reports(
    limit: int = Query(default=50, ge=1, le=200),
    symbol: str | None = Query(default=None),
) -> list[ReportSummaryItem]:
    return repo.list_reports(limit=limit, symbol=symbol)


@router.get("/reports/{report_id}", response_model=StockAnalysisReport)
async def get_report(report_id: str) -> StockAnalysisReport:
    report = repo.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="报告不存在")
    return report


@router.delete("/reports/{report_id}")
async def delete_report(report_id: str) -> dict[str, bool]:
    deleted = repo.delete_report(report_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="报告不存在")
    return {"deleted": True}


@router.get("/settings", response_model=SettingsResponse)
async def get_settings() -> SettingsResponse:
    cfg = repo.get_runtime_config()
    return SettingsResponse(
        llm_base_url=cfg.llm_base_url,
        llm_api_key_masked=_mask_secret(cfg.llm_api_key),
        has_llm_api_key=bool(cfg.llm_api_key.strip()),
        llm_model=cfg.llm_model,
        llm_temperature=cfg.llm_temperature,
        llm_timeout_seconds=cfg.llm_timeout_seconds,
        search_provider=cfg.search_provider,
        search_api_key_masked=_mask_secret(cfg.search_api_key),
        has_search_api_key=bool(cfg.search_api_key.strip()),
        presets=LLM_PRESETS,
    )


@router.put("/settings", response_model=SettingsResponse)
async def update_settings(req: SettingsUpdateRequest) -> SettingsResponse:
    try:
        validated_url = validate_llm_base_url(req.llm_base_url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    current = repo.get_runtime_config()
    origin_unchanged = same_endpoint_origin(validated_url, current.llm_base_url)
    # Never carry over saved API key to a different LLM endpoint origin
    if req.llm_api_key is None:
        new_llm_key = current.llm_api_key if origin_unchanged else ""
    else:
        new_llm_key = req.llm_api_key.strip()

    # Never carry over saved search API key to a different search provider
    if req.search_api_key is None:
        new_search_key = (
            current.search_api_key if req.search_provider == current.search_provider else ""
        )
    else:
        new_search_key = req.search_api_key.strip()

    updated = RuntimeConfig(
        llm_base_url=validated_url,
        llm_api_key=new_llm_key,
        llm_model=req.llm_model.strip(),
        llm_temperature=req.llm_temperature,
        llm_timeout_seconds=req.llm_timeout_seconds,
        search_provider=req.search_provider,
        search_api_key=new_search_key,
    )
    repo.save_runtime_config(updated)
    return await get_settings()


@router.post("/settings/test-llm")
async def test_llm_settings(req: SettingsUpdateRequest | None = None) -> dict[str, object]:
    current = repo.get_runtime_config()
    if req is not None:
        try:
            validated_url = validate_llm_base_url(req.llm_base_url)
        except ValueError as exc:
            return {"ok": False, "message": str(exc)}

        origin_unchanged = same_endpoint_origin(validated_url, current.llm_base_url)
        if req.llm_api_key is None:
            if not origin_unchanged and current.llm_api_key.strip():
                # Allow localhost Ollama without key, otherwise block cross-origin key reuse
                from urllib.parse import urlparse

                host = (urlparse(validated_url).hostname or "").lower()
                if host not in ("localhost", "127.0.0.1", "::1"):
                    return {
                        "ok": False,
                        "message": "检测到 Base URL 已变更，为防止旧 API Key 泄露给新服务地址，请显式填写该服务对应的 API Key 后再测试。",
                    }
                test_key = ""
            else:
                test_key = current.llm_api_key if origin_unchanged else ""
        else:
            test_key = req.llm_api_key.strip()

        cfg = RuntimeConfig(
            llm_base_url=validated_url,
            llm_api_key=test_key,
            llm_model=req.llm_model.strip(),
            llm_temperature=req.llm_temperature,
            llm_timeout_seconds=min(req.llm_timeout_seconds, 30),
            search_provider=req.search_provider,
            search_api_key="",
        )
    else:
        cfg = current
    llm = LLMClient(cfg)
    ok, message = await llm.test_connection()
    return {"ok": ok, "message": message}
