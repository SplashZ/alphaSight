from __future__ import annotations

import asyncio
import datetime as dt
import logging
import uuid
from typing import Any, AsyncIterator

from app.agents.llm_client import LLMClient
from app.agents.prompts import (
    BUSINESS_SYSTEM,
    CAPITAL_SYSTEM,
    CHIEF_SYSTEM,
    FUNDAMENTAL_SYSTEM,
    NEWS_SYSTEM,
    NewsDimensionOutput,
    TECHNICAL_SYSTEM,
    build_business_prompt,
    build_capital_prompt,
    build_chief_prompt,
    build_fundamental_prompt,
    build_news_prompt,
    build_technical_prompt,
)
from app.agents.quant_fallback import (
    build_quant_advice,
    build_quant_business_insight,
    build_quant_dimension,
)
from app.db.repository import StockRepository
from app.providers.base import BaseMarketProvider
from app.quant.capital import compute_capital_metrics
from app.quant.fundamental import compute_fundamental_metrics
from app.quant.technical import compute_technical_analysis
from app.schemas.report import (
    BusinessDeepDive,
    DimensionAnalysis,
    InvestmentAdvice,
    StockAnalysisReport,
)
from app.security import redact_secrets

logger = logging.getLogger(__name__)


def _sanitize_price_levels(advice: InvestmentAdvice, current_price: float, tech_sup: float | None, tech_res: float | None, tech_stop: float | None) -> None:
    """Keep LLM-produced price levels anchored to real market prices."""
    kp = advice.key_price_levels
    if current_price > 0:
        kp.current_price = round(current_price, 2)
    else:
        return

    def _plausible(v: float) -> bool:
        return current_price * 0.55 <= v <= current_price * 1.65

    if len(kp.support_zone) != 2 or not all(_plausible(x) for x in kp.support_zone):
        s = tech_sup or round(current_price * 0.94, 2)
        kp.support_zone = [round(s * 0.985, 2), round(s * 1.01, 2)]
    else:
        kp.support_zone = sorted(round(x, 2) for x in kp.support_zone)

    if len(kp.resistance_zone) != 2 or not all(_plausible(x) for x in kp.resistance_zone):
        r = tech_res or round(current_price * 1.06, 2)
        kp.resistance_zone = [round(r * 0.99, 2), round(r * 1.015, 2)]
    else:
        kp.resistance_zone = sorted(round(x, 2) for x in kp.resistance_zone)

    if kp.stop_loss_ref is None or not _plausible(kp.stop_loss_ref):
        kp.stop_loss_ref = round(tech_stop or kp.support_zone[0] * 0.97, 2)
    else:
        kp.stop_loss_ref = round(kp.stop_loss_ref, 2)


class AnalysisOrchestrator:
    def __init__(self, provider: BaseMarketProvider, repo: StockRepository) -> None:
        self.provider = provider
        self.repo = repo

    async def stream_analysis(
        self,
        query: str,
        force_refresh: bool = False,
        quant_only: bool = False,
    ) -> AsyncIterator[dict[str, Any]]:
        runtime_cfg = self.repo.get_runtime_config()
        llm = LLMClient(runtime_cfg)
        use_llm = (not quant_only) and llm.is_configured

        yield {
            "event": "stage",
            "data": {
                "step": "resolving",
                "label": f"正在解析标的「{query}」...",
                "progress": 8,
            },
        }

        stock = await self.provider.resolve(query)
        if not stock:
            yield {
                "event": "error",
                "data": {"message": f"未能匹配到 A 股标的「{query}」，请输入正确的 6 位股票代码、名称或拼音。"},
            }
            return

        yield {
            "event": "stage",
            "data": {
                "step": "fetching_data",
                "label": f"正在多源并发采集 {stock.name}（{stock.ts_code}）行情、财务、资金与消息面...",
                "progress": 20,
                "stock": stock.model_dump(),
            },
        }

        bundle = await self.provider.fetch_bundle(
            stock,
            force_refresh=force_refresh,
            search_provider=runtime_cfg.search_provider,
            search_api_key=runtime_cfg.search_api_key,
        )

        if bundle.quote.price is None and not bundle.kline_rows:
            yield {
                "event": "error",
                "data": {
                    "message": (
                        f"无法获取 {stock.name}（{stock.ts_code}）的行情数据，请检查网络连接或稍后重试。"
                    )
                },
            }
            return

        yield {
            "event": "stage",
            "data": {
                "step": "quant_computing",
                "label": "正在执行量化硬计算（均线 / MACD / RSI / KDJ / 布林带 / 估值分位 / 资金统计）...",
                "progress": 42,
            },
        }

        kline_bars, technical = compute_technical_analysis(bundle.kline_rows)
        fundamental = compute_fundamental_metrics(
            bundle.quote, bundle.financial_periods, bundle.valuation_history
        )
        capital = compute_capital_metrics(
            kline_bars,
            bundle.capital_flows,
            bundle.margin_records,
            bundle.dragon_tiger_records,
        )
        news_items = bundle.news_items

        # Push quantitative & chart payload immediately so UI renders charts while LLMs run!
        yield {
            "event": "quant_ready",
            "data": {
                "stock": bundle.stock.model_dump(),
                "quote": bundle.quote.model_dump(),
                "data_completeness": bundle.completeness.model_dump(),
                "technical": technical.model_dump(),
                "fundamental": fundamental.model_dump(),
                "capital": capital.model_dump(),
                "business_profile": bundle.business_profile.model_dump(),
                "news_items": [n.model_dump() for n in news_items],
                "kline": [b.model_dump() for b in kline_bars],
                "analysis_mode": "llm" if use_llm else "quant_only",
            },
        }

        mode_label = (
            f"正在并行调用 5 位专业 AI 分析师（基本面/技术面/资金面/消息面/业务与关键事件 · {runtime_cfg.llm_model}）..."
            if use_llm
            else "未配置 LLM API Key（或已选纯量化模式），正在生成多维量化与业务事件评估..."
        )
        yield {
            "event": "stage",
            "data": {
                "step": "analyzing_dimensions",
                "label": mode_label,
                "progress": 52,
            },
        }

        dimensions: dict[str, DimensionAnalysis] = {}
        business_insight: BusinessDeepDive | None = None
        fallback_notes: list[str] = []
        llm_success_count = 0
        first_llm_error = ""

        if use_llm:
            dim_coros = {
                "fundamental": llm.complete_json(
                    FUNDAMENTAL_SYSTEM,
                    build_fundamental_prompt(bundle.stock, bundle.quote, fundamental),
                    DimensionAnalysis,
                ),
                "technical": llm.complete_json(
                    TECHNICAL_SYSTEM,
                    build_technical_prompt(bundle.stock, bundle.quote, technical),
                    DimensionAnalysis,
                ),
                "capital": llm.complete_json(
                    CAPITAL_SYSTEM,
                    build_capital_prompt(bundle.stock, bundle.quote, capital),
                    DimensionAnalysis,
                ),
                "news": llm.complete_json(
                    NEWS_SYSTEM,
                    build_news_prompt(bundle.stock, bundle.quote, news_items),
                    NewsDimensionOutput,
                ),
            }

            async def _run_dim(dim_key: str, coro: Any) -> tuple[str, Any, str]:
                try:
                    result = await coro
                    return dim_key, result, ""
                except Exception as exc:
                    safe_err = redact_secrets(str(exc), [runtime_cfg.llm_api_key])
                    logger.warning("LLM analyst [%s] failed, falling back to quant: %s", dim_key, safe_err)
                    fb = build_quant_dimension(
                        dim_key,  # type: ignore[arg-type]
                        bundle.stock,
                        bundle.quote,
                        fundamental,
                        technical,
                        capital,
                        news_items,
                    )
                    return dim_key, fb, safe_err[:140]

            async def _run_business() -> tuple[str, BusinessDeepDive, str]:
                try:
                    res = await llm.complete_json(
                        BUSINESS_SYSTEM,
                        build_business_prompt(
                            bundle.stock,
                            bundle.quote,
                            bundle.business_profile,
                            fundamental,
                            news_items,
                        ),
                        BusinessDeepDive,
                    )
                    return "business", res, ""
                except Exception as exc:
                    safe_err = redact_secrets(str(exc), [runtime_cfg.llm_api_key])
                    logger.warning("LLM business analyst failed, falling back to quant: %s", safe_err)
                    fb = build_quant_business_insight(
                        bundle.stock, bundle.business_profile, fundamental, news_items
                    )
                    return "business", fb, safe_err[:140]

            tasks = [asyncio.create_task(_run_dim(k, c)) for k, c in dim_coros.items()]
            tasks.append(asyncio.create_task(_run_business()))
            completed_count = 0
            for fut in asyncio.as_completed(tasks):
                task_key, res_obj, err_text = await fut
                completed_count += 1
                if err_text:
                    if not first_llm_error:
                        first_llm_error = err_text
                else:
                    llm_success_count += 1

                if task_key == "business":
                    business_insight = res_obj
                    if err_text:
                        fallback_notes.append("主营业务与事件预警模型调用失败，已降级为规则拆解")
                    yield {
                        "event": "business_ready",
                        "data": {
                            "business_insight": business_insight.model_dump(),
                            "progress": 52 + completed_count * 6,
                        },
                    }
                else:
                    dim_res = res_obj
                    if isinstance(dim_res, NewsDimensionOutput):
                        for idx, sent in enumerate(dim_res.item_sentiments):
                            if idx < len(news_items):
                                news_items[idx].sentiment = sent
                        dim_res = DimensionAnalysis(
                            **dim_res.model_dump(exclude={"item_sentiments"})
                        )
                    dimensions[task_key] = dim_res
                    if err_text:
                        fallback_notes.append(f"{dim_res.title}模型调用失败，已降级为量化评估")
                    yield {
                        "event": "dimension_ready",
                        "data": {
                            "dimension": task_key,
                            "analysis": dim_res.model_dump(),
                            "news_items": (
                                [n.model_dump() for n in news_items] if task_key == "news" else None
                            ),
                            "progress": 52 + completed_count * 6,
                        },
                    }
        else:
            business_insight = build_quant_business_insight(
                bundle.stock, bundle.business_profile, fundamental, news_items
            )
            yield {
                "event": "business_ready",
                "data": {
                    "business_insight": business_insight.model_dump(),
                    "progress": 58,
                },
            }
            for idx, dim_key in enumerate(("fundamental", "technical", "capital", "news")):
                dim_res = build_quant_dimension(
                    dim_key,  # type: ignore[arg-type]
                    bundle.stock,
                    bundle.quote,
                    fundamental,
                    technical,
                    capital,
                    news_items,
                )
                dimensions[dim_key] = dim_res
                yield {
                    "event": "dimension_ready",
                    "data": {
                        "dimension": dim_key,
                        "analysis": dim_res.model_dump(),
                        "news_items": [n.model_dump() for n in news_items] if dim_key == "news" else None,
                        "progress": 58 + (idx + 1) * 6,
                    },
                }

        yield {
            "event": "stage",
            "data": {
                "step": "synthesizing_advice",
                "label": (
                    "首席策略师正在进行多维度交叉验证并生成投资建议..."
                    if use_llm
                    else "正在合成多维量化投资建议..."
                ),
                "progress": 88,
            },
        }

        if use_llm and llm_success_count > 0:
            try:
                advice = await llm.complete_json(
                    CHIEF_SYSTEM,
                    build_chief_prompt(
                        bundle.stock,
                        bundle.quote,
                        bundle.completeness,
                        technical,
                        fundamental,
                        capital,
                        dimensions,
                        business_insight,
                    ),
                    InvestmentAdvice,
                )
                llm_success_count += 1
                _sanitize_price_levels(
                    advice,
                    bundle.quote.price or technical.latest_close or 0.0,
                    technical.primary_support,
                    technical.primary_resistance,
                    technical.suggested_stop_loss,
                )
            except Exception as exc:
                safe_err = redact_secrets(str(exc), [runtime_cfg.llm_api_key])
                logger.warning("Chief strategist LLM failed, using quant advice: %s", safe_err)
                if not first_llm_error:
                    first_llm_error = safe_err[:140]
                fallback_notes.append("综合策略模型调用失败，已自动降级为量化策略合成")
                advice = build_quant_advice(bundle.stock, bundle.quote, technical, dimensions)
        else:
            advice = build_quant_advice(bundle.stock, bundle.quote, technical, dimensions)

        actual_llm_used = use_llm and llm_success_count > 0
        analysis_mode = "llm" if actual_llm_used else "quant_only"
        if use_llm and not actual_llm_used:
            bundle.completeness.notes.append(
                f"大模型调用全部失败，已自动降级为纯量化基准模式（原因：{first_llm_error or '请检查 API Key、余额或网络'}）"
            )
        elif fallback_notes:
            bundle.completeness.notes.extend(fallback_notes)

        report = StockAnalysisReport(
            report_id=uuid.uuid4().hex[:12],
            created_at=dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            stock=bundle.stock,
            quote=bundle.quote,
            data_completeness=bundle.completeness,
            technical=technical,
            fundamental=fundamental,
            capital=capital,
            business_profile=bundle.business_profile,
            business_insight=business_insight,
            news_items=news_items,
            kline=kline_bars,
            dimensions=dimensions,
            advice=advice,
            llm_model=runtime_cfg.llm_model if actual_llm_used else "quant-rule-engine",
            analysis_mode=analysis_mode,  # type: ignore[arg-type]
        )

        self.repo.save_report(report)

        yield {
            "event": "completed",
            "data": {
                "step": "completed",
                "label": "全方位分析报告已生成",
                "progress": 100,
                "report": report.model_dump(),
            },
        }
