import { useMemo } from "react";
import type * as echarts from "echarts";
import type { CapitalMetrics, FundamentalMetrics } from "../types";
import { EChartBox } from "./EChartBox";

interface Props {
  fundamental: FundamentalMetrics;
  capital: CapitalMetrics;
}

export function FinanceAndCapitalCharts({ fundamental, capital }: Props) {
  const financeOption = useMemo<echarts.EChartsOption>(() => {
    const periods = fundamental.periods;
    return {
      backgroundColor: "transparent",
      tooltip: {
        trigger: "axis",
        backgroundColor: "rgba(15, 23, 42, 0.95)",
        borderColor: "#334155",
        textStyle: { color: "#E2E8F0", fontSize: 12 },
      },
      legend: {
        top: 0,
        textStyle: { color: "#94A3B8", fontSize: 11 },
      },
      grid: { left: 48, right: 48, top: 36, bottom: 28 },
      xAxis: {
        type: "category",
        data: periods.map((p) => p.period.slice(2, 7)),
        axisLine: { lineStyle: { color: "#1E293B" } },
        axisLabel: { color: "#94A3B8", fontSize: 10 },
      },
      yAxis: [
        {
          type: "value",
          name: "亿元",
          nameTextStyle: { color: "#64748B", fontSize: 10 },
          splitLine: { lineStyle: { color: "#1E293B", type: "dashed" } },
          axisLabel: { color: "#94A3B8", fontSize: 10 },
        },
        {
          type: "value",
          name: "同比%",
          nameTextStyle: { color: "#64748B", fontSize: 10 },
          splitLine: { show: false },
          axisLabel: { color: "#94A3B8", fontSize: 10, formatter: "{value}%" },
        },
      ],
      series: [
        {
          name: "营业收入(亿)",
          type: "bar",
          barMaxWidth: 20,
          data: periods.map((p) => p.revenue),
          itemStyle: { color: "#38BDF8", borderRadius: [3, 3, 0, 0] },
        },
        {
          name: "归母净利(亿)",
          type: "bar",
          barMaxWidth: 20,
          data: periods.map((p) => p.net_profit),
          itemStyle: { color: "#F59E0B", borderRadius: [3, 3, 0, 0] },
        },
        {
          name: "净利同比(%)",
          type: "line",
          yAxisIndex: 1,
          smooth: true,
          data: periods.map((p) => p.net_profit_yoy),
          lineStyle: { color: "#EF4444", width: 2 },
          itemStyle: { color: "#EF4444" },
        },
      ],
    };
  }, [fundamental.periods]);

  const capitalOption = useMemo<echarts.EChartsOption>(() => {
    const flows = capital.daily_flows;
    let acc = 0;
    const cumulative = flows.map((f) => {
      acc += f.main_net_inflow ?? 0;
      return Number(acc.toFixed(1));
    });
    return {
      backgroundColor: "transparent",
      tooltip: {
        trigger: "axis",
        backgroundColor: "rgba(15, 23, 42, 0.95)",
        borderColor: "#334155",
        textStyle: { color: "#E2E8F0", fontSize: 12 },
      },
      legend: {
        top: 0,
        textStyle: { color: "#94A3B8", fontSize: 11 },
      },
      grid: { left: 56, right: 56, top: 36, bottom: 28 },
      xAxis: {
        type: "category",
        data: flows.map((f) => f.date.slice(5)),
        axisLine: { lineStyle: { color: "#1E293B" } },
        axisLabel: { color: "#94A3B8", fontSize: 10 },
      },
      yAxis: [
        {
          type: "value",
          name: "日净额(万)",
          nameTextStyle: { color: "#64748B", fontSize: 10 },
          splitLine: { lineStyle: { color: "#1E293B", type: "dashed" } },
          axisLabel: { color: "#94A3B8", fontSize: 10 },
        },
        {
          type: "value",
          name: "累计(万)",
          nameTextStyle: { color: "#64748B", fontSize: 10 },
          splitLine: { show: false },
          axisLabel: { color: "#94A3B8", fontSize: 10 },
        },
      ],
      series: [
        {
          name: "主力日净流入(万)",
          type: "bar",
          barMaxWidth: 16,
          data: flows.map((f) => ({
            value: f.main_net_inflow,
            itemStyle: {
              color: (f.main_net_inflow ?? 0) >= 0 ? "#EF4444" : "#22C55E",
              borderRadius: [2, 2, 0, 0],
            },
          })),
        },
        {
          name: "区间累计(万)",
          type: "line",
          yAxisIndex: 1,
          smooth: true,
          showSymbol: false,
          data: cumulative,
          lineStyle: { color: "#38BDF8", width: 2 },
        },
      ],
    };
  }, [capital.daily_flows]);

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <div className="rounded-xl border border-slate-800/90 bg-[#111724] p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-100">营收与归母净利润趋势</h3>
          <span className="text-xs text-slate-400">
            最新报告期：{fundamental.latest_period || "暂缺"}
          </span>
        </div>
        {fundamental.periods.length ? (
          <EChartBox option={financeOption} height={260} />
        ) : (
          <div className="flex h-[260px] items-center justify-center text-sm text-slate-500">
            暂无多期财报数据
          </div>
        )}
      </div>

      <div className="rounded-xl border border-slate-800/90 bg-[#111724] p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-slate-100">近 20 日主力资金净流入</h3>
          <span className="text-xs text-slate-400">单位：万元（红流入 / 绿流出）</span>
        </div>
        {capital.daily_flows.length ? (
          <EChartBox option={capitalOption} height={260} />
        ) : (
          <div className="flex h-[260px] items-center justify-center text-sm text-slate-500">
            暂无主力资金流向数据
          </div>
        )}
      </div>
    </div>
  );
}
