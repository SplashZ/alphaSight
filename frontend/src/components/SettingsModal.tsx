import { useEffect, useState } from "react";
import { CheckCircle2, Loader2, Settings2, Trash2, X, XCircle } from "lucide-react";
import { getSettings, testLlmSettings, updateSettings } from "../api/client";
import type { SettingsResponse, SettingsUpdatePayload } from "../types";

interface SettingsModalProps {
  open: boolean;
  onClose: () => void;
  onSaved: (llmReady: boolean) => void;
}

export function SettingsModal({ open, onClose, onSaved }: SettingsModalProps) {
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [baseUrl, setBaseUrl] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [clearLlmKey, setClearLlmKey] = useState(false);
  const [model, setModel] = useState("");
  const [temperature, setTemperature] = useState(0.2);
  const [timeoutSec, setTimeoutSec] = useState(90);
  const [searchProvider, setSearchProvider] = useState<"none" | "tavily" | "bocha">("none");
  const [searchApiKey, setSearchApiKey] = useState("");
  const [clearSearchKey, setClearSearchKey] = useState(false);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ ok: boolean; message: string } | null>(null);

  useEffect(() => {
    if (!open) return;
    setTestResult(null);
    setClearLlmKey(false);
    setClearSearchKey(false);
    getSettings()
      .then((res) => {
        setSettings(res);
        setBaseUrl(res.llm_base_url);
        setModel(res.llm_model);
        setTemperature(res.llm_temperature);
        setTimeoutSec(res.llm_timeout_seconds);
        setSearchProvider(res.search_provider);
        setApiKey("");
        setSearchApiKey("");
      })
      .catch(() => {});
  }, [open]);

  if (!open) return null;

  const activePreset = settings?.presets.find((p) => p.base_url === baseUrl.trim()) ?? null;
  const originChanged = (() => {
    if (!settings?.llm_base_url || !baseUrl.trim()) return false;
    try {
      const a = new URL(settings.llm_base_url);
      const b = new URL(baseUrl.trim());
      return a.origin.toLowerCase() !== b.origin.toLowerCase();
    } catch {
      return settings.llm_base_url.trim() !== baseUrl.trim();
    }
  })();

  const buildPayload = (): SettingsUpdatePayload => ({
    llm_base_url: baseUrl.trim(),
    llm_api_key: clearLlmKey ? "" : apiKey.trim() ? apiKey.trim() : null,
    llm_model: model.trim(),
    llm_temperature: temperature,
    llm_timeout_seconds: timeoutSec,
    search_provider: searchProvider,
    search_api_key: clearSearchKey ? "" : searchApiKey.trim() ? searchApiKey.trim() : null,
  });

  const handleSave = async () => {
    setSaving(true);
    setTestResult(null);
    try {
      const updated = await updateSettings(buildPayload());
      setSettings(updated);
      setApiKey("");
      setSearchApiKey("");
      setClearLlmKey(false);
      setClearSearchKey(false);
      const isLocal =
        updated.llm_base_url.includes("localhost") || updated.llm_base_url.includes("127.0.0.1");
      onSaved(updated.has_llm_api_key || isLocal);
      onClose();
    } catch (e) {
      setTestResult({ ok: false, message: (e as Error).message || "保存配置失败" });
    } finally {
      setSaving(false);
    }
  };

  const handleTest = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await testLlmSettings(buildPayload());
      setTestResult(res);
    } catch (e) {
      setTestResult({ ok: false, message: String(e) });
    } finally {
      setTesting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-xl rounded-2xl border border-slate-700/80 bg-[#111827] shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-2">
            <Settings2 className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold text-white">模型与联网搜索配置</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="max-h-[75vh] space-y-4 overflow-y-auto px-5 py-4 text-xs">
          {/* Presets */}
          {settings && (
            <div>
              <div className="mb-1.5 font-medium text-slate-300">快速选择大模型预设</div>
              <div className="flex flex-wrap gap-1.5">
                {settings.presets.map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => {
                      setBaseUrl(p.base_url);
                      setModel(p.default_model);
                      setTestResult(null);
                    }}
                    className={`rounded-lg border px-2.5 py-1 transition ${
                      baseUrl.trim() === p.base_url
                        ? "border-cyan-500/60 bg-cyan-500/15 text-cyan-300"
                        : "border-slate-700 bg-[#0B0F17] text-slate-300 hover:border-slate-600"
                    }`}
                  >
                    {p.name}
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-slate-400">OpenAI 兼容 Base URL</label>
              <input
                type="text"
                value={baseUrl}
                onChange={(e) => setBaseUrl(e.target.value)}
                placeholder="https://api.deepseek.com/v1"
                className="w-full rounded-lg border border-slate-700 bg-[#0B0F17] px-3 py-2 text-slate-100 outline-none focus:border-cyan-500"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 flex items-center justify-between gap-2 text-slate-400">
                <span>API Key（本机 DPAPI 加密存储，留空保持不变）</span>
                {originChanged && settings?.has_llm_api_key ? (
                  <span className="text-[11px] text-amber-300">
                    服务地址已变更，需重填新 Key（防旧 Key 误发）
                  </span>
                ) : settings?.has_llm_api_key && !clearLlmKey ? (
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[11px] text-emerald-400">
                      已配置：{settings.llm_api_key_masked}
                    </span>
                    <button
                      type="button"
                      onClick={() => {
                        setClearLlmKey(true);
                        setApiKey("");
                      }}
                      className="inline-flex items-center gap-0.5 rounded px-1.5 py-0.5 text-[10px] text-rose-400 hover:bg-rose-500/15"
                      title="保存时清除已保存的 API Key"
                    >
                      <Trash2 className="h-3 w-3" />
                      清除
                    </button>
                  </div>
                ) : null}
                {clearLlmKey && (
                  <span className="text-[11px] text-amber-300">将在保存后清空 Key</span>
                )}
              </label>
              <input
                type="password"
                autoComplete="new-password"
                spellCheck={false}
                value={apiKey}
                onChange={(e) => {
                  setApiKey(e.target.value);
                  if (e.target.value) setClearLlmKey(false);
                }}
                placeholder={
                  originChanged
                    ? "请输入新服务商对应的 API Key"
                    : clearLlmKey
                      ? "已标记清空，输入新 Key 可取消清空"
                      : settings?.has_llm_api_key
                        ? "输入新 Key 可覆盖，留空保持不变"
                        : "sk-..."
                }
                className="w-full rounded-lg border border-slate-700 bg-[#0B0F17] px-3 py-2 text-slate-100 outline-none focus:border-cyan-500"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="mb-1 block text-slate-400">模型名称 (Model)</label>
              <input
                type="text"
                value={model}
                onChange={(e) => setModel(e.target.value)}
                placeholder="deepseek-chat"
                className="w-full rounded-lg border border-slate-700 bg-[#0B0F17] px-3 py-2 text-slate-100 outline-none focus:border-cyan-500"
              />
              {activePreset && activePreset.models.length > 0 && (
                <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                  <span className="text-[11px] text-slate-500">常用模型：</span>
                  {activePreset.models.map((m) => (
                    <button
                      key={m}
                      type="button"
                      onClick={() => setModel(m)}
                      className={`rounded border px-2 py-0.5 font-mono text-[11px] transition ${
                        model.trim() === m
                          ? "border-cyan-500/50 bg-cyan-500/15 text-cyan-300"
                          : "border-slate-800 bg-[#0B0F17] text-slate-400 hover:border-slate-700 hover:text-slate-200"
                      }`}
                    >
                      {m}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div>
              <label className="mb-1 block text-slate-400">Temperature</label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="1.5"
                value={temperature}
                onChange={(e) => setTemperature(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-[#0B0F17] px-3 py-2 text-slate-100 outline-none focus:border-cyan-500"
              />
            </div>

            <div>
              <label className="mb-1 block text-slate-400">超时(秒)</label>
              <input
                type="number"
                min="15"
                max="300"
                value={timeoutSec}
                onChange={(e) => setTimeoutSec(Number(e.target.value))}
                className="w-full rounded-lg border border-slate-700 bg-[#0B0F17] px-3 py-2 text-slate-100 outline-none focus:border-cyan-500"
              />
            </div>
          </div>

          {/* Optional Web Search */}
          <div className="border-t border-slate-800 pt-3">
            <div className="mb-2 font-medium text-slate-300">
              可选：消息面全网搜索增强（默认已内置东方财富个股新闻 + 上市公司公告 + 机构研报）
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div>
                <label className="mb-1 block text-slate-400">搜索服务</label>
                <select
                  value={searchProvider}
                  onChange={(e) =>
                    setSearchProvider(e.target.value as "none" | "tavily" | "bocha")
                  }
                  className="w-full rounded-lg border border-slate-700 bg-[#0B0F17] px-2.5 py-2 text-slate-100 outline-none focus:border-cyan-500"
                >
                  <option value="none">不启用（仅东方财富）</option>
                  <option value="tavily">Tavily Search</option>
                  <option value="bocha">博查 Bocha AI</option>
                </select>
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1 flex items-center justify-between text-slate-400">
                  <span>搜索 API Key</span>
                  {settings?.has_search_api_key && !clearSearchKey && (
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-[11px] text-emerald-400">
                        已配置：{settings.search_api_key_masked}
                      </span>
                      <button
                        type="button"
                        onClick={() => {
                          setClearSearchKey(true);
                          setSearchApiKey("");
                        }}
                        className="rounded px-1.5 py-0.5 text-[10px] text-rose-400 hover:bg-rose-500/15"
                      >
                        清除
                      </button>
                    </div>
                  )}
                </label>
                <input
                  type="password"
                  autoComplete="new-password"
                  spellCheck={false}
                  value={searchApiKey}
                  onChange={(e) => {
                    setSearchApiKey(e.target.value);
                    if (e.target.value) setClearSearchKey(false);
                  }}
                  disabled={searchProvider === "none"}
                  placeholder={searchProvider === "none" ? "选择搜索服务后填写" : "输入搜索 API Key"}
                  className="w-full rounded-lg border border-slate-700 bg-[#0B0F17] px-3 py-2 text-slate-100 outline-none focus:border-cyan-500 disabled:opacity-40"
                />
              </div>
            </div>
          </div>

          {testResult && (
            <div
              className={`flex items-start gap-2 rounded-lg border p-3 ${
                testResult.ok
                  ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                  : "border-rose-500/40 bg-rose-500/10 text-rose-300"
              }`}
            >
              {testResult.ok ? (
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
              ) : (
                <XCircle className="mt-0.5 h-4 w-4 shrink-0" />
              )}
              <span className="break-all">{testResult.message}</span>
            </div>
          )}
        </div>

        <div className="flex items-center justify-between border-t border-slate-800 px-5 py-3.5">
          <button
            type="button"
            disabled={testing}
            onClick={handleTest}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/80 px-3.5 py-2 text-xs font-medium text-slate-200 transition hover:bg-slate-700 disabled:opacity-50"
          >
            {testing && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            测试模型连通性
          </button>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg px-3.5 py-2 text-xs text-slate-400 hover:text-slate-200"
            >
              取消
            </button>
            <button
              type="button"
              disabled={saving}
              onClick={handleSave}
              className="rounded-lg bg-cyan-600 px-4 py-2 text-xs font-semibold text-white transition hover:bg-cyan-500 disabled:opacity-50"
            >
              {saving ? "保存中..." : "保存配置"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
