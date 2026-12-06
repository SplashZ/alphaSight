from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from app.config import env_settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS stock_dictionary (
    symbol TEXT PRIMARY KEY,
    ts_code TEXT NOT NULL,
    name TEXT NOT NULL,
    market TEXT NOT NULL DEFAULT 'CN_A',
    exchange TEXT NOT NULL DEFAULT '',
    industry TEXT NOT NULL DEFAULT '',
    pinyin TEXT NOT NULL DEFAULT '',
    latest_price REAL,
    change_pct REAL,
    updated_at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_stock_dict_name ON stock_dictionary(name);
CREATE INDEX IF NOT EXISTS idx_stock_dict_pinyin ON stock_dictionary(pinyin);

CREATE TABLE IF NOT EXISTS data_cache (
    cache_key TEXT PRIMARY KEY,
    payload_json TEXT NOT NULL,
    updated_at REAL NOT NULL,
    expires_at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_data_cache_expires ON data_cache(expires_at);

CREATE TABLE IF NOT EXISTS analysis_reports (
    report_id TEXT PRIMARY KEY,
    symbol TEXT NOT NULL,
    ts_code TEXT NOT NULL,
    name TEXT NOT NULL,
    industry TEXT NOT NULL DEFAULT '',
    latest_price REAL,
    change_pct REAL,
    overall_score INTEGER NOT NULL,
    rating TEXT NOT NULL,
    one_line_verdict TEXT NOT NULL DEFAULT '',
    analysis_mode TEXT NOT NULL DEFAULT 'llm',
    report_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_reports_created ON analysis_reports(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_reports_symbol ON analysis_reports(symbol);

CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at REAL NOT NULL
);
"""


def get_db_path() -> Path:
    return env_settings.resolved_db_path


def init_db(db_path: Path | None = None) -> None:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(path), timeout=30) as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.executescript(SCHEMA_SQL)
        # Deduplicate legacy rows so each stock symbol keeps only its latest archived report
        conn.execute(
            """
            DELETE FROM analysis_reports
            WHERE report_id NOT IN (
                SELECT report_id FROM (
                    SELECT report_id,
                           ROW_NUMBER() OVER (
                               PARTITION BY symbol
                               ORDER BY created_at DESC, rowid DESC
                           ) AS rn
                    FROM analysis_reports
                )
                WHERE rn = 1
            )
            """
        )
        conn.commit()


@contextmanager
def get_connection(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    path = db_path or get_db_path()
    conn = sqlite3.connect(str(path), timeout=30)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
