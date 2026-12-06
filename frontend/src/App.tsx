import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  BarChart3,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import {
  deleteReport,
  getReport,
  getSettings,
  listReports,
  streamAnalyzeStock,
} from "./api/client";
import { BusinessAndEventsSection } from "./components/BusinessAndEventsSection";
import { DecisionHero } from "./components/DecisionHero";
import { DimensionCard } from "./components/DimensionCard";
import { FinanceAndCapitalCharts } from "./components/FinanceAndCapitalCharts";
import { HistorySidebar } from "./components/HistorySidebar";
import { KLineChart } from "./components/KLineChart";
import { PipelineProgress } from "./components/PipelineProgress";
import { SearchBar } from "./components/SearchBar";
import { SettingsModal } from "./components/SettingsModal";
import { downloadReportMarkdown } from "./utils/exportMarkdown";
import type {
  BusinessDeepDive,
  DimensionAnalysis,
  QuantReadyPayload,
  ReportSummaryItem,
  StockAnalysisReport,
} from "./types";

const QUICK_PICKS = [
  { symbol: "600519", name: "贵州茅台" },
  { symbol: "300750", name: "宁德时代" },
  { symbol: "002594", name: "比亚迪" },
  { symbol: "600036", name: "招商银行" },
  { symbol: "601899", name: "紫金矿业" },
  { symbol: "688981", name: "中芯国际" },
];

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [llmConfigured, setLlmConfigured] = useState<boolean>(false);
  const [llmModelName, setLlmModelName] = useState<string>("");

  const [history, setHistory] = useState<ReportSummaryItem[]>([]);
  const [report, setReport] = useState<StockAnalysisReport | null>(null);
  const [liveQuant, setLiveQuant] = useState<QuantReadyPayload | null>(null);
  const [liveDims, setLiveDims] = useState<Record<string, DimensionAnalysis>>({});
  const [liveBusiness, setLiveBusiness] = useState<BusinessDeepDive | null>(null);

  const [analyzing, setAnalyzing] = useState(false);
  const [stage, setStage] = useState({ step: "", label: "", progress: 0 });
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [promptAiRerun, setPromptAiRerun] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const mainScrollRef = useRef<HTMLElement | null>(null);

  const loadHistory = useCallback(async () => {
    try {
      const list = await listReports();
      setHistory(list);
    } catch {
      // ignore initial error
    }
  }, []);

  const loadConfigState = useCallback(async () => {
    try {
      const s = await getSettings();
      const isLocal =
        s.llm_base_url.includes("localhost") || s.llm_base_url.includes("127.0.0.1");
      setLlmConfigured(s.has_llm_api_key || isLocal);
      setLlmModelName(s.llm_model);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    loadHistory();
    loadConfigState();
  }, [loadHistory, loadConfigState]);

  const handleCancel = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setAnalyzing(false);
  }, []);

  const handleAnalyze = async (
    query: string,
    opts: { forceRefresh: boolean; quantOnly: boolean }
  ) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setAnalyzing(true);
    setErrorMsg(null);
    setPromptAiRerun(false);
    setReport(null);
    setLiveQuant(null);
    setLiveDims({});
    setLiveBusiness(null);
    setStage({ step: "resolving", label: `准备分析「${query}」...`, progress: 5 });
    mainScrollRef.current?.scrollTo({ top: 0, behavior: "smooth" });

    try {
      await streamAnalyzeStock(
        { query, force_refresh: opts.forceRefresh, quant_only: opts.quantOnly },
        {
          onStage: (data) => {
            setStage({ step: data.step, label: data.label, progress: data.progress });
          },
          onQuantReady: (data) => {
            setLiveQuant(data);
          },
          onDimensionReady: (data) => {
            setLiveDims((prev) => ({ ...prev, [data.dimension]: data.analysis }));
            if (data.news_items) {
              setLiveQuant((prev) => (prev ? { ...prev, news_items: data.news_items! } : prev));
            }
            setStage((prev) => ({
              ...prev,
              progress: Math.max(prev.progress, data.progress),
            }));
          },
          onBusinessReady: (data) => {
            setLiveBusiness(data.business_insight);
            setStage((prev) => ({
              ...prev,
              progress: Math.max(prev.progress, data.progress),
            }));
          },
          onCompleted: (data) => {
            setReport(data.report);
            setLiveQuant(null);
            setLiveDims({});
            setLiveBusiness(null);
            setStage({ step: "completed", label: "分析完成", progress: 100 });
            loadHistory();
          },
          onError: (msg) => {
            setErrorMsg(msg);
          },
        },
        controller.signal
      );
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setErrorMsg((err as Error).message || "分析请求失败，请确认后端服务已启动");
      }
    } finally {
      setAnalyzing(false);
    }
  };

  const handleSelectReport = async (reportId: string) => {
    abortRef.current?.abort();
    setAnalyzing(false);
    setErrorMsg(null);
    try {
      const full = await getReport(reportId);
      setReport(full);
      setLiveQuant(null);
      setLiveDims({});
      setLiveBusiness(null);
    } catch (err) {
      setErrorMsg((err as Error).message);
    }
  };

  const handleDeleteReport = async (reportId: string) => {
    try {
      await deleteReport(reportId);
      setHistory((prev) => prev.filter((r) => r.report_id !== reportId));
      if (report?.report_id === reportId) {
        setReport(null);
      }
    } catch {
      // ignore
    }
  };

  // Unified display view: either completed report or in-progress streaming quant + partial dimensions
  const activeStock = report?.stock ?? liveQuant?.stock ?? null;
  const activeQuote = report?.quote ?? liveQuant?.quote ?? null;
  const activeCompleteness = report?.data_completeness ?? liveQuant?.data_completeness ?? null;
  const activeTechnical = report?.technical ?? liveQuant?.technical ?? null;
  const activeFundamental = report?.fundamental ?? liveQuant?.fundamental ?? null;
  const activeCapital = report?.capital ?? liveQuant?.capital ?? null;
  const activeNews = report?.news_items ?? liveQuant?.news_items ?? [];
  const activeKline = report?.kline ?? liveQuant?.kline ?? [];
  const activeDimensions = report?.dimensions ?? liveDims;
  const activeBusinessProfile = report?.business_profile ?? liveQuant?.business_profile;
  const activeBusinessInsight = report?.business_insight ?? liveBusiness;
  const activeMode = report?.analysis_mode ?? liveQuant?.analysis_mode ?? "llm";
  const readyTrackKeys = [
    ...(activeBusinessInsight ? ["business"] : []),
    ...Object.keys(activeDimensions),
  ];

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-[#0B0F17] text-slate-100">
      {/* Top Command Bar */}
      <header className="flex shrink-0 items-center justify-between gap-3 border-b border-slate-800/90 bg-[#0E1420]/95 px-4 py-2.5 backdrop-blur">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setSidebarOpen((v) => !v)}
            className="rounded-lg p-1.5 text-slate-400 transition hover:bg-slate-800 hover:text-slate-100"
            title={sidebarOpen ? "收起历史边栏" : "展开历史边栏"}
          >
            {sidebarOpen ? (
              <PanelLeftClose className="h-4 w-4" />
            ) : (
              <PanelLeftOpen className="h-4 w-4" />
            )}
          </button>

          <div
            onClick={() => {
              handleCancel();
              setReport(null);
              setLiveQuant(null);
              setLiveDims({});
              setLiveBusiness(null);
              setErrorMsg(null);
              setPromptAiRerun(false);
            }}
            className="flex cursor-pointer items-center gap-2"
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-cyan-500 to-blue-600 shadow shadow-cyan-500/20">
              <Activity className="h-4 w-4 text-white" />
            </div>
            <div className="hidden sm:block">
              <div className="text-sm font-bold tracking-tight text-white">AlphaSight</div>
              <div className="text-[10px] text-slate-400">A股多维度智能投研终端</div>
            </div>
          </div>
        </div>

        <SearchBar onAnalyze={handleAnalyze} onCancel={handleCancel} analyzing={analyzing} />

        <button
          type="button"
          onClick={() => setSettingsOpen(true)}
          className="flex shrink-0 items-center gap-1.5 rounded-lg border border-slate-700/90 bg-[#111827] px-3 py-2 text-xs font-medium text-slate-200 transition hover:border-cyan-500/60 hover:text-white"
        >
          <span
            className={`h-2 w-2 rounded-full ${
              llmConfigured ? "bg-emerald-400" : "bg-amber-400"
            }`}
          />
          <Settings className="h-3.5 w-3.5 text-slate-400" />
          <span className="hidden md:inline">
            {llmConfigured ? llmModelName || "模型已就绪" : "配置模型"}
          </span>
        </button>
      </header>

      {/* Main Workspace */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
        {sidebarOpen && (
          <HistorySidebar
            reports={history}
            activeReportId={report?.report_id ?? null}
            onSelect={handleSelectReport}
            onDelete={handleDeleteReport}
          />
        )}

        <main ref={mainScrollRef} className="flex-1 overflow-y-auto px-4 py-5 md:px-6">
          <div className="mx-auto max-w-7xl space-y-5">
            {analyzing && (
              <PipelineProgress
                step={stage.step}
                label={stage.label}
                progress={stage.progress}
                readyDimensions={readyTrackKeys}
              />
            )}

            {promptAiRerun && activeStock && !analyzing && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-500/35 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-200">
                <span>大模型配置已保存就绪！是否立即用 AI 五维深度模式重新分析「{activeStock.name}」？</span>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      handleAnalyze(activeStock.symbol, { forceRefresh: false, quantOnly: false })
                    }
                    className="rounded-md bg-emerald-600 px-3 py-1 font-semibold text-white transition hover:bg-emerald-500"
                  >
                    立即 AI 重算
                  </button>
                  <button
                    type="button"
                    onClick={() => setPromptAiRerun(false)}
                    className="px-2 py-1 text-slate-400 hover:text-slate-200"
                  >
                    稍后
                  </button>
                </div>
              </div>
            )}

            {errorMsg && (
              <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-300">
                {errorMsg}
              </div>
            )}

            {activeStock && activeQuote && activeCompleteness && activeTechnical && activeFundamental && activeCapital ? (
              <>
                {/* Sticky Section Jump Bar */}
                <nav className="sticky top-0 z-20 -mx-1 flex flex-wrap items-center gap-1.5 rounded-xl border border-slate-800/90 bg-[#0B0F17]/92 px-3 py-2 text-xs backdrop-blur">
                  {[
                    ["sec-decision", "综合决策"],
                    ["sec-business", "王牌产品与关键事件"],
                    ["sec-kline", "K 线与指标"],
                    ["sec-charts", "财务与主力资金"],
                    ["sec-dimensions", "四维深度研报"],
                  ].map(([id, label]) => (
                    <button
                      key={id}
                      type="button"
                      onClick={() =>
                        document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" })
                      }
                      className="rounded-md px-2.5 py-1 text-slate-400 transition hover:bg-slate-800/80 hover:text-cyan-300"
                    >
                      {label}
                    </button>
                  ))}
                </nav>

                <div id="sec-decision" className="scroll-mt-14">
                  <DecisionHero
                    stock={activeStock}
                    quote={activeQuote}
                    completeness={activeCompleteness}
                    dimensions={activeDimensions}
                    advice={report?.advice ?? null}
                    analysisMode={activeMode}
                    llmModel={report?.llm_model}
                    createdAt={report?.created_at}
                    analyzing={analyzing}
                    onOpenSettings={() => setSettingsOpen(true)}
                    onReanalyze={() =>
                      handleAnalyze(activeStock.symbol, { forceRefresh: true, quantOnly: false })
                    }
                    onExportMarkdown={report ? () => downloadReportMarkdown(report) : undefined}
                  />
                </div>

                <div id="sec-business" className="scroll-mt-14">
                  <BusinessAndEventsSection
                    profile={activeBusinessProfile}
                    insight={activeBusinessInsight}
                    loading={analyzing && !activeBusinessInsight}
                    onSelectPeer={(sym) =>
                      handleAnalyze(sym, { forceRefresh: false, quantOnly: false })
                    }
                  />
                </div>

                <div id="sec-kline" className="scroll-mt-14">
                  <KLineChart
                    kline={activeKline}
                    technical={activeTechnical}
                    stockName={activeStock.name}
                  />
                </div>

                <div id="sec-charts" className="scroll-mt-14">
                  <FinanceAndCapitalCharts
                    fundamental={activeFundamental}
                    capital={activeCapital}
                  />
                </div>

                {/* 4 Dimensions Grid */}
                <div id="sec-dimensions" className="grid scroll-mt-14 grid-cols-1 gap-4 lg:grid-cols-2">
                  {(["fundamental", "technical", "capital", "news"] as const).map((dim) => (
                    <DimensionCard
                      key={dim}
                      dimKey={dim}
                      analysis={activeDimensions[dim]}
                      fundamental={activeFundamental}
                      technical={activeTechnical}
                      capital={activeCapital}
                      newsItems={activeNews}
                      loading={analyzing && !activeDimensions[dim]}
                    />
                  ))}
                </div>

                {/* Disclaimer Footer */}
                {report?.advice.disclaimer && (
                  <footer className="rounded-xl border border-slate-800/80 bg-[#0E131E] px-4 py-3 text-center text-[11px] leading-relaxed text-slate-500">
                    {report.advice.disclaimer}
                  </footer>
                )}
              </>
            ) : !analyzing ? (
              /* Empty Welcome State */
              <div className="flex flex-col items-center justify-center py-16 text-center">
                <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-cyan-500/30 bg-cyan-500/10">
                  <BarChart3 className="h-7 w-7 text-cyan-400" />
                </div>
                <h1 className="text-2xl font-bold text-white">A 股多维度智能投研终端</h1>
                <p className="mt-2 max-w-xl text-sm leading-relaxed text-slate-400">
                  输入任意 A 股代码、股票名称或拼音首字母，系统自动多源采集行情、财报、主力资金与最新公告，
                  经由 Python 量化硬计算与四维 AI 分析师并行交叉验证，输出结构化全景研报与分周期策略建议。
                </p>

                <div className="mt-6 flex flex-wrap justify-center gap-2">
                  {QUICK_PICKS.map((item) => (
                    <button
                      key={item.symbol}
                      type="button"
                      onClick={() =>
                        handleAnalyze(item.symbol, { forceRefresh: false, quantOnly: false })
                      }
                      className="inline-flex items-center gap-2 rounded-lg border border-slate-800 bg-[#111724] px-3.5 py-2 text-xs text-slate-200 transition hover:border-cyan-500/50 hover:bg-slate-800/70"
                    >
                      <span className="font-mono text-cyan-400">{item.symbol}</span>
                      <span>{item.name}</span>
                    </button>
                  ))}
                </div>

                <div className="mt-10 grid max-w-3xl grid-cols-1 gap-3 text-left sm:grid-cols-3">
                  <div className="rounded-xl border border-slate-800/80 bg-[#111724] p-4">
                    <Sparkles className="mb-2 h-4 w-4 text-cyan-400" />
                    <div className="text-xs font-semibold text-slate-100">硬计算 + 四维 AI 协同</div>
                    <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
                      均线/MACD/RSI/KDJ/估值分位纯 Python 精确计算，杜绝模型算术幻觉；4 位分析师并行解读并交叉验证。
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-800/80 bg-[#111724] p-4">
                    <Activity className="mb-2 h-4 w-4 text-red-400" />
                    <div className="text-xs font-semibold text-slate-100">A 股特色资金与筹码</div>
                    <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
                      内置主力资金近 20 日净流入、换手率演变、融资融券余额与近 30 日龙虎榜线索。
                    </p>
                  </div>
                  <div className="rounded-xl border border-slate-800/80 bg-[#111724] p-4">
                    <ShieldCheck className="mb-2 h-4 w-4 text-emerald-400" />
                    <div className="text-xs font-semibold text-slate-100">多源容错 + 本地存档</div>
                    <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
                      AKShare / 东财 / 腾讯 / 新浪 / Baostock 自动容错降级，SQLite 本地缓存防限流并永久保存历史报告。
                    </p>
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        </main>
      </div>

      <SettingsModal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        onSaved={(llmReady) => {
          loadConfigState();
          if (llmReady && report && report.analysis_mode === "quant_only") {
            setPromptAiRerun(true);
          }
        }}
      />
    </div>
  );
}
