import { useEffect, useRef, useState } from "react";
import { RefreshCw, Search, Square, X, Zap } from "lucide-react";
import { searchStocks } from "../api/client";
import type { StockIdentity } from "../types";
import { changeColorClass, formatNum, formatSignedPct } from "../utils/format";

interface SearchBarProps {
  onAnalyze: (query: string, opts: { forceRefresh: boolean; quantOnly: boolean }) => void;
  onCancel: () => void;
  analyzing: boolean;
}

export function SearchBar({ onAnalyze, onCancel, analyzing }: SearchBarProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<StockIdentity[]>([]);
  const [open, setOpen] = useState(false);
  const [activeIdx, setActiveIdx] = useState(0);
  const [forceRefresh, setForceRefresh] = useState(false);
  const [quantOnly, setQuantOnly] = useState(false);

  const wrapperRef = useRef<HTMLDivElement | null>(null);
  const skipNextFetchRef = useRef(false);
  const selectedSymbolRef = useRef<string | null>(null);

  useEffect(() => {
    if (skipNextFetchRef.current) {
      skipNextFetchRef.current = false;
      return;
    }
    const q = query.trim();
    if (!q) {
      setResults([]);
      setOpen(false);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const list = await searchStocks(q);
        setResults(list);
        setActiveIdx(0);
        setOpen(list.length > 0);
      } catch {
        setResults([]);
      }
    }, 180);
    return () => clearTimeout(timer);
  }, [query]);

  useEffect(() => {
    const handler = (e: MouseEvent) => {
      if (wrapperRef.current && !wrapperRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", handler);
    return () => document.removeEventListener("mousedown", handler);
  }, []);

  const pickItem = (item: StockIdentity) => {
    skipNextFetchRef.current = true;
    selectedSymbolRef.current = item.symbol;
    setQuery(`${item.symbol} ${item.name}`);
    setOpen(false);
    if (!analyzing) {
      onAnalyze(item.symbol, { forceRefresh, quantOnly });
    }
  };

  const triggerSubmit = () => {
    const raw = query.trim();
    if (!raw || analyzing) return;
    setOpen(false);
    // If input matches the previously selected stock display label, submit clean 6-digit code
    const codeMatch = raw.match(/(?<!\d)(\d{6})(?!\d)/);
    const submitTarget = codeMatch ? codeMatch[1] : selectedSymbolRef.current || raw;
    onAnalyze(submitTarget, { forceRefresh, quantOnly });
  };

  return (
    <div ref={wrapperRef} className="relative flex max-w-3xl flex-1 items-center gap-2">
      <div className="relative flex-1">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <input
          type="text"
          value={query}
          onChange={(e) => {
            selectedSymbolRef.current = null;
            setQuery(e.target.value);
          }}
          onFocus={() => results.length > 0 && setOpen(true)}
          onKeyDown={(e) => {
            if (e.key === "ArrowDown" && results.length) {
              e.preventDefault();
              setActiveIdx((i) => (i + 1) % results.length);
            } else if (e.key === "ArrowUp" && results.length) {
              e.preventDefault();
              setActiveIdx((i) => (i - 1 + results.length) % results.length);
            } else if (e.key === "Enter") {
              e.preventDefault();
              if (open && results[activeIdx]) {
                pickItem(results[activeIdx]);
              } else {
                triggerSubmit();
              }
            } else if (e.key === "Escape") {
              setOpen(false);
            }
          }}
          placeholder="输入 A 股代码、名称或拼音首字母（如 600519 / 贵州茅台 / gzmt）..."
          className="w-full rounded-lg border border-slate-700/90 bg-[#0B0F17] py-2 pl-9 pr-8 text-sm text-slate-100 placeholder-slate-500 outline-none transition focus:border-cyan-500/70 focus:ring-1 focus:ring-cyan-500/40"
        />

        {query && (
          <button
            type="button"
            onClick={() => {
              selectedSymbolRef.current = null;
              setQuery("");
              setResults([]);
              setOpen(false);
            }}
            className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-slate-500 hover:bg-slate-800 hover:text-slate-300"
            title="清空输入"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}

        {open && results.length > 0 && (
          <div className="absolute left-0 right-0 top-full z-40 mt-1.5 max-h-80 overflow-y-auto rounded-xl border border-slate-700 bg-[#111827] p-1 shadow-2xl">
            {results.map((item, idx) => (
              <button
                key={item.symbol}
                type="button"
                onClick={() => pickItem(item)}
                className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs transition ${
                  idx === activeIdx
                    ? "bg-cyan-500/15 text-white"
                    : "text-slate-300 hover:bg-slate-800/80"
                }`}
              >
                <div className="flex items-center gap-2.5">
                  <span className="font-mono font-semibold text-cyan-300">{item.symbol}</span>
                  <span className="font-medium text-slate-100">{item.name}</span>
                  {item.industry && (
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-400">
                      {item.industry}
                    </span>
                  )}
                </div>
                <div className="tabular-nums flex items-center gap-2">
                  {item.latest_price !== null && (
                    <span className="text-slate-300">{formatNum(item.latest_price)}</span>
                  )}
                  {item.change_pct !== null && (
                    <span className={changeColorClass(item.change_pct)}>
                      {formatSignedPct(item.change_pct)}
                    </span>
                  )}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      <label
        className="hidden cursor-pointer items-center gap-1 rounded-lg border border-slate-800 bg-[#0B0F17] px-2.5 py-2 text-xs text-slate-400 hover:text-slate-200 md:inline-flex"
        title="跳过本地缓存，重新拉取最新行情、财务和新闻数据"
      >
        <input
          type="checkbox"
          checked={forceRefresh}
          onChange={(e) => setForceRefresh(e.target.checked)}
          className="accent-cyan-500"
        />
        <RefreshCw className="h-3 w-3" />
        刷新
      </label>

      <label
        className="hidden cursor-pointer items-center gap-1 rounded-lg border border-slate-800 bg-[#0B0F17] px-2.5 py-2 text-xs text-slate-400 hover:text-slate-200 lg:inline-flex"
        title="仅使用纯 Python 量化指标评估，不消耗大模型 Token"
      >
        <input
          type="checkbox"
          checked={quantOnly}
          onChange={(e) => setQuantOnly(e.target.checked)}
          className="accent-amber-500"
        />
        <Zap className="h-3 w-3" />
        纯量化
      </label>

      {analyzing ? (
        <button
          type="button"
          onClick={onCancel}
          className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-rose-500/50 bg-rose-500/15 px-3.5 py-2 text-sm font-semibold text-rose-300 transition hover:bg-rose-500/25"
        >
          <Square className="h-3.5 w-3.5 fill-current" />
          取消
        </button>
      ) : (
        <button
          type="button"
          disabled={!query.trim()}
          onClick={triggerSubmit}
          className="shrink-0 rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 px-4 py-2 text-sm font-semibold text-white shadow-md shadow-cyan-950/50 transition hover:from-cyan-400 hover:to-blue-500 disabled:cursor-not-allowed disabled:opacity-50"
        >
          开始分析
        </button>
      )}
    </div>
  );
}
