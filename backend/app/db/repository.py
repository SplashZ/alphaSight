from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Optional

from app.config import RuntimeConfig, env_settings
from app.db.database import get_connection
from app.schemas.report import ReportSummaryItem, StockAnalysisReport, StockIdentity
from app.security import decrypt_secret, encrypt_secret, is_encrypted_secret


class StockRepository:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path

    # ------------------------------------------------------------------
    # Stock Dictionary
    # ------------------------------------------------------------------
    def get_dictionary_stats(self) -> tuple[int, float]:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS cnt, COALESCE(MAX(updated_at), 0) AS last_ts FROM stock_dictionary"
            ).fetchone()
            return int(row["cnt"]), float(row["last_ts"])

    def upsert_stock_dictionary(self, items: list[StockIdentity]) -> int:
        if not items:
            return 0
        now = time.time()
        rows = [
            (
                item.symbol,
                item.ts_code,
                item.name,
                item.market,
                item.exchange,
                item.industry,
                item.pinyin,
                item.latest_price,
                item.change_pct,
                now,
            )
            for item in items
        ]
        with get_connection(self.db_path) as conn:
            conn.executemany(
                """
                INSERT INTO stock_dictionary (
                    symbol, ts_code, name, market, exchange, industry,
                    pinyin, latest_price, change_pct, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(symbol) DO UPDATE SET
                    ts_code=excluded.ts_code,
                    name=excluded.name,
                    market=excluded.market,
                    exchange=excluded.exchange,
                    industry=CASE WHEN excluded.industry != '' THEN excluded.industry ELSE stock_dictionary.industry END,
                    pinyin=excluded.pinyin,
                    latest_price=COALESCE(excluded.latest_price, stock_dictionary.latest_price),
                    change_pct=COALESCE(excluded.change_pct, stock_dictionary.change_pct),
                    updated_at=excluded.updated_at
                """,
                rows,
            )
        return len(rows)

    def search_stocks(self, query: str, limit: int = 15) -> list[StockIdentity]:
        q = query.strip()
        if not q:
            return []
        q_lower = q.lower()
        q_upper = q.upper()
        like_q = f"%{q}%"
        like_lower = f"%{q_lower}%"
        prefix_q = f"{q}%"
        prefix_lower = f"{q_lower}%"

        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT symbol, ts_code, name, market, exchange, industry, pinyin, latest_price, change_pct
                FROM stock_dictionary
                WHERE symbol LIKE ?
                   OR UPPER(ts_code) LIKE ?
                   OR name LIKE ?
                   OR pinyin LIKE ?
                ORDER BY
                    CASE
                        WHEN symbol = ? OR UPPER(ts_code) = ? OR name = ? THEN 0
                        WHEN symbol LIKE ? OR name LIKE ? OR pinyin LIKE ? THEN 1
                        ELSE 2
                    END,
                    LENGTH(symbol),
                    symbol
                LIMIT ?
                """,
                (
                    like_q,
                    f"%{q_upper}%",
                    like_q,
                    like_lower,
                    q,
                    q_upper,
                    q,
                    prefix_q,
                    prefix_q,
                    prefix_lower,
                    limit,
                ),
            ).fetchall()

        return [
            StockIdentity(
                symbol=r["symbol"],
                ts_code=r["ts_code"],
                name=r["name"],
                market=r["market"],
                exchange=r["exchange"],
                industry=r["industry"],
                pinyin=r["pinyin"],
                latest_price=r["latest_price"],
                change_pct=r["change_pct"],
            )
            for r in rows
        ]

    def get_stock_by_symbol(self, symbol: str) -> Optional[StockIdentity]:
        with get_connection(self.db_path) as conn:
            r = conn.execute(
                """
                SELECT symbol, ts_code, name, market, exchange, industry, pinyin, latest_price, change_pct
                FROM stock_dictionary WHERE symbol = ?
                """,
                (symbol,),
            ).fetchone()
        if not r:
            return None
        return StockIdentity(
            symbol=r["symbol"],
            ts_code=r["ts_code"],
            name=r["name"],
            market=r["market"],
            exchange=r["exchange"],
            industry=r["industry"],
            pinyin=r["pinyin"],
            latest_price=r["latest_price"],
            change_pct=r["change_pct"],
        )

    # ------------------------------------------------------------------
    # Data Cache (TTL-based)
    # ------------------------------------------------------------------
    def get_cache(self, cache_key: str, allow_stale: bool = False) -> Optional[Any]:
        now = time.time()
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT payload_json, expires_at FROM data_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
        if not row:
            return None
        if not allow_stale and float(row["expires_at"]) < now:
            return None
        try:
            return json.loads(row["payload_json"])
        except json.JSONDecodeError:
            return None

    def set_cache(self, cache_key: str, payload: Any, ttl_seconds: int) -> None:
        now = time.time()
        expires_at = now + max(1, ttl_seconds)
        serialized = json.dumps(payload, ensure_ascii=False, default=str)
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO data_cache (cache_key, payload_json, updated_at, expires_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    payload_json=excluded.payload_json,
                    updated_at=excluded.updated_at,
                    expires_at=excluded.expires_at
                """,
                (cache_key, serialized, now, expires_at),
            )

    def clear_symbol_cache(self, symbol: str) -> None:
        with get_connection(self.db_path) as conn:
            conn.execute("DELETE FROM data_cache WHERE cache_key LIKE ?", (f"%:{symbol}:%",))
            conn.execute("DELETE FROM data_cache WHERE cache_key LIKE ?", (f"%:{symbol}",))

    # ------------------------------------------------------------------
    # Analysis Reports History
    # ------------------------------------------------------------------
    def save_report(self, report: StockAnalysisReport) -> None:
        with get_connection(self.db_path) as conn:
            # Keep only the latest archived report per stock symbol to avoid duplicates in history
            conn.execute(
                "DELETE FROM analysis_reports WHERE symbol = ?",
                (report.stock.symbol,),
            )
            conn.execute(
                """
                INSERT INTO analysis_reports (
                    report_id, symbol, ts_code, name, industry,
                    latest_price, change_pct, overall_score, rating,
                    one_line_verdict, analysis_mode, report_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(report_id) DO UPDATE SET
                    report_json=excluded.report_json
                """,
                (
                    report.report_id,
                    report.stock.symbol,
                    report.stock.ts_code,
                    report.stock.name,
                    report.stock.industry,
                    report.quote.price,
                    report.quote.change_pct,
                    report.advice.overall_score,
                    report.advice.rating,
                    report.advice.one_line_verdict,
                    report.analysis_mode,
                    report.model_dump_json(),
                    report.created_at,
                ),
            )

    def list_reports(self, limit: int = 50, symbol: Optional[str] = None) -> list[ReportSummaryItem]:
        with get_connection(self.db_path) as conn:
            if symbol:
                rows = conn.execute(
                    """
                    SELECT report_id, created_at, symbol, ts_code, name, industry,
                           latest_price, change_pct, overall_score, rating,
                           one_line_verdict, analysis_mode
                    FROM analysis_reports
                    WHERE symbol = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (symbol, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT report_id, created_at, symbol, ts_code, name, industry,
                           latest_price, change_pct, overall_score, rating,
                           one_line_verdict, analysis_mode
                    FROM analysis_reports
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()

        return [
            ReportSummaryItem(
                report_id=r["report_id"],
                created_at=r["created_at"],
                symbol=r["symbol"],
                ts_code=r["ts_code"],
                name=r["name"],
                industry=r["industry"],
                latest_price=r["latest_price"],
                change_pct=r["change_pct"],
                overall_score=r["overall_score"],
                rating=r["rating"],
                one_line_verdict=r["one_line_verdict"],
                analysis_mode=r["analysis_mode"],
            )
            for r in rows
        ]

    def get_report(self, report_id: str) -> Optional[StockAnalysisReport]:
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT report_json FROM analysis_reports WHERE report_id = ?",
                (report_id,),
            ).fetchone()
        if not row:
            return None
        return StockAnalysisReport.model_validate_json(row["report_json"])

    def delete_report(self, report_id: str) -> bool:
        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM analysis_reports WHERE report_id = ?",
                (report_id,),
            )
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # Runtime App Settings (overrides .env defaults)
    # ------------------------------------------------------------------
    def get_runtime_config(self) -> RuntimeConfig:
        base = RuntimeConfig(
            llm_base_url=env_settings.llm_base_url,
            llm_api_key=env_settings.llm_api_key,
            llm_model=env_settings.llm_model,
            llm_temperature=env_settings.llm_temperature,
            llm_timeout_seconds=env_settings.llm_timeout_seconds,
            search_provider=env_settings.search_provider,
            search_api_key=env_settings.search_api_key,
        )
        with get_connection(self.db_path) as conn:
            row = conn.execute(
                "SELECT value_json FROM app_settings WHERE key = 'runtime_config'"
            ).fetchone()
        if not row:
            return base
        try:
            saved = json.loads(row["value_json"])
            merged = base.model_dump()
            needs_migration = False
            for k, v in saved.items():
                if v is not None:
                    if k in ("llm_api_key", "search_api_key") and isinstance(v, str):
                        if v.strip() and not is_encrypted_secret(v):
                            needs_migration = True
                        merged[k] = decrypt_secret(v)
                    else:
                        merged[k] = v
            cfg = RuntimeConfig.model_validate(merged)
            # Transparently migrate legacy plaintext API keys in SQLite to DPAPI encrypted form
            if needs_migration:
                try:
                    self.save_runtime_config(cfg)
                except Exception:
                    pass
            return cfg
        except Exception:
            return base

    def save_runtime_config(self, config: RuntimeConfig) -> None:
        now = time.time()
        stored_payload = config.model_dump()
        stored_payload["llm_api_key"] = encrypt_secret(config.llm_api_key)
        stored_payload["search_api_key"] = encrypt_secret(config.search_api_key)
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO app_settings (key, value_json, updated_at)
                VALUES ('runtime_config', ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value_json=excluded.value_json,
                    updated_at=excluded.updated_at
                """,
                (json.dumps(stored_payload, ensure_ascii=False), now),
            )
