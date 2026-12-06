<div align="center">

# AlphaSight

**Multi-Dimensional China A-Share AI Investment Research Terminal**

[![License: MIT](https://img.shields.io/badge/License-MIT-cyan.svg)](./LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-3776AB.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61DAFB.svg)](https://react.dev/)
[![ECharts](https://img.shields.io/badge/ECharts-5.6-AA344D.svg)](https://echarts.apache.org/)

**English** | [简体中文](./README.zh-CN.md)

</div>

Enter any China A-share ticker (e.g., `600519`), stock name (e.g., `贵州茅台`), or pinyin initials (e.g., `gzmt`) to automatically run multi-source data collection, deterministic pure-Python quantitative calculations, 5-dimensional parallel AI analysis (**Flagship Products & Key Catalysts / Fundamentals / Technicals / Capital Flows / News & Sentiment**), and Chief Strategist cross-validation — producing structured panoramic research reports, interactive ECharts financial visualizations, and multi-horizon strategy recommendations.

## Interface Preview

<p align="center">
  <img src="./docs/screenshots/01-decision-cockpit.png" alt="AlphaSight Decision Cockpit" width="96%" />
  <br />
  <sub><b>Decision Cockpit</b> — Quotes & valuation, overall score & rating, ATR-anchored support/resistance ruler, and 4-dimension capability radar</sub>
</p>

| Interactive Daily K-Line · Volume · MACD | Revenue & Profit · 20-Day Main Capital Flow · Quant Cards |
| :---: | :---: |
| ![Interactive K-Line Chart](./docs/screenshots/02-kline-chart.png) | ![Financials and Capital Flows](./docs/screenshots/03-finance-capital.png) |

---

## Core Features

### 1. Multi-Source Fault-Tolerant A-Share Data Layer
- Built on the `BaseMarketProvider` abstraction (with extensibility reserved for HK / US equities) and bundled with a **5,900+ full Shanghai, Shenzhen, and Beijing A-share dictionary**, supporting millisecond-level fuzzy autocomplete by ticker, name, or pinyin initials as well as composite input parsing.
- **Quotes & Valuation**: Dual-source complementarity via Eastmoney and Tencent Finance; forward-adjusted daily K-line bars with 4-tier automatic failover across AKShare, Eastmoney direct API, Sina Finance, and `Baostock`.
- **Deep Business & Peer Data**: Integrates Eastmoney F10 company profiles, granular multi-product revenue breakdowns (automatically backfilling multi-product reporting scopes and computing YoY segment growth), domestic vs. overseas revenue exposure, verbatim core-competitiveness disclosures, the latest financial report's Management Discussion & Analysis (Board Operating Review), top market-cap peer benchmarking within the broad sector (industry average ROE / net margin / PE), and recent institutional research report tracking.
- **Capital Flows, Margin & Sentiment**: 20-day institutional/main capital net inflows (super-large / large / medium / small orders), turnover rate and volume ratio, margin financing & securities lending balance changes, 30-day Dragon-Tiger List (Longhubang) records, stock news, and corporate announcements; optional **Tavily / Bocha** web search integration to enrich news and sentiment coverage.
- **Graceful Partial-Data Degradation**: When an individual upstream endpoint is rate-limited or a newly listed stock lacks financial history, AlphaSight automatically annotates the "Data Completeness" indicator and continues generating a full report without interruption.

### 2. Deterministic Quant Engine + 5-Dimensional Parallel AI Analysis
- **Pure-Python Quantitative Layer**: Accurately calculates MA5/10/20/60/120, MACD, RSI(6/12/24), KDJ, Bollinger Bands, ATR(14), recent pivot support/resistance and risk stop-loss reference levels, 3-year PE/PB historical percentiles, cash-flow quality, and 5/10/20-day cumulative main-capital net inflows — completely eliminating LLM arithmetic hallucinations.
- **5 Specialized Parallel AI Analysts + Chief Strategist Synthesis**:
  - **Flagship Products & Key Catalysts Analyst**: Digs into the company's **most technologically advanced / highest-margin** core products (tech generation & moats, high-margin drivers, domestic market share & competitive position, global tier & international leader benchmarking), breaks down cash-cow core segments vs. high-growth second-curve businesses, and outputs **upcoming key catalysts & milestone alerts** (geopolitical export controls & domestic substitution review windows, domestic/global tech giant CapEx cycles, regulatory policy shifts, earnings releases & capacity ramp-up milestones — complete with transmission mechanisms and monitoring signals).
  - **Fundamentals / Technicals / Capital Flows / News & Sentiment Analysts**: Each produces a 0–100 dimension score, bullish/bearish stance, positive signals, watch-out risks, and structured analytical commentary, plus automatic bullish/bearish sentiment tagging for each news item and announcement.
  - **Chief Strategist**: Cross-validates resonance and divergence across all dimensions to deliver an overall 0–100 score and rating, short/medium/long-term horizon strategies, and a reference support / resistance / stop-loss price ruler anchored by technicals and ATR.
- **OpenAI-Compatible Protocol & Zero-Config Out-of-the-Box Mode**: Built-in one-click presets and quick model pickers for DeepSeek, Qwen (DashScope), OpenAI, Google Gemini, and local Ollama. When no API key is configured or "Quant Only" mode is selected, the local quantitative baseline engine automatically renders complete charts and indicator evaluations.

### 3. Dark Financial Terminal UX
- **Real-Time SSE Streaming**: Collects, computes, and renders progressively, with one-click cancellation at any time; skeleton screens during decision-cockpit loading prevent layout shifts.
- **Interactive ECharts Visualizations**: Forward-adjusted daily K-line chart in A-share convention (red up / green down) with MA / BOLL switching, `30D / 60D / 90D / All` quick zoom, linked Volume and MACD sub-charts, and custom terminal tooltips; plus Revenue & Net Profit combo charts, 20-day main capital flow charts, revenue composition charts, and a 4-dimension capability radar chart.
- **High-Frequency Research Productivity**: Sticky in-page anchor navigation bar, clickable industry peer benchmarking table for instant peer deep-dives, one-click "Refresh & Recalculate" and "Export MD (Full Markdown Report)", and local SQLite persistence (automatically deduplicating and pinning updated reports for the same stock, with ticker/name search and `AI` / `Quant` source badges).

---

## Security & Privacy

- **Encrypted API Key Storage**: On Windows, API keys are encrypted via native **DPAPI (`CryptProtectData`)** bound to the current OS user before writing to local SQLite (`dpapi:v1:`), preventing plaintext persistence on disk. The frontend never stores secrets in `localStorage` or `sessionStorage`, and key inputs enforce `autoComplete="new-password"`.
- **Cross-Domain Key-Leak Prevention & SSRF Validation**: Strictly blocks reusing previously saved API keys when modifying `Base URL` or switching search providers; requires `https://` for remote gateways (`http://` is only permitted for `localhost` / `127.0.0.1` / `::1` to support local Ollama), and blocks non-HTTP(S) schemes as well as cloud metadata IPs (e.g., `169.254.169.254`).
- **End-to-End Secret Redaction & Prompt-Injection Isolation**: Logs, connectivity test errors, and fallback notices automatically scrub `sk-...`, `Bearer ...`, `tvly-...`, `AIza...`, and configured secret values; prompts explicitly isolate untrusted external news and F10 text, and AI analysts have zero local command-execution or tool-calling privileges.
- **Self-Hosting Recommendations**: Listens on `127.0.0.1:8000` by default. If exposing the app to a LAN or public network, always place it behind a reverse proxy with HTTPS + access authentication, and issue a dedicated sub-key with a monthly spend cap from your LLM provider.

---

## Quick Start

### Prerequisites
- Python 3.11+ (with [`uv`](https://docs.astral.sh/uv/) installed)
- Node.js 20+ (with `npm` installed)

### Option 1: One-Click Startup Script (Windows PowerShell)
```powershell
.\start.ps1
```
If the frontend has not been built yet, the script automatically runs `npm run build` and starts the single-process self-hosted FastAPI server. Open **http://127.0.0.1:8000** in your browser to get started.

### Option 2: Separate Frontend & Backend Development Mode

1. **Start the backend (port `8000`)**:
   ```powershell
   cd backend
   copy .env.example .env   # Optional: set default LLM config, or configure via the web UI settings modal after launch
   uv sync
   uv run uvicorn app.main:app --reload --port 8000
   ```

2. **Start the frontend (port `5173`, auto-proxying `/api` to `8000`)**:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

3. Open **http://localhost:5173** (or **http://127.0.0.1:8000** in single-process mode), click **Model Settings** (`配置模型`) in the top-right corner, choose a provider preset, enter your API key, verify connectivity, and save to start 5-dimensional AI analysis.

---

## Testing & Building

```powershell
# Run backend unit tests (quant calculations / SQLite deduplication / API / DPAPI & SSRF security tests)
cd backend
uv run pytest -v

# Frontend TypeScript type-checking and production build
cd frontend
npm run build
```

---

## Project Structure

```text
alphaSight/
├── LICENSE                       # MIT License
├── README.md                     # English documentation (default)
├── README.zh-CN.md               # Simplified Chinese documentation
├── docs/screenshots/             # Product screenshots for documentation
├── start.ps1                     # Windows one-click build & launch script
├── backend/
│   ├── pyproject.toml            # uv dependency configuration
│   ├── .env.example              # Environment variable example
│   ├── app/
│   │   ├── main.py               # FastAPI entry point & static asset hosting
│   │   ├── config.py             # Settings & major LLM provider presets
│   │   ├── security.py           # Windows DPAPI encryption, URL/SSRF validation & secret redaction
│   │   ├── db/                   # SQLite schema, dictionary/TTL cache & deduplicated report CRUD
│   │   ├── providers/            # BaseMarketProvider / AShareProvider / web search
│   │   ├── quant/                # Pure-Python technical / fundamental / capital-flow calculations
│   │   ├── agents/               # OpenAI-compatible client / 5-dim prompts / parallel orchestration / quant fallback
│   │   ├── schemas/              # Pydantic data models
│   │   └── api/                  # REST + SSE streaming endpoints
│   └── tests/                    # Quant, storage, API, and security test suites
└── frontend/
    └── src/
        ├── api/                  # REST & SSE streaming client
        ├── utils/                # A-share red-up/green-down formatters & Markdown report export
        └── components/           # Search bar, history sidebar, decision cockpit, flagship products & catalysts board, ECharts visualizations, settings modal
```

---

## License

This project is open-sourced under the [MIT License](./LICENSE). Feel free to use, modify, and build upon it.

## Disclaimer

All data, quantitative indicators, and AI-generated investment analyses produced by this tool are automatically generated from publicly available market information for research and informational purposes only. They do not constitute investment advice, buy/sell recommendations, or guarantees of returns. Investing involves risk; please make independent decisions based on your own risk tolerance.
