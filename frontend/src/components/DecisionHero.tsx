import { useMemo } from "react";
import type * as echarts from "echarts";
import {
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Download,
  Flame,
  Info,
  Loader2,
  RefreshCw,
  Scale,
  ShieldAlert,
  Sparkles,
  Target,
} from "lucide-react";
import type {
  DataCompleteness,
  DimensionAnalysis,
  InvestmentAdvice,
  QuoteSnapshot,
  StockIdentity,
} from "../types";
import {
  changeColorClass,
  formatNum,
  formatSignedPct,
  ratingStyle,
  scoreColor,
} from "../utils/format";
import { EChartBox } from "./EChartBox";

interface DecisionHeroProps {
  stock: StockIdentity;
  quote: QuoteSnapshot;
  completeness: DataCompleteness;
  dimensions: Record<string, DimensionAnalysis>;
  advice: InvestmentAdvice | null;
  analysisMode: "llm" | "quant_only";
  llmModel?: string;
  createdAt?: string;
  analyzing?: boolean;
  onOpenSettings: () => void;
  onReanalyze?: () => void;
  onExportMarkdown?: () => void;
}

export function DecisionHero({
  stock,
  quote,
  completeness,
  dimensions,
  advice,
  analysisMode,
  llmModel,
  createdAt,
  analyzing,
  onOpenSettings,
  onReanalyze,
  onExportMarkdown,
}: DecisionHeroProps) {
  const radarOption = useMemo<echarts.EChartsOption>(() => {
    const vals = [
      dimensions.fundamental?.score ?? 0,
      dimensions.technical?.score ?? 0,
      dimensions.capital?.score ?? 0,
      dimensions.news?.score ?? 0,
    ];
    return {
      backgroundColor: "transparent",
      radar: {
        radius: "66%",
        indicator: [
          { name: "基本面", max: 100 },
          { name: "技术面", max: 100 },
          { name: "资金面", max: 100 },
          { name: "消息面", max: 100 },
        ],
        axisName: { color: "#94A3B8", fontSize: 11 },
        splitNumber: 4,
        splitLine: { lineStyle: { color: "#1E293B" } },
        splitArea: { areaStyle: { color: ["rgba(15,23,42,0.4)", "rgba(30,41,59,0.2)"] } },
        axisLine: { lineStyle: { color: "#1E293B" } },
      },
      series: [
        {
          type: "radar",
          data: [
            {
              value: vals,
              name: "四维评分",
              symbol: "circle",
              symbolSize: 5,
              lineStyle: { color: "#38BDF8", width: 2 },
              itemStyle: { color: "#38BDF8" },
              areaStyle: { color: "rgba(56, 189, 248, 0.2)" },
            },
          ],
        },
      ],
    };
  }, [dimensions]);

  const kp = advice?.key_price_levels;
  const priceRuler = useMemo(() => {
    if (!kp || !kp.current_price) return null;
    const pts = [
      kp.stop_loss_ref ?? kp.current_price * 0.9,
      ...(kp.support_zone ?? []),
      kp.current_price,
      ...(kp.resistance_zone ?? []),
    ].filter((x) => typeof x === "number" && x > 0);
    const minP = Math.min(...pts) * 0.98;
    const maxP = Math.max(...pts) * 1.02;
    const span = Math.max(maxP - minP, 0.01);
    const pos = (v: number) => Math.max(2, Math.min(98, ((v - minP) / span) * 100));
    return { minP, maxP, pos };
  }, [kp]);

  const rStyle = advice ? ratingStyle(advice.rating) : null;
  const chgColor = changeColorClass(quote.change_pct);

  return (
    <div className="space-y-4">
      {/* Stock Quote Banner */}
      <div className="rounded-xl border border-slate-800/90 bg-[#111724] p-5">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-2xl font-bold tracking-tight text-white">{stock.name}</h1>
              <span className="rounded-md border border-slate-700 bg-slate-800/80 px-2 py-0.5 font-mono text-xs text-cyan-300">
                {stock.ts_code}
              </span>
              {stock.industry && (
                <span className="rounded-md bg-slate-800/70 px-2 py-0.5 text-xs text-slate-300">
                  {stock.industry}
                </span>
              )}
              <span
                className={`rounded-md border px-2 py-0.5 text-xs ${
                  completeness.score >= 80
                    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                    : "border-amber-500/30 bg-amber-500/10 text-amber-300"
                }`}
                title={completeness.notes.join("；") || "核心数据完整"}
              >
                数据完整度 {completeness.score}%
              </span>

              {!analyzing && (
                <div className="flex items-center gap-1.5">
                  {onReanalyze && (
                    <button
                      type="button"
                      onClick={onReanalyze}
                      className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800/80 px-2 py-0.5 text-xs text-slate-300 transition hover:border-cyan-500/50 hover:text-cyan-200"
                      title="跳过缓存重新抓取最新数据并重跑分析"
                    >
                      <RefreshCw className="h-3 w-3" />
                      刷新重算
                    </button>
                  )}
                  {onExportMarkdown && advice && (
                    <button
                      type="button"
                      onClick={onExportMarkdown}
                      className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-800/80 px-2 py-0.5 text-xs text-slate-300 transition hover:border-cyan-500/50 hover:text-cyan-200"
                      title="导出完整 Markdown 投研报告"
                    >
                      <Download className="h-3 w-3" />
                      导出 MD
                    </button>
                  )}
                </div>
              )}
            </div>

            <div className="mt-3 flex flex-wrap items-baseline gap-4">
              <span className={`tabular-nums text-3xl font-bold ${chgColor}`}>
                {formatNum(quote.price)}
              </span>
              <span className={`tabular-nums text-sm font-semibold ${chgColor}`}>
                {quote.change_amount !== null && quote.change_amount !== undefined
                  ? `${quote.change_amount > 0 ? "+" : ""}${quote.change_amount.toFixed(2)}`
                  : "--"}{" "}
                ({formatSignedPct(quote.change_pct)})
              </span>
              <span className="text-xs text-slate-500">
                交易日 {quote.trade_date || "--"} · 数据源 {quote.source || "multi"}
                {createdAt ? ` · 报告生成 ${createdAt}` : ""}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-x-6 gap-y-2 rounded-lg border border-slate-800/80 bg-[#0B0F17]/70 px-4 py-2.5 text-xs sm:grid-cols-6">
            <div>
              <div className="text-slate-500">市盈率 TTM</div>
              <div className="tabular-nums mt-0.5 font-semibold text-slate-200">
                {formatNum(quote.pe_ttm)}
              </div>
            </div>
            <div>
              <div className="text-slate-500">市净率 PB</div>
              <div className="tabular-nums mt-0.5 font-semibold text-slate-200">
                {formatNum(quote.pb)}
              </div>
            </div>
            <div>
              <div className="text-slate-500">总市值</div>
              <div className="tabular-nums mt-0.5 font-semibold text-slate-200">
                {quote.total_market_cap ? `${quote.total_market_cap.toFixed(1)}亿` : "--"}
              </div>
            </div>
            <div>
              <div className="text-slate-500">换手率</div>
              <div className="tabular-nums mt-0.5 font-semibold text-slate-200">
                {formatNum(quote.turnover_rate, 2, "%")}
              </div>
            </div>
            <div>
              <div className="text-slate-500">52周最高</div>
              <div className="tabular-nums mt-0.5 font-semibold text-red-400">
                {formatNum(quote.high_52w)}
              </div>
            </div>
            <div>
              <div className="text-slate-500">52周最低</div>
              <div className="tabular-nums mt-0.5 font-semibold text-emerald-400">
                {formatNum(quote.low_52w)}
              </div>
            </div>
          </div>
        </div>

        {/* Notice if quant_only mode or partial data notes */}
        {(analysisMode === "quant_only" || completeness.notes.length > 0) && (
          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/25 bg-amber-500/8 px-3 py-2 text-xs text-amber-200/90">
            <div className="flex items-center gap-2">
              <Info className="h-3.5 w-3.5 shrink-0 text-amber-400" />
              <span>
                {analysisMode === "quant_only"
                  ? "当前为纯量化基准模式（未配置 LLM API Key 或已开启快速模式）。"
                  : ""}
                {completeness.notes.length > 0 ? ` 数据提示：${completeness.notes.join("；")}` : ""}
              </span>
            </div>
            {analysisMode === "quant_only" && (
              <button
                type="button"
                onClick={onOpenSettings}
                className="rounded border border-amber-400/40 bg-amber-500/15 px-2.5 py-0.5 text-amber-200 transition hover:bg-amber-500/25"
              >
                配置大模型 API Key →
              </button>
            )}
          </div>
        )}
      </div>

      {/* Investment Advice Cockpit */}
      {!advice && analyzing && (
        <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
          <div className="space-y-4 rounded-xl border border-slate-800/90 bg-[#111724] p-5 xl:col-span-8">
            <div className="flex items-center gap-3 text-xs text-cyan-400">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>正在等待五维分析师完成后由首席策略师合成综合评级、分周期策略与价位标尺...</span>
            </div>
            <div className="space-y-2.5 animate-pulse">
              <div className="h-5 w-2/3 rounded bg-slate-800/80" />
              <div className="h-14 w-full rounded-lg bg-slate-800/50" />
              <div className="h-12 w-full rounded-lg bg-slate-800/40" />
              <div className="grid grid-cols-3 gap-3">
                <div className="h-20 rounded-lg bg-slate-800/50" />
                <div className="h-20 rounded-lg bg-slate-800/50" />
                <div className="h-20 rounded-lg bg-slate-800/50" />
              </div>
            </div>
          </div>
          <div className="rounded-xl border border-slate-800/90 bg-[#111724] p-4 xl:col-span-4">
            <h3 className="mb-1 text-xs font-semibold text-slate-300">四维度能力雷达（实时填充中）</h3>
            <EChartBox option={radarOption} height={195} />
          </div>
        </div>
      )}

      {advice && rStyle && (
        <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
          {/* Left 8 cols: Score, Verdict, Price Levels, Horizon Strategies */}
          <div className="space-y-4 rounded-xl border border-slate-800/90 bg-[#111724] p-5 xl:col-span-8">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-slate-800/80 pb-4">
              <div className="flex items-center gap-4">
                <div className="flex h-16 w-16 flex-col items-center justify-center rounded-xl border border-slate-700/80 bg-[#0B0F17]">
                  <span
                    className="tabular-nums text-2xl font-extrabold"
                    style={{ color: scoreColor(advice.overall_score) }}
                  >
                    {advice.overall_score}
                  </span>
                  <span className="text-[10px] text-slate-500">综合评分</span>
                </div>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`rounded-md border px-2.5 py-0.5 text-sm font-bold ${rStyle.bg} ${rStyle.text} ${rStyle.border}`}
                    >
                      {advice.rating}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded bg-slate-800/80 px-2 py-0.5 text-[11px] text-slate-400">
                      <Sparkles className="h-3 w-3 text-cyan-400" />
                      {analysisMode === "llm" ? `AI 多维协同 · ${llmModel}` : "量化基准引擎"}
                    </span>
                  </div>
                  <p className="mt-1.5 text-base font-semibold text-slate-100">
                    {advice.one_line_verdict}
                  </p>
                </div>
              </div>
            </div>

            <p className="text-sm leading-relaxed text-slate-300">{advice.executive_summary}</p>

            {/* Cross-Validation */}
            <div className="rounded-lg border border-cyan-500/20 bg-cyan-950/20 p-3.5">
              <div className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-cyan-300">
                <Scale className="h-3.5 w-3.5" />
                多维度交叉验证（共振与背离）
              </div>
              <p className="text-xs leading-relaxed text-slate-300">{advice.cross_validation}</p>
            </div>

            {/* Key Price Levels Visual Ruler */}
            {kp && priceRuler && (
              <div className="rounded-lg border border-slate-800 bg-[#0B0F17]/80 p-3.5">
                <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-200">
                    <Target className="h-3.5 w-3.5 text-amber-400" />
                    关键参考价位标尺（技术面与 ATR 锚定）
                  </span>
                  <div className="tabular-nums flex flex-wrap gap-3 text-xs">
                    {kp.stop_loss_ref && (
                      <span className="inline-flex items-center gap-1 text-rose-400">
                        <span className="h-2 w-2 rounded-full bg-rose-500" />
                        止损 {kp.stop_loss_ref.toFixed(2)}
                        <span className="text-[10px] opacity-80">
                          ({formatSignedPct(((kp.stop_loss_ref - kp.current_price) / kp.current_price) * 100, 1)})
                        </span>
                      </span>
                    )}
                    {kp.support_zone.length === 2 && (
                      <span className="inline-flex items-center gap-1 text-emerald-400">
                        <span className="h-2 w-2 rounded-full bg-emerald-500" />
                        支撑 {kp.support_zone[0].toFixed(2)}~{kp.support_zone[1].toFixed(2)}
                        <span className="text-[10px] opacity-80">
                          ({formatSignedPct(((kp.support_zone[1] - kp.current_price) / kp.current_price) * 100, 1)})
                        </span>
                      </span>
                    )}
                    <span className="inline-flex items-center gap-1 font-semibold text-cyan-300">
                      <span className="h-2 w-2 rounded-full bg-cyan-400" />
                      现价 {kp.current_price.toFixed(2)}
                    </span>
                    {kp.resistance_zone.length === 2 && (
                      <span className="inline-flex items-center gap-1 text-amber-300">
                        <span className="h-2 w-2 rounded-full bg-amber-400" />
                        压力 {kp.resistance_zone[0].toFixed(2)}~{kp.resistance_zone[1].toFixed(2)}
                        <span className="text-[10px] opacity-80">
                          ({formatSignedPct(((kp.resistance_zone[0] - kp.current_price) / kp.current_price) * 100, 1)})
                        </span>
                      </span>
                    )}
                  </div>
                </div>

                <div className="relative my-3 h-3 rounded-full bg-slate-800/90">
                  {kp.support_zone.length === 2 && (
                    <div
                      className="absolute top-0 h-3 rounded bg-emerald-500/35"
                      style={{
                        left: `${priceRuler.pos(kp.support_zone[0])}%`,
                        width: `${Math.max(
                          2,
                          priceRuler.pos(kp.support_zone[1]) - priceRuler.pos(kp.support_zone[0])
                        )}%`,
                      }}
                    />
                  )}
                  {kp.resistance_zone.length === 2 && (
                    <div
                      className="absolute top-0 h-3 rounded bg-amber-500/35"
                      style={{
                        left: `${priceRuler.pos(kp.resistance_zone[0])}%`,
                        width: `${Math.max(
                          2,
                          priceRuler.pos(kp.resistance_zone[1]) -
                            priceRuler.pos(kp.resistance_zone[0])
                        )}%`,
                      }}
                    />
                  )}
                  {kp.stop_loss_ref && (
                    <div
                      className="absolute -top-1 h-5 w-0.5 bg-rose-500"
                      style={{ left: `${priceRuler.pos(kp.stop_loss_ref)}%` }}
                      title={`风控止损参考：${kp.stop_loss_ref}`}
                    />
                  )}
                  <div
                    className="absolute -top-1.5 h-6 w-1.5 -translate-x-1/2 rounded-full bg-cyan-400 shadow shadow-cyan-400/60"
                    style={{ left: `${priceRuler.pos(kp.current_price)}%` }}
                    title={`当前价：${kp.current_price}`}
                  />
                </div>
                {kp.note && <p className="text-[11px] text-slate-400">{kp.note}</p>}
              </div>
            )}

            {/* Horizon Strategies */}
            <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
              {advice.horizon_strategies.map((hs, idx) => (
                <div
                  key={idx}
                  className="rounded-lg border border-slate-800 bg-[#0D131F] p-3 transition hover:border-slate-700"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-medium text-slate-400">{hs.horizon}</span>
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-xs font-semibold text-cyan-300">
                      {hs.action}
                    </span>
                  </div>
                  <p className="mt-2 text-xs leading-relaxed text-slate-300">{hs.rationale}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Right 4 cols: Radar + Bull/Bear + Catalysts/Risks */}
          <div className="flex flex-col gap-4 xl:col-span-4">
            <div className="rounded-xl border border-slate-800/90 bg-[#111724] p-4">
              <h3 className="mb-1 text-xs font-semibold text-slate-300">四维度能力雷达</h3>
              <EChartBox option={radarOption} height={195} />
              <div className="mt-1 grid grid-cols-4 gap-1.5 text-center text-xs">
                {(
                  [
                    ["fundamental", "基本面"],
                    ["technical", "技术面"],
                    ["capital", "资金面"],
                    ["news", "消息面"],
                  ] as const
                ).map(([key, name]) => {
                  const s = dimensions[key]?.score;
                  return (
                    <div key={key} className="rounded bg-[#0B0F17] py-1.5">
                      <div className="text-[11px] text-slate-500">{name}</div>
                      <div
                        className="tabular-nums font-bold"
                        style={{ color: s !== undefined ? scoreColor(s) : "#64748B" }}
                      >
                        {s ?? "--"}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="flex-1 space-y-3 rounded-xl border border-slate-800/90 bg-[#111724] p-4 text-xs">
              <div>
                <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-red-400">
                  <ArrowUpRight className="h-3.5 w-3.5" />
                  核心看多论据
                </div>
                <ul className="space-y-1 text-slate-300">
                  {advice.bull_points.map((p, i) => (
                    <li key={i} className="flex gap-1.5">
                      <span className="text-red-400">•</span>
                      <span>{p}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="border-t border-slate-800/80 pt-2.5">
                <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-emerald-400">
                  <ArrowDownRight className="h-3.5 w-3.5" />
                  核心压制与分歧
                </div>
                <ul className="space-y-1 text-slate-300">
                  {advice.bear_points.map((p, i) => (
                    <li key={i} className="flex gap-1.5">
                      <span className="text-emerald-400">•</span>
                      <span>{p}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* Catalysts & Risks Footer Strip */}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:col-span-12">
            <div className="rounded-xl border border-slate-800/90 bg-[#111724] p-4 text-xs">
              <div className="mb-2 flex items-center gap-1.5 font-semibold text-amber-300">
                <Flame className="h-4 w-4" />
                未来核心观察催化剂
              </div>
              <ul className="space-y-1.5 text-slate-300">
                {advice.catalysts.map((c, i) => (
                  <li key={i} className="flex gap-2">
                    <span className="font-mono text-amber-400/80">0{i + 1}</span>
                    <span>{c}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-slate-800/90 bg-[#111724] p-4 text-xs">
              <div className="mb-2 flex items-center gap-1.5 font-semibold text-rose-400">
                <ShieldAlert className="h-4 w-4" />
                关键风险警示
              </div>
              <ul className="space-y-1.5 text-slate-300">
                {advice.risk_warnings.map((w, i) => (
                  <li key={i} className="flex gap-2">
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-400/80" />
                    <span>{w}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
