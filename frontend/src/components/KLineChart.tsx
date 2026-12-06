import { useMemo, useState } from "react";
import type * as echarts from "echarts";
import type { KLineBar, TechnicalMetrics } from "../types";
import { EChartBox } from "./EChartBox";

interface KLineChartProps {
  kline: KLineBar[];
  technical: TechnicalMetrics;
  stockName: string;
}

const RANGE_OPTIONS: Array<{ label: string; bars: number | null }> = [
  { label: "30日", bars: 30 },
  { label: "60日", bars: 60 },
  { label: "90日", bars: 90 },
  { label: "全部", bars: null },
];

export function KLineChart({ kline, technical, stockName }: KLineChartProps) {
  const [showBoll, setShowBoll] = useState(false);
  const [rangeBars, setRangeBars] = useState<number | null>(90);

  const option = useMemo<echarts.EChartsOption>(() => {
    const dates = kline.map((b) => b.date);
    const ohlc = kline.map((b) => [b.open, b.close, b.low, b.high]);
    const volumes = kline.map((b) => ({
      value: b.volume,
      itemStyle: {
        color: b.close >= b.open ? "rgba(239, 68, 68, 0.72)" : "rgba(34, 197, 94, 0.72)",
      },
    }));
    const macdBars = kline.map((b) => ({
      value: b.macd,
      itemStyle: {
        color: (b.macd ?? 0) >= 0 ? "#EF4444" : "#22C55E",
      },
    }));

    const startPct =
      rangeBars && kline.length > rangeBars
        ? Math.round(((kline.length - rangeBars) / kline.length) * 100)
        : 0;

    const markLines: Array<Record<string, unknown>> = [];
    if (technical.primary_support) {
      markLines.push({
        yAxis: technical.primary_support,
        name: "支撑位",
        lineStyle: { color: "#22C55E", type: "dashed", width: 1 },
        label: {
          formatter: `支撑 ${technical.primary_support}`,
          color: "#4ADE80",
          backgroundColor: "rgba(11,15,23,0.85)",
          padding: [2, 5],
          borderRadius: 3,
          fontSize: 10,
        },
      });
    }
    if (technical.primary_resistance) {
      markLines.push({
        yAxis: technical.primary_resistance,
        name: "压力位",
        lineStyle: { color: "#EF4444", type: "dashed", width: 1 },
        label: {
          formatter: `压力 ${technical.primary_resistance}`,
          color: "#F87171",
          backgroundColor: "rgba(11,15,23,0.85)",
          padding: [2, 5],
          borderRadius: 3,
          fontSize: 10,
        },
      });
    }

    const overlaySeries: echarts.SeriesOption[] = showBoll
      ? [
          {
            name: "BOLL上轨",
            type: "line",
            data: kline.map((b) => b.boll_upper),
            smooth: true,
            showSymbol: false,
            lineStyle: { width: 1, color: "#F59E0B", type: "dashed" },
          },
          {
            name: "BOLL中轨",
            type: "line",
            data: kline.map((b) => b.boll_mid),
            smooth: true,
            showSymbol: false,
            lineStyle: { width: 1.2, color: "#38BDF8" },
          },
          {
            name: "BOLL下轨",
            type: "line",
            data: kline.map((b) => b.boll_lower),
            smooth: true,
            showSymbol: false,
            lineStyle: { width: 1, color: "#A78BFA", type: "dashed" },
          },
        ]
      : [
          {
            name: "MA5",
            type: "line",
            data: kline.map((b) => b.ma5),
            smooth: true,
            showSymbol: false,
            lineStyle: { width: 1.2, color: "#F59E0B" },
          },
          {
            name: "MA10",
            type: "line",
            data: kline.map((b) => b.ma10),
            smooth: true,
            showSymbol: false,
            lineStyle: { width: 1.2, color: "#38BDF8" },
          },
          {
            name: "MA20",
            type: "line",
            data: kline.map((b) => b.ma20),
            smooth: true,
            showSymbol: false,
            lineStyle: { width: 1.3, color: "#C084FC" },
          },
          {
            name: "MA60",
            type: "line",
            data: kline.map((b) => b.ma60),
            smooth: true,
            showSymbol: false,
            lineStyle: { width: 1.3, color: "#34D399" },
          },
        ];

    return {
      backgroundColor: "transparent",
      animation: false,
      tooltip: {
        trigger: "axis",
        axisPointer: {
          type: "cross",
          lineStyle: { color: "#475569", type: "dashed" },
          crossStyle: { color: "#475569" },
        },
        backgroundColor: "rgba(11, 15, 23, 0.96)",
        borderColor: "#334155",
        padding: [8, 10],
        textStyle: { color: "#E2E8F0", fontSize: 11 },
        formatter: (params: unknown) => {
          const arr = Array.isArray(params) ? params : [];
          if (!arr.length) return "";
          const dataIndex = (arr[0] as { dataIndex?: number }).dataIndex;
          if (dataIndex === undefined || !kline[dataIndex]) return "";
          const bar = kline[dataIndex];
          const prev = dataIndex > 0 ? kline[dataIndex - 1] : null;
          const chgPct =
            prev && prev.close > 0 ? ((bar.close - prev.close) / prev.close) * 100 : null;
          const chgColor =
            chgPct === null ? "#94A3B8" : chgPct >= 0 ? "#F87171" : "#4ADE80";
          const chgStr =
            chgPct === null ? "--" : `${chgPct >= 0 ? "+" : ""}${chgPct.toFixed(2)}%`;
          const volStr =
            bar.volume >= 10000
              ? `${(bar.volume / 10000).toFixed(2)}万手`
              : `${bar.volume.toFixed(0)}手`;

          const row = (label: string, val: string, color = "#E2E8F0") =>
            `<div style="display:flex;justify-content:space-between;gap:16px;line-height:1.65;">
               <span style="color:#94A3B8;">${label}</span>
               <span style="font-family:monospace;font-weight:600;color:${color};">${val}</span>
             </div>`;

          const overlayHtml = showBoll
            ? row(
                "BOLL 上/中/下",
                `${bar.boll_upper ?? "--"} / ${bar.boll_mid ?? "--"} / ${bar.boll_lower ?? "--"}`,
                "#38BDF8"
              )
            : row(
                "MA5 / 20 / 60",
                `${bar.ma5 ?? "--"} / ${bar.ma20 ?? "--"} / ${bar.ma60 ?? "--"}`,
                "#F59E0B"
              );

          return `
            <div style="min-width:190px;">
              <div style="font-weight:700;color:#F8FAFC;border-bottom:1px solid #1E293B;padding-bottom:4px;margin-bottom:4px;">
                ${bar.date} · ${stockName}
              </div>
              ${row("开 / 收", `${bar.open.toFixed(2)} / ${bar.close.toFixed(2)}`, chgColor)}
              ${row("高 / 低", `${bar.high.toFixed(2)} / ${bar.low.toFixed(2)}`)}
              ${row("涨跌幅", chgStr, chgColor)}
              ${row("成交量", volStr)}
              ${bar.turnover_rate !== null ? row("换手率", `${bar.turnover_rate.toFixed(2)}%`) : ""}
              ${overlayHtml}
              ${row(
                "MACD / DIF / DEA",
                `${bar.macd ?? "--"} / ${bar.dif ?? "--"} / ${bar.dea ?? "--"}`,
                (bar.macd ?? 0) >= 0 ? "#F87171" : "#4ADE80"
              )}
            </div>
          `;
        },
      },
      legend: {
        top: 2,
        left: 8,
        textStyle: { color: "#94A3B8", fontSize: 11 },
        itemWidth: 12,
        itemHeight: 8,
      },
      axisPointer: {
        link: [{ xAxisIndex: "all" }],
      },
      grid: [
        { left: 56, right: 20, top: 34, height: "50%" },
        { left: 56, right: 20, top: "61%", height: "13%" },
        { left: 56, right: 20, top: "78%", height: "14%" },
      ],
      xAxis: [
        {
          type: "category",
          data: dates,
          boundaryGap: true,
          axisLine: { lineStyle: { color: "#1E293B" } },
          axisLabel: { show: false },
          axisTick: { show: false },
        },
        {
          type: "category",
          gridIndex: 1,
          data: dates,
          boundaryGap: true,
          axisLine: { lineStyle: { color: "#1E293B" } },
          axisLabel: { show: false },
          axisTick: { show: false },
        },
        {
          type: "category",
          gridIndex: 2,
          data: dates,
          boundaryGap: true,
          axisLine: { lineStyle: { color: "#1E293B" } },
          axisLabel: { color: "#64748B", fontSize: 10 },
        },
      ],
      yAxis: [
        {
          scale: true,
          splitArea: { show: false },
          splitLine: { lineStyle: { color: "#1E293B", type: "dashed" } },
          axisLabel: { color: "#94A3B8", fontSize: 10 },
        },
        {
          scale: true,
          gridIndex: 1,
          splitNumber: 2,
          axisLabel: { show: false },
          axisLine: { show: false },
          axisTick: { show: false },
          splitLine: { show: false },
        },
        {
          scale: true,
          gridIndex: 2,
          splitNumber: 2,
          axisLabel: { color: "#64748B", fontSize: 10 },
          splitLine: { lineStyle: { color: "#1E293B", type: "dashed" } },
        },
      ],
      dataZoom: [
        {
          type: "inside",
          xAxisIndex: [0, 1, 2],
          start: startPct,
          end: 100,
        },
        {
          type: "slider",
          xAxisIndex: [0, 1, 2],
          bottom: 2,
          height: 18,
          start: startPct,
          end: 100,
          borderColor: "#1E293B",
          fillerColor: "rgba(56, 189, 248, 0.16)",
          backgroundColor: "#0F172A",
          textStyle: { color: "#64748B", fontSize: 10 },
        },
      ],
      series: [
        {
          name: stockName,
          type: "candlestick",
          data: ohlc,
          itemStyle: {
            color: "#EF4444",
            color0: "#22C55E",
            borderColor: "#EF4444",
            borderColor0: "#22C55E",
          },
          markLine: markLines.length
            ? {
                symbol: "none",
                silent: true,
                data: markLines as never,
              }
            : undefined,
        },
        ...overlaySeries,
        {
          name: "成交量",
          type: "bar",
          xAxisIndex: 1,
          yAxisIndex: 1,
          data: volumes,
        },
        {
          name: "MACD",
          type: "bar",
          xAxisIndex: 2,
          yAxisIndex: 2,
          data: macdBars,
        },
        {
          name: "DIF",
          type: "line",
          xAxisIndex: 2,
          yAxisIndex: 2,
          data: kline.map((b) => b.dif),
          showSymbol: false,
          lineStyle: { width: 1.2, color: "#F59E0B" },
        },
        {
          name: "DEA",
          type: "line",
          xAxisIndex: 2,
          yAxisIndex: 2,
          data: kline.map((b) => b.dea),
          showSymbol: false,
          lineStyle: { width: 1.2, color: "#38BDF8" },
        },
      ],
    };
  }, [kline, technical, stockName, showBoll, rangeBars]);

  if (!kline.length) {
    return (
      <div className="rounded-xl border border-slate-800 bg-[#111724] p-6 text-center text-sm text-slate-400">
        暂无 K 线历史数据
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-slate-800/90 bg-[#111724] p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-3">
          <h3 className="text-sm font-semibold text-slate-100">日 K 线 · 成交量 · MACD</h3>
          <span className="rounded bg-slate-800/90 px-2 py-0.5 text-xs text-slate-400">
            前复权 · 共 {kline.length} 个交易日
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex items-center gap-1 rounded-lg border border-slate-800 bg-[#0B0F17] p-0.5 text-xs">
            {RANGE_OPTIONS.map((opt) => (
              <button
                key={opt.label}
                type="button"
                onClick={() => setRangeBars(opt.bars)}
                className={`rounded-md px-2 py-1 transition ${
                  rangeBars === opt.bars
                    ? "bg-slate-800 text-cyan-300"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-1 rounded-lg border border-slate-800 bg-[#0B0F17] p-0.5 text-xs">
            <button
              type="button"
              onClick={() => setShowBoll(false)}
              className={`rounded-md px-2.5 py-1 transition ${
                !showBoll ? "bg-slate-800 text-cyan-300" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              均线 MA
            </button>
            <button
              type="button"
              onClick={() => setShowBoll(true)}
              className={`rounded-md px-2.5 py-1 transition ${
                showBoll ? "bg-slate-800 text-cyan-300" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              布林带 BOLL
            </button>
          </div>
        </div>
      </div>
      <EChartBox option={option} height={470} />
    </div>
  );
}
