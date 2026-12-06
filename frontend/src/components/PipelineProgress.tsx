import { CheckCircle2, Loader2 } from "lucide-react";

interface PipelineProgressProps {
  step: string;
  label: string;
  progress: number;
  readyDimensions: string[];
}

const STEPS = [
  { key: "resolving", name: "标的解析" },
  { key: "fetching_data", name: "多源采集" },
  { key: "quant_computing", name: "量化硬计算" },
  { key: "analyzing_dimensions", name: "五维并行解读" },
  { key: "synthesizing_advice", name: "综合策略决策" },
];

const DIM_LABELS: Record<string, string> = {
  business: "业务与事件",
  fundamental: "基本面",
  technical: "技术面",
  capital: "资金面",
  news: "消息面",
};

export function PipelineProgress({
  step,
  label,
  progress,
  readyDimensions,
}: PipelineProgressProps) {
  const activeIdx = STEPS.findIndex((s) => s.key === step);

  return (
    <div className="rounded-xl border border-cyan-500/30 bg-[#111827]/95 p-4 shadow-lg shadow-cyan-950/20">
      <div className="mb-2.5 flex items-center justify-between gap-4">
        <div className="flex items-center gap-2.5 text-sm font-medium text-cyan-300">
          <Loader2 className="h-4 w-4 animate-spin" />
          <span>{label}</span>
        </div>
        <span className="tabular-nums text-xs font-semibold text-cyan-400">{progress}%</span>
      </div>

      <div className="mb-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
        <div
          className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-blue-500 transition-all duration-500"
          style={{ width: `${Math.min(100, Math.max(4, progress))}%` }}
        />
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <div className="flex flex-wrap items-center gap-3">
          {STEPS.map((s, idx) => {
            const done = activeIdx > idx || progress >= 100;
            const current = activeIdx === idx && progress < 100;
            return (
              <span
                key={s.key}
                className={`inline-flex items-center gap-1 ${
                  done
                    ? "text-emerald-400"
                    : current
                      ? "font-medium text-cyan-300"
                      : "text-slate-500"
                }`}
              >
                {done ? (
                  <CheckCircle2 className="h-3.5 w-3.5" />
                ) : (
                  <span
                    className={`h-2 w-2 rounded-full ${
                      current ? "animate-pulse bg-cyan-400" : "bg-slate-700"
                    }`}
                  />
                )}
                {s.name}
              </span>
            );
          })}
        </div>

        <div className="flex items-center gap-1.5">
          {Object.entries(DIM_LABELS).map(([k, title]) => {
            const ok = readyDimensions.includes(k);
            return (
              <span
                key={k}
                className={`rounded border px-1.5 py-0.5 text-[11px] ${
                  ok
                    ? "border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                    : "border-slate-800 bg-slate-900 text-slate-500"
                }`}
              >
                {title} {ok ? "✓" : "..."}
              </span>
            );
          })}
        </div>
      </div>
    </div>
  );
}
