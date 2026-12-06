import { ExternalLink, Loader2 } from "lucide-react";
import type {
  CapitalMetrics,
  DimensionAnalysis,
  FundamentalMetrics,
  NewsItem,
  TechnicalMetrics,
} from "../types";
import {
  formatNum,
  formatSignedPct,
  formatWanOrYi,
  scoreColor,
  stanceStyle,
} from "../utils/format";

interface DimensionCardProps {
  dimKey: "fundamental" | "technical" | "capital" | "news";
  analysis?: DimensionAnalysis;
  fundamental: FundamentalMetrics;
  technical: TechnicalMetrics;
  capital: CapitalMetrics;
  newsItems: NewsItem[];
  loading?: boolean;
}

const DEFAULT_TITLES = {
  fundamental: "基本面与估值分析",
  technical: "技术面与量价形态",
  capital: "资金面与筹码结构",
  news: "消息面与舆情催化",
};

export function DimensionCard({
  dimKey,
  analysis,
  fundamental,
  technical,
  capital,
  newsItems,
  loading,
}: DimensionCardProps) {
  const title = analysis?.title || DEFAULT_TITLES[dimKey];

  const quantPills = (): Array<{ label: string; value: string }> => {
    if (dimKey === "fundamental") {
      return [
        { label: "PE(TTM)", value: formatNum(fundamental.pe_ttm) },
        {
          label: "PE 3年分位",
          value:
            fundamental.pe_percentile_3y !== null
              ? `${fundamental.pe_percentile_3y.toFixed(0)}%`
              : "--",
        },
        { label: "ROE", value: formatNum(fundamental.roe, 1, "%") },
        { label: "毛利率", value: formatNum(fundamental.gross_margin, 1, "%") },
        { label: "营收同比", value: formatSignedPct(fundamental.revenue_yoy, 1) },
        { label: "净利同比", value: formatSignedPct(fundamental.net_profit_yoy, 1) },
      ];
    }
    if (dimKey === "technical") {
      return [
        { label: "均线结构", value: technical.ma_alignment },
        { label: "MACD", value: technical.macd_signal },
        { label: "RSI(6/12)", value: `${formatNum(technical.rsi6, 0)} / ${formatNum(technical.rsi12, 0)}` },
        { label: "KDJ", value: technical.kdj_state },
        { label: "近20日涨幅", value: formatSignedPct(technical.return_20d_pct, 1) },
        { label: "5日量比", value: formatNum(technical.volume_ratio_5d, 2) },
      ];
    }
    if (dimKey === "capital") {
      return [
        { label: "5日主力净流", value: formatWanOrYi(capital.main_net_5d) },
        { label: "10日主力净流", value: formatWanOrYi(capital.main_net_10d) },
        { label: "20日主力净流", value: formatWanOrYi(capital.main_net_20d) },
        { label: "5日均换手", value: formatNum(capital.turnover_5d_avg, 2, "%") },
        {
          label: "融资余额",
          value: capital.margin_balance !== null ? `${capital.margin_balance.toFixed(2)}亿` : "--",
        },
        { label: "近30日龙虎榜", value: `${capital.dragon_tiger_count_30d} 次` },
      ];
    }
    return [
      { label: "资讯/公告数", value: `${newsItems.length} 条` },
      {
        label: "正面条目",
        value: `${newsItems.filter((n) => n.sentiment === "positive").length} 条`,
      },
      {
        label: "负面条目",
        value: `${newsItems.filter((n) => n.sentiment === "negative").length} 条`,
      },
    ];
  };

  return (
    <div className="flex flex-col rounded-xl border border-slate-800/90 bg-[#111724] p-5">
      {/* Header */}
      <div className="mb-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <h3 className="text-base font-semibold text-white">{title}</h3>
          {analysis && (
            <span
              className={`rounded border px-2 py-0.5 text-xs font-medium ${stanceStyle(
                analysis.stance
              )}`}
            >
              {analysis.stance}
            </span>
          )}
          {analysis && (
            <span className="text-[11px] text-slate-500">置信度：{analysis.confidence}</span>
          )}
        </div>

        {analysis ? (
          <div className="flex items-center gap-2">
            <div className="h-2 w-16 overflow-hidden rounded-full bg-slate-800">
              <div
                className="h-full rounded-full"
                style={{
                  width: `${analysis.score}%`,
                  backgroundColor: scoreColor(analysis.score),
                }}
              />
            </div>
            <span
              className="tabular-nums text-lg font-bold"
              style={{ color: scoreColor(analysis.score) }}
            >
              {analysis.score}
            </span>
          </div>
        ) : loading ? (
          <span className="inline-flex items-center gap-1.5 text-xs text-cyan-400">
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
            AI 解读中...
          </span>
        ) : null}
      </div>

      {/* Quant Strip */}
      <div className="mb-3.5 grid grid-cols-2 gap-2 rounded-lg border border-slate-800/80 bg-[#0B0F17]/80 p-2.5 sm:grid-cols-3">
        {quantPills().map((p) => (
          <div key={p.label} className="min-w-0">
            <div className="truncate text-[11px] text-slate-500">{p.label}</div>
            <div className="tabular-nums truncate text-xs font-semibold text-slate-200">
              {p.value}
            </div>
          </div>
        ))}
      </div>

      {/* LLM Analysis Content */}
      {analysis ? (
        <div className="flex-1 space-y-3 text-xs">
          <p className="rounded-lg bg-slate-900/70 p-3 text-[13px] font-medium leading-relaxed text-slate-200">
            {analysis.summary}
          </p>

          {analysis.key_tags.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {analysis.key_tags.map((t, i) => (
                <span
                  key={i}
                  className="rounded-md border border-slate-700/80 bg-slate-800/60 px-2 py-0.5 text-[11px] text-slate-300"
                >
                  #{t}
                </span>
              ))}
            </div>
          )}

          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            <div className="rounded-lg border border-red-500/15 bg-red-950/10 p-2.5">
              <div className="mb-1 font-semibold text-red-400">积极信号</div>
              <ul className="space-y-1 text-slate-300">
                {analysis.highlights.map((h, i) => (
                  <li key={i}>• {h}</li>
                ))}
              </ul>
            </div>
            <div className="rounded-lg border border-emerald-500/15 bg-emerald-950/10 p-2.5">
              <div className="mb-1 font-semibold text-emerald-400">关注风险</div>
              <ul className="space-y-1 text-slate-300">
                {analysis.risks.map((r, i) => (
                  <li key={i}>• {r}</li>
                ))}
              </ul>
            </div>
          </div>

          <p className="leading-relaxed text-slate-300/95">{analysis.detailed_analysis}</p>
        </div>
      ) : (
        <div className="flex flex-1 items-center justify-center py-8 text-xs text-slate-500">
          等待该维度 AI 分析师返回结构化研判...
        </div>
      )}

      {/* News & Announcements List inside News Card */}
      {dimKey === "news" && newsItems.length > 0 && (
        <div className="mt-4 border-t border-slate-800/80 pt-3">
          <div className="mb-2 text-xs font-semibold text-slate-300">最新新闻与公司公告</div>
          <div className="max-h-56 space-y-1.5 overflow-y-auto pr-1">
            {newsItems.map((item, idx) => {
              const badge =
                item.sentiment === "positive"
                  ? "bg-red-500/15 text-red-400 border-red-500/30"
                  : item.sentiment === "negative"
                    ? "bg-emerald-500/15 text-emerald-400 border-emerald-500/30"
                    : "bg-slate-700/40 text-slate-400 border-slate-600/40";
              const badgeText =
                item.sentiment === "positive"
                  ? "利好"
                  : item.sentiment === "negative"
                    ? "利空"
                    : "中性";
              return (
                <div
                  key={idx}
                  className="flex items-start justify-between gap-2 rounded-lg border border-slate-800/70 bg-[#0B0F17]/70 px-2.5 py-2 text-xs"
                >
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center gap-1.5">
                      <span className={`shrink-0 rounded border px-1.5 py-0.5 text-[10px] leading-none ${badge}`}>
                        {badgeText}
                      </span>
                      <span className="shrink-0 rounded bg-slate-800 px-1.5 py-0.5 text-[10px] leading-none text-slate-400">
                        {item.category === "announcement"
                          ? "公告"
                          : item.category === "web_search"
                            ? "全网"
                            : "资讯"}
                      </span>
                      {item.url ? (
                        <a
                          href={item.url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex min-w-0 items-center gap-1 truncate font-medium text-slate-200 hover:text-cyan-300"
                        >
                          <span className="truncate">{item.title}</span>
                          <ExternalLink className="h-3 w-3 shrink-0 opacity-60" />
                        </a>
                      ) : (
                        <span className="truncate font-medium text-slate-200">{item.title}</span>
                      )}
                    </div>
                    <div className="mt-0.5 text-[10px] text-slate-500">
                      {item.source} · {item.published_at || "近期"}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
