import { useMemo, useState } from "react";
import type * as echarts from "echarts";
import {
  ArrowUpRight,
  Award,
  BellRing,
  Briefcase,
  Building2,
  CalendarClock,
  ChevronDown,
  ChevronUp,
  Cpu,
  Eye,
  FileText,
  Globe2,
  Loader2,
  Rocket,
  Shield,
  TrendingUp,
  Trophy,
} from "lucide-react";
import type { BusinessDeepDive, BusinessProfile, UpcomingEventAlert } from "../types";
import { formatNum, formatSignedPct } from "../utils/format";
import { EChartBox } from "./EChartBox";

interface BusinessAndEventsSectionProps {
  profile?: BusinessProfile;
  insight?: BusinessDeepDive | null;
  loading?: boolean;
  onSelectPeer?: (symbol: string) => void;
}

function categoryBadgeClass(cat: UpcomingEventAlert["category"]): string {
  switch (cat) {
    case "地缘与贸易政策":
      return "border-rose-500/40 bg-rose-500/15 text-rose-300";
    case "产业链资本开支":
      return "border-amber-500/40 bg-amber-500/15 text-amber-300";
    case "国内政策与监管":
      return "border-purple-500/40 bg-purple-500/15 text-purple-300";
    case "行业技术与周期":
      return "border-cyan-500/40 bg-cyan-500/15 text-cyan-300";
    default:
      return "border-slate-600 bg-slate-800 text-slate-300";
  }
}

function impactBadgeClass(dir: UpcomingEventAlert["impact_direction"]): string {
  switch (dir) {
    case "潜在利好":
      return "border-red-500/35 bg-red-500/15 text-red-300";
    case "潜在利空":
      return "border-emerald-500/35 bg-emerald-500/15 text-emerald-300";
    default:
      return "border-amber-500/35 bg-amber-500/10 text-amber-200";
  }
}

function flagshipTagClass(tag: string): string {
  if (tag === "技术含量最高") return "border-cyan-500/45 bg-cyan-500/15 text-cyan-300";
  if (tag === "利润率最高") return "border-amber-500/45 bg-amber-500/15 text-amber-300";
  return "border-purple-500/45 bg-purple-500/15 text-purple-200";
}

export function BusinessAndEventsSection({
  profile,
  insight,
  loading,
  onSelectPeer,
}: BusinessAndEventsSectionProps) {
  const [showReview, setShowReview] = useState(false);
  const [showCompetitiveness, setShowCompetitiveness] = useState(false);

  const segments = profile?.revenue_segments ?? [];
  const regions = profile?.region_segments ?? [];
  const competitiveness = profile?.core_competitiveness ?? [];
  const industryRank = profile?.industry_rank ?? null;
  const researchReports = profile?.research_reports ?? [];
  const flagshipProducts = insight?.flagship_products ?? [];

  const segmentOption = useMemo<echarts.EChartsOption>(() => {
    const top = segments.slice(0, 6).reverse();
    return {
      backgroundColor: "transparent",
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        backgroundColor: "rgba(15, 23, 42, 0.95)",
        borderColor: "#334155",
        textStyle: { color: "#E2E8F0", fontSize: 12 },
      },
      grid: { left: 10, right: 44, top: 8, bottom: 8, containLabel: true },
      xAxis: {
        type: "value",
        max: 100,
        axisLabel: { color: "#64748B", fontSize: 10, formatter: "{value}%" },
        splitLine: { lineStyle: { color: "#1E293B", type: "dashed" } },
      },
      yAxis: {
        type: "category",
        data: top.map((s) => (s.name.length > 14 ? `${s.name.slice(0, 14)}…` : s.name)),
        axisLine: { lineStyle: { color: "#1E293B" } },
        axisLabel: { color: "#CBD5E1", fontSize: 11 },
      },
      series: [
        {
          name: "营收占比(%)",
          type: "bar",
          barMaxWidth: 16,
          data: top.map((s) => ({
            value: s.revenue_ratio_pct ?? 0,
            itemStyle: {
              color: (s.yoy_growth_pct ?? 0) >= 20 ? "#F59E0B" : "#38BDF8",
              borderRadius: [0, 4, 4, 0],
            },
          })),
          label: {
            show: true,
            position: "right",
            color: "#94A3B8",
            fontSize: 10,
            formatter: "{c}%",
          },
        },
      ],
    };
  }, [segments]);

  const hasAnyData =
    Boolean(insight) ||
    segments.length > 0 ||
    Boolean(profile?.management_review) ||
    Boolean(profile?.company_intro);

  if (!hasAnyData && !loading) {
    return null;
  }

  return (
    <section className="space-y-4">
      {/* Flagship Crown-Jewel Products Deep-Dive Banner */}
      {flagshipProducts.length > 0 && (
        <div className="rounded-xl border border-purple-500/30 bg-gradient-to-br from-[#13192B] via-[#111724] to-[#121728] p-5">
          <div className="mb-3.5 flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/90 pb-3">
            <div className="flex items-center gap-2">
              <Award className="h-4 w-4 text-purple-400" />
              <h2 className="text-base font-semibold text-white">
                王牌核心产品深度剖析 · 技术水平、利润率与国内外竞争地位
              </h2>
            </div>
            {profile?.sub_industry && (
              <span className="rounded-md border border-purple-500/30 bg-purple-500/10 px-2.5 py-0.5 text-[11px] text-purple-200">
                细分赛道：{profile.sub_industry}
              </span>
            )}
          </div>

          <div className="space-y-4">
            {flagshipProducts.map((prod, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-slate-800/90 bg-[#0B101B]/90 p-4 text-xs"
              >
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-bold text-white">{prod.product_name}</span>
                    <span
                      className={`rounded border px-2 py-0.5 text-[11px] font-semibold ${flagshipTagClass(
                        prod.tag
                      )}`}
                    >
                      {prod.tag}
                    </span>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                  <div className="rounded-lg border border-slate-800/80 bg-[#111827]/70 p-3">
                    <div className="mb-1 flex items-center gap-1.5 font-semibold text-cyan-300">
                      <Cpu className="h-3.5 w-3.5" />
                      技术水平与核心壁垒
                    </div>
                    <p className="leading-relaxed text-slate-300">{prod.tech_level_detail}</p>
                  </div>

                  <div className="rounded-lg border border-slate-800/80 bg-[#111827]/70 p-3">
                    <div className="mb-1 flex items-center gap-1.5 font-semibold text-amber-300">
                      <TrendingUp className="h-3.5 w-3.5" />
                      毛利率与盈利能力剖析
                    </div>
                    <p className="leading-relaxed text-slate-300">
                      {prod.gross_margin_and_profitability}
                    </p>
                  </div>

                  <div className="rounded-lg border border-red-500/20 bg-red-950/10 p-3">
                    <div className="mb-1 flex items-center gap-1.5 font-semibold text-red-300">
                      <Trophy className="h-3.5 w-3.5" />
                      国内同类产品地位与市占率
                    </div>
                    <p className="leading-relaxed text-slate-200">
                      {prod.domestic_position_and_share}
                    </p>
                  </div>

                  <div className="rounded-lg border border-purple-500/20 bg-purple-950/15 p-3">
                    <div className="mb-1 flex items-center gap-1.5 font-semibold text-purple-300">
                      <Globe2 className="h-3.5 w-3.5" />
                      全球地位与对标国际龙头
                    </div>
                    <p className="leading-relaxed text-slate-200">
                      {prod.global_position_and_benchmarks}
                    </p>
                  </div>
                </div>

                {prod.key_customers_and_moat && (
                  <div className="mt-2.5 flex items-start gap-1.5 rounded-lg bg-slate-900/80 px-3 py-2 text-[11px] text-slate-300">
                    <Building2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan-400" />
                    <span>
                      <strong className="text-slate-200">头部客户验证与护城河：</strong>
                      {prod.key_customers_and_moat}
                    </span>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main Split: Left Business & Peers, Right Upcoming Event Alerts */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Left 7 cols */}
        <div className="space-y-4 rounded-xl border border-slate-800/90 bg-[#111724] p-5 xl:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
            <div className="flex items-center gap-2">
              <Briefcase className="h-4 w-4 text-cyan-400" />
              <h2 className="text-base font-semibold text-white">
                主营业务拆解、高增长引擎与同业对标
              </h2>
            </div>
            {profile?.revenue_segments_period && (
              <span className="text-[11px] text-slate-500">
                细拆口径：{profile.revenue_segments_period}
              </span>
            )}
          </div>

          {loading && !insight ? (
            <div className="flex items-center gap-2 py-4 text-xs text-cyan-400">
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>AI 产业分析师正在深挖王牌产品地位、高增长业务进展与关键事件节点...</span>
            </div>
          ) : insight ? (
            <>
              <p className="rounded-lg bg-slate-900/70 p-3 text-xs leading-relaxed text-slate-200">
                {insight.overview}
              </p>

              {/* High-Growth Businesses */}
              {insight.high_growth_businesses.length > 0 && (
                <div className="space-y-2.5">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-300">
                    <Rocket className="h-3.5 w-3.5" />
                    高增长 / 第二曲线业务
                  </div>
                  <div className="grid grid-cols-1 gap-2.5">
                    {insight.high_growth_businesses.map((biz, idx) => (
                      <div
                        key={idx}
                        className="rounded-lg border border-amber-500/25 bg-amber-950/15 p-3 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-amber-200">{biz.name}</span>
                            {biz.development_stage && (
                              <span className="rounded border border-amber-500/35 bg-amber-500/15 px-1.5 py-0.5 text-[10px] leading-none text-amber-300">
                                {biz.development_stage}
                              </span>
                            )}
                          </div>
                          {biz.revenue_share_hint && (
                            <span className="tabular-nums text-[11px] font-medium text-amber-300/90">
                              {biz.revenue_share_hint}
                            </span>
                          )}
                        </div>
                        <p className="mt-1.5 leading-relaxed text-slate-200/95">
                          {biz.current_status}
                        </p>
                        {biz.growth_drivers_and_risks && (
                          <p className="mt-1.5 text-[11px] text-slate-400">
                            <span className="text-amber-300/80">驱动与瓶颈：</span>
                            {biz.growth_drivers_and_risks}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Core Businesses */}
              {insight.core_businesses.length > 0 && (
                <div className="space-y-2.5">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-cyan-300">
                    <Shield className="h-3.5 w-3.5" />
                    主营核心压舱石业务
                  </div>
                  <div className="grid grid-cols-1 gap-2.5">
                    {insight.core_businesses.map((biz, idx) => (
                      <div
                        key={idx}
                        className="rounded-lg border border-slate-800 bg-[#0C121E] p-3 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="font-semibold text-slate-100">{biz.name}</span>
                            {biz.development_stage && (
                              <span className="rounded border border-cyan-500/30 bg-cyan-500/10 px-1.5 py-0.5 text-[10px] leading-none text-cyan-300">
                                {biz.development_stage}
                              </span>
                            )}
                          </div>
                          {biz.revenue_share_hint && (
                            <span className="tabular-nums text-[11px] text-slate-400">
                              {biz.revenue_share_hint}
                            </span>
                          )}
                        </div>
                        <p className="mt-1.5 leading-relaxed text-slate-300">{biz.current_status}</p>
                        {biz.growth_drivers_and_risks && (
                          <p className="mt-1.5 text-[11px] text-slate-400">
                            <span className="text-cyan-400/80">壁垒与压制：</span>
                            {biz.growth_drivers_and_risks}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {insight.industry_position_and_moat && (
                <div className="rounded-lg border border-slate-800/80 bg-[#0B0F17]/70 p-3 text-xs text-slate-300">
                  <span className="font-semibold text-slate-200">整体竞争格局与护城河：</span>
                  {insight.industry_position_and_moat}
                </div>
              )}
            </>
          ) : null}

          {/* Revenue Breakdown Chart + Table */}
          {segments.length > 0 && (
            <div className="space-y-3 border-t border-slate-800/80 pt-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold text-slate-200">
                  主营收入构成（按{segments[0].category} · 橙色标注同比 ≥20% 高增长业务）
                </span>
                {regions.length > 0 && (
                  <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-400">
                    <Globe2 className="h-3.5 w-3.5 text-slate-500" />
                    {regions.slice(0, 3).map((r, i) => (
                      <span key={i} className="tabular-nums">
                        {r.name} {formatNum(r.revenue_ratio_pct, 1, "%")}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <EChartBox
                option={segmentOption}
                height={Math.max(125, Math.min(6, segments.length) * 30 + 26)}
              />

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-[11px] text-slate-500">
                      <th className="py-1.5 pr-3 font-medium">业务名称</th>
                      <th className="py-1.5 pr-3 text-right font-medium">收入(亿)</th>
                      <th className="py-1.5 pr-3 text-right font-medium">占比</th>
                      <th className="py-1.5 pr-3 text-right font-medium">毛利率</th>
                      <th className="py-1.5 text-right font-medium">同比增速</th>
                    </tr>
                  </thead>
                  <tbody className="tabular-nums divide-y divide-slate-800/60">
                    {segments.slice(0, 6).map((s, idx) => (
                      <tr key={idx} className="text-slate-300">
                        <td className="py-1.5 pr-3 font-medium text-slate-200">{s.name}</td>
                        <td className="py-1.5 pr-3 text-right">{formatNum(s.revenue_yi, 2)}</td>
                        <td className="py-1.5 pr-3 text-right">
                          {formatNum(s.revenue_ratio_pct, 1, "%")}
                        </td>
                        <td className="py-1.5 pr-3 text-right">
                          {formatNum(s.gross_margin_pct, 1, "%")}
                        </td>
                        <td
                          className={`py-1.5 text-right font-semibold ${
                            s.yoy_growth_pct === null
                              ? "text-slate-500"
                              : s.yoy_growth_pct >= 20
                                ? "text-amber-300"
                                : s.yoy_growth_pct > 0
                                  ? "text-red-400"
                                  : "text-emerald-400"
                          }`}
                        >
                          {formatSignedPct(s.yoy_growth_pct, 1)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Domestic Peer Benchmark Matrix */}
          {industryRank && (industryRank.peers.length > 0 || insight?.peer_comparison_summary) && (
            <div className="space-y-2.5 border-t border-slate-800/80 pt-3.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-semibold text-slate-200">
                  所属大类行业市值头部对标（{industryRank.report_type || "最新财报"} · 点击同行可跳转分析）
                </span>
                <div className="tabular-nums flex flex-wrap gap-1.5 text-[11px]">
                  {industryRank.total_cap_rank && (
                    <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-cyan-300">
                      市值行业第 {industryRank.total_cap_rank}
                    </span>
                  )}
                  {industryRank.revenue_rank && (
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">
                      营收第 {industryRank.revenue_rank}
                    </span>
                  )}
                  {industryRank.net_profit_rank && (
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300">
                      净利第 {industryRank.net_profit_rank}
                    </span>
                  )}
                </div>
              </div>

              {insight?.peer_comparison_summary && (
                <p className="text-xs leading-relaxed text-slate-300">
                  {insight.peer_comparison_summary}
                </p>
              )}

              {industryRank.peers.length > 0 && (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-800 text-[11px] text-slate-500">
                        <th className="py-1.5 pr-2 font-medium">同业公司</th>
                        <th className="py-1.5 pr-2 text-right font-medium">总市值(亿)</th>
                        <th className="py-1.5 pr-2 text-right font-medium">营收(亿)</th>
                        <th className="py-1.5 pr-2 text-right font-medium">净利(亿)</th>
                        <th className="py-1.5 pr-2 text-right font-medium">ROE</th>
                        <th className="py-1.5 pr-2 text-right font-medium">净利率</th>
                        <th className="py-1.5 text-right font-medium">PE(TTM)</th>
                      </tr>
                    </thead>
                    <tbody className="tabular-nums divide-y divide-slate-800/60">
                      {industryRank.peers.map((p) => (
                        <tr
                          key={p.code}
                          onClick={() => !p.is_self && onSelectPeer?.(p.code)}
                          className={
                            p.is_self
                              ? "bg-cyan-500/10 font-semibold text-cyan-200"
                              : onSelectPeer
                                ? "cursor-pointer text-slate-300 transition hover:bg-slate-800/60 hover:text-cyan-200"
                                : "text-slate-300"
                          }
                        >
                          <td className="py-1.5 pr-2">
                            <span className="inline-flex items-center gap-1">
                              {p.name}
                              {p.is_self ? (
                                <span className="rounded bg-cyan-500/20 px-1 py-0.5 text-[10px] leading-none text-cyan-300">
                                  本股
                                </span>
                              ) : onSelectPeer ? (
                                <ArrowUpRight className="h-3 w-3 opacity-50" />
                              ) : null}
                            </span>
                          </td>
                          <td className="py-1.5 pr-2 text-right">{formatNum(p.total_cap_yi, 0)}</td>
                          <td className="py-1.5 pr-2 text-right">{formatNum(p.revenue_yi, 1)}</td>
                          <td className="py-1.5 pr-2 text-right">{formatNum(p.net_profit_yi, 1)}</td>
                          <td className="py-1.5 pr-2 text-right">{formatNum(p.roe, 1, "%")}</td>
                          <td className="py-1.5 pr-2 text-right">
                            {formatNum(p.net_margin, 1, "%")}
                          </td>
                          <td className="py-1.5 text-right">{formatNum(p.pe_ttm, 1)}</td>
                        </tr>
                      ))}
                      {(industryRank.industry_avg_roe !== null ||
                        industryRank.industry_median_pe !== null) && (
                        <tr className="bg-slate-900/60 text-[11px] text-slate-400">
                          <td className="py-1.5 pr-2">行业均值/中值</td>
                          <td className="py-1.5 pr-2 text-right">--</td>
                          <td className="py-1.5 pr-2 text-right">--</td>
                          <td className="py-1.5 pr-2 text-right">--</td>
                          <td className="py-1.5 pr-2 text-right">
                            {formatNum(industryRank.industry_avg_roe, 1, "%")}
                          </td>
                          <td className="py-1.5 pr-2 text-right">
                            {formatNum(industryRank.industry_avg_net_margin, 1, "%")}
                          </td>
                          <td className="py-1.5 text-right">
                            {formatNum(industryRank.industry_median_pe, 1)}
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* Collapsible Disclosures: Core Competitiveness & Management Review & Brokerage Reports */}
          <div className="space-y-2 border-t border-slate-800/80 pt-3">
            {competitiveness.length > 0 && (
              <div>
                <button
                  type="button"
                  onClick={() => setShowCompetitiveness((v) => !v)}
                  className="flex w-full items-center justify-between text-xs font-medium text-slate-400 transition hover:text-cyan-300"
                >
                  <span>查看 F10 原文：核心竞争力与技术壁垒披露（{competitiveness.length} 条）</span>
                  {showCompetitiveness ? (
                    <ChevronUp className="h-4 w-4" />
                  ) : (
                    <ChevronDown className="h-4 w-4" />
                  )}
                </button>
                {showCompetitiveness && (
                  <div className="mt-2 max-h-60 space-y-2 overflow-y-auto rounded-lg border border-slate-800 bg-[#0B0F17] p-3 text-xs">
                    {competitiveness.map((c, idx) => (
                      <div key={idx} className="border-b border-slate-800/70 pb-2 last:border-0 last:pb-0">
                        <div className="font-semibold text-cyan-300">
                          [{c.category}] {c.keyword}
                        </div>
                        <p className="mt-0.5 leading-relaxed text-slate-400">{c.content}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {profile?.management_review && (
              <div>
                <button
                  type="button"
                  onClick={() => setShowReview((v) => !v)}
                  className="flex w-full items-center justify-between text-xs font-medium text-slate-400 transition hover:text-cyan-300"
                >
                  <span>
                    查看财报原文：董事会经营评述（{profile.management_review_period || "最新期"}）
                  </span>
                  {showReview ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                </button>
                {showReview && (
                  <p className="mt-2 max-h-56 overflow-y-auto rounded-lg border border-slate-800 bg-[#0B0F17] p-3 text-xs leading-relaxed text-slate-400">
                    {profile.management_review}
                  </p>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Right 5 cols: Upcoming Key Events + Recent Brokerage Research */}
        <div className="flex flex-col gap-4 xl:col-span-5">
          <div className="flex flex-1 flex-col rounded-xl border border-amber-500/30 bg-[#111724] p-5">
            <div className="mb-3 flex items-center justify-between gap-2 border-b border-slate-800/80 pb-3">
              <div className="flex items-center gap-2">
                <BellRing className="h-4 w-4 text-amber-400" />
                <h2 className="text-base font-semibold text-white">未来关键事件与节点提醒</h2>
              </div>
              <span className="rounded border border-amber-500/35 bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-300">
                重点盯防
              </span>
            </div>

            <p className="mb-3 rounded-lg border border-amber-500/20 bg-amber-950/20 px-3 py-2 text-[11px] leading-relaxed text-amber-200/90">
              以下节点（含地缘贸易禁令与国产替代、大厂资本开支周期、政策窗口及公司经营节点）可能对上述主营或高增长业务产生直接影响，请提前纳入跟踪日历。
            </p>

            {loading && !insight ? (
              <div className="flex flex-1 items-center justify-center py-12 text-xs text-cyan-400">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                正在梳理产业链关键事件与政策时间节点...
              </div>
            ) : insight && insight.upcoming_event_alerts.length > 0 ? (
              <div className="flex-1 space-y-3 overflow-y-auto pr-0.5">
                {insight.upcoming_event_alerts.map((ev, idx) => (
                  <div
                    key={idx}
                    className={`rounded-xl border p-3.5 text-xs transition ${
                      ev.importance === "高"
                        ? "border-amber-500/30 bg-[#0E1523]"
                        : "border-slate-800 bg-[#0B0F17]/80"
                    }`}
                  >
                    <div className="mb-1.5 flex flex-wrap items-center gap-1.5">
                      {ev.importance === "高" && (
                        <span className="rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] font-bold leading-none text-rose-300">
                          高优先级
                        </span>
                      )}
                      <span
                        className={`rounded border px-1.5 py-0.5 text-[10px] leading-none ${categoryBadgeClass(
                          ev.category
                        )}`}
                      >
                        {ev.category}
                      </span>
                      <span
                        className={`rounded border px-1.5 py-0.5 text-[10px] leading-none ${impactBadgeClass(
                          ev.impact_direction
                        )}`}
                      >
                        {ev.impact_direction}
                      </span>
                    </div>

                    <div className="text-[13px] font-semibold text-slate-100">{ev.event_title}</div>

                    <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-slate-400">
                      <span className="inline-flex items-center gap-1 text-cyan-300/90">
                        <CalendarClock className="h-3 w-3" />
                        {ev.expected_window}
                      </span>
                      {ev.affected_business && (
                        <span>
                          波及业务：
                          <strong className="text-slate-200">{ev.affected_business}</strong>
                        </span>
                      )}
                    </div>

                    <p className="mt-2 leading-relaxed text-slate-300">{ev.impact_mechanism}</p>

                    {ev.watch_signal && (
                      <div className="mt-2 flex items-start gap-1.5 rounded-md bg-slate-900/90 px-2.5 py-1.5 text-[11px] text-cyan-200/90">
                        <Eye className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan-400" />
                        <span>
                          <strong className="text-cyan-300">跟踪信号：</strong>
                          {ev.watch_signal}
                        </span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            ) : (
              <div className="flex flex-1 items-center justify-center py-10 text-xs text-slate-500">
                暂无前瞻事件提醒（点击顶部「刷新」重新分析即可生成）
              </div>
            )}
          </div>

          {/* Recent Brokerage Research Reports */}
          {researchReports.length > 0 && (
            <div className="rounded-xl border border-slate-800/90 bg-[#111724] p-4 text-xs">
              <div className="mb-2.5 flex items-center gap-1.5 font-semibold text-slate-200">
                <FileText className="h-3.5 w-3.5 text-cyan-400" />
                近期机构研报跟踪
              </div>
              <div className="max-h-48 space-y-1.5 overflow-y-auto pr-1">
                {researchReports.map((r, i) => (
                  <div
                    key={i}
                    className="rounded-lg border border-slate-800/70 bg-[#0B0F17]/75 px-2.5 py-2"
                  >
                    <div className="font-medium text-slate-200">{r.title}</div>
                    <div className="mt-0.5 flex items-center justify-between text-[10px] text-slate-500">
                      <span>
                        {r.org_name} {r.rating_name ? `· ${r.rating_name}` : ""}
                      </span>
                      <span className="tabular-nums">{r.publish_date}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
