import { useMemo, useState } from "react";
import { Clock, Search, Trash2 } from "lucide-react";
import type { ReportSummaryItem } from "../types";
import { ratingStyle, scoreColor } from "../utils/format";

interface HistorySidebarProps {
  reports: ReportSummaryItem[];
  activeReportId: string | null;
  onSelect: (reportId: string) => void;
  onDelete: (reportId: string) => void;
}

export function HistorySidebar({
  reports,
  activeReportId,
  onSelect,
  onDelete,
}: HistorySidebarProps) {
  const [filter, setFilter] = useState("");

  const filtered = useMemo(() => {
    const q = filter.trim().toLowerCase();
    if (!q) return reports;
    return reports.filter(
      (r) => r.name.toLowerCase().includes(q) || r.symbol.toLowerCase().includes(q)
    );
  }, [reports, filter]);

  return (
    <aside className="flex h-full w-64 shrink-0 flex-col border-r border-slate-800/90 bg-[#0D121D]">
      <div className="flex items-center justify-between border-b border-slate-800/80 px-4 py-3">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-300">
          <Clock className="h-3.5 w-3.5 text-cyan-400" />
          历史分析存档
        </div>
        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-400">
          {reports.length}
        </span>
      </div>

      {reports.length > 0 && (
        <div className="border-b border-slate-800/70 p-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3 w-3 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={filter}
              onChange={(e) => setFilter(e.target.value)}
              placeholder="筛选代码或名称..."
              className="w-full rounded-md border border-slate-800 bg-[#090D16] py-1.5 pl-7 pr-2 text-xs text-slate-200 placeholder-slate-500 outline-none focus:border-cyan-500/50"
            />
          </div>
        </div>
      )}

      <div className="flex-1 space-y-1 overflow-y-auto p-2">
        {filtered.length === 0 ? (
          <div className="px-3 py-10 text-center text-xs text-slate-500">
            {reports.length === 0 ? (
              <>
                暂无历史分析记录
                <div className="mt-1 text-[11px] text-slate-600">搜索股票生成报告后将自动存档</div>
              </>
            ) : (
              "没有匹配的存档记录"
            )}
          </div>
        ) : (
          filtered.map((item) => {
            const active = item.report_id === activeReportId;
            const rs = ratingStyle(item.rating);
            const isAi = item.analysis_mode === "llm";
            return (
              <div
                key={item.report_id}
                onClick={() => onSelect(item.report_id)}
                className={`group cursor-pointer rounded-lg border p-2.5 transition ${
                  active
                    ? "border-cyan-500/50 bg-cyan-950/25"
                    : "border-transparent bg-slate-900/40 hover:border-slate-800 hover:bg-slate-800/50"
                }`}
              >
                <div className="flex items-start justify-between gap-1.5">
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      <span className="truncate text-xs font-semibold text-slate-100">
                        {item.name}
                      </span>
                      <span className="font-mono text-[10px] text-slate-500">{item.symbol}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    <span
                      className="tabular-nums text-xs font-bold"
                      style={{ color: scoreColor(item.overall_score) }}
                    >
                      {item.overall_score}
                    </span>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        onDelete(item.report_id);
                      }}
                      className="rounded p-0.5 text-slate-600 opacity-0 transition hover:bg-slate-700 hover:text-rose-400 group-hover:opacity-100"
                      title="删除此条记录"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </div>
                </div>

                <div className="mt-1.5 flex items-center justify-between gap-1.5">
                  <div className="flex items-center gap-1">
                    <span
                      className={`rounded border px-1.5 py-0.5 text-[10px] leading-none ${rs.bg} ${rs.text} ${rs.border}`}
                    >
                      {item.rating}
                    </span>
                    <span
                      className={`rounded px-1 py-0.5 text-[10px] leading-none ${
                        isAi
                          ? "bg-cyan-500/15 text-cyan-300"
                          : "bg-slate-800 text-slate-400"
                      }`}
                    >
                      {isAi ? "AI" : "量化"}
                    </span>
                  </div>
                  <span className="tabular-nums text-[10px] text-slate-500">
                    {item.created_at.slice(5, 16)}
                  </span>
                </div>
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
}
