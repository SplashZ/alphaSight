import type {
  BusinessDeepDive,
  DimensionAnalysis,
  NewsItem,
  QuantReadyPayload,
  ReportSummaryItem,
  SettingsResponse,
  SettingsUpdatePayload,
  StockAnalysisReport,
  StockIdentity,
} from "../types";

export async function searchStocks(query: string): Promise<StockIdentity[]> {
  const res = await fetch(`/api/stocks/search?q=${encodeURIComponent(query)}&limit=12`);
  if (!res.ok) throw new Error("搜索股票失败");
  return res.json();
}

export async function listReports(): Promise<ReportSummaryItem[]> {
  const res = await fetch("/api/reports?limit=60");
  if (!res.ok) throw new Error("加载历史报告失败");
  return res.json();
}

export async function getReport(reportId: string): Promise<StockAnalysisReport> {
  const res = await fetch(`/api/reports/${encodeURIComponent(reportId)}`);
  if (!res.ok) throw new Error("加载报告详情失败");
  return res.json();
}

export async function deleteReport(reportId: string): Promise<void> {
  const res = await fetch(`/api/reports/${encodeURIComponent(reportId)}`, {
    method: "DELETE",
  });
  if (!res.ok) throw new Error("删除报告失败");
}

export async function getSettings(): Promise<SettingsResponse> {
  const res = await fetch("/api/settings");
  if (!res.ok) throw new Error("获取配置失败");
  return res.json();
}

export async function updateSettings(payload: SettingsUpdatePayload): Promise<SettingsResponse> {
  const res = await fetch("/api/settings", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    let detail = "保存配置失败";
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore
    }
    throw new Error(detail);
  }
  return res.json();
}

export async function testLlmSettings(
  payload: SettingsUpdatePayload
): Promise<{ ok: boolean; message: string }> {
  const res = await fetch("/api/settings/test-llm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("测试请求失败");
  return res.json();
}

export interface StreamHandlers {
  onStage?: (data: { step: string; label: string; progress: number; stock?: StockIdentity }) => void;
  onQuantReady?: (data: QuantReadyPayload) => void;
  onDimensionReady?: (data: {
    dimension: string;
    analysis: DimensionAnalysis;
    news_items?: NewsItem[] | null;
    progress: number;
  }) => void;
  onBusinessReady?: (data: {
    business_insight: BusinessDeepDive;
    progress: number;
  }) => void;
  onCompleted?: (data: { report: StockAnalysisReport }) => void;
  onError?: (message: string) => void;
}

export async function streamAnalyzeStock(
  params: { query: string; force_refresh?: boolean; quant_only?: boolean },
  handlers: StreamHandlers,
  signal?: AbortSignal
): Promise<void> {
  const res = await fetch("/api/analyze/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      query: params.query,
      force_refresh: Boolean(params.force_refresh),
      quant_only: Boolean(params.quant_only),
    }),
    signal,
  });

  if (!res.ok || !res.body) {
    throw new Error(`分析接口异常 (${res.status})`);
  }

  const reader = res.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  const processBlock = (block: string) => {
    const lines = block.split(/\r?\n/);
    let eventName = "message";
    const dataLines: string[] = [];
    for (const line of lines) {
      if (line.startsWith("event:")) {
        eventName = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        dataLines.push(line.slice(5).trim());
      }
    }
    if (!dataLines.length) return;
    const raw = dataLines.join("\n");
    try {
      const parsed = JSON.parse(raw);
      if (eventName === "stage") handlers.onStage?.(parsed);
      else if (eventName === "quant_ready") handlers.onQuantReady?.(parsed);
      else if (eventName === "dimension_ready") handlers.onDimensionReady?.(parsed);
      else if (eventName === "business_ready") handlers.onBusinessReady?.(parsed);
      else if (eventName === "completed") handlers.onCompleted?.(parsed);
      else if (eventName === "error") handlers.onError?.(parsed.message || "分析失败");
    } catch {
      // ignore malformed chunk
    }
  };

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() || "";
    for (const part of parts) {
      if (part.trim()) processBlock(part);
    }
  }
  if (buffer.trim()) {
    processBlock(buffer);
  }
}
