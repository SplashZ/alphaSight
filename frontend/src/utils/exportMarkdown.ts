import type { StockAnalysisReport } from "../types";

export function buildReportMarkdown(r: StockAnalysisReport): string {
  const lines: string[] = [];
  const { stock, quote, advice, business_insight: bi, dimensions } = r;

  lines.push(`# ${stock.name}（${stock.ts_code}）多维度智能投研报告`);
  lines.push("");
  lines.push(
    `> 生成时间：${r.created_at} ｜ 分析引擎：${
      r.analysis_mode === "llm" ? `AI 多维协同 (${r.llm_model})` : "纯量化基准引擎"
    } ｜ 数据完整度：${r.data_completeness.score}%`
  );
  lines.push("");

  lines.push("## 一、核心行情与综合决策");
  lines.push(
    `- **最新价**：${quote.price ?? "--"}（${
      quote.change_pct !== null && quote.change_pct !== undefined
        ? `${quote.change_pct > 0 ? "+" : ""}${quote.change_pct.toFixed(2)}%`
        : "--"
    }）｜ **PE(TTM)**：${quote.pe_ttm ?? "--"} ｜ **PB**：${quote.pb ?? "--"} ｜ **总市值**：${
      quote.total_market_cap ? `${quote.total_market_cap.toFixed(1)}亿` : "--"
    }`
  );
  lines.push(`- **综合评分与评级**：**${advice.overall_score} / 100（${advice.rating}）**`);
  lines.push(`- **一句话结论**：${advice.one_line_verdict}`);
  lines.push("");
  lines.push(advice.executive_summary);
  lines.push("");
  lines.push(`**多维度交叉验证**：${advice.cross_validation}`);
  lines.push("");

  const kp = advice.key_price_levels;
  lines.push("### 关键参考价位");
  lines.push(
    `- 现价：\`${kp.current_price}\` ｜ 支撑区间：\`${kp.support_zone.join(" ~ ")}\` ｜ 压力区间：\`${kp.resistance_zone.join(
      " ~ "
    )}\` ｜ 风控止损参考：\`${kp.stop_loss_ref ?? "--"}\``
  );
  if (kp.note) lines.push(`- 说明：${kp.note}`);
  lines.push("");

  lines.push("### 分周期策略建议");
  for (const hs of advice.horizon_strategies) {
    lines.push(`- **${hs.horizon} · ${hs.action}**：${hs.rationale}`);
  }
  lines.push("");

  lines.push("### 多空核心论据");
  lines.push("- **看多论据**：");
  for (const b of advice.bull_points) lines.push(`  - ${b}`);
  lines.push("- **看空与压制**：");
  for (const b of advice.bear_points) lines.push(`  - ${b}`);
  lines.push("");

  if (bi) {
    lines.push("## 二、王牌产品、主营业务与未来关键事件提醒");
    lines.push(bi.overview);
    lines.push("");

    if (bi.flagship_products && bi.flagship_products.length > 0) {
      lines.push("### 王牌核心产品深度剖析");
      for (const p of bi.flagship_products) {
        lines.push(`#### ${p.product_name}（${p.tag}）`);
        lines.push(`- **技术水平与壁垒**：${p.tech_level_detail}`);
        lines.push(`- **盈利与毛利率**：${p.gross_margin_and_profitability}`);
        lines.push(`- **国内地位与市占率**：${p.domestic_position_and_share}`);
        lines.push(`- **全球地位与国际龙头对标**：${p.global_position_and_benchmarks}`);
        if (p.key_customers_and_moat) {
          lines.push(`- **头部客户与护城河**：${p.key_customers_and_moat}`);
        }
        lines.push("");
      }
    }

    if (bi.high_growth_businesses.length > 0) {
      lines.push("### 高增长 / 第二曲线业务");
      for (const b of bi.high_growth_businesses) {
        lines.push(
          `- **${b.name}**（${b.development_stage}｜${b.revenue_share_hint}）：${b.current_status}`
        );
      }
      lines.push("");
    }

    if (bi.core_businesses.length > 0) {
      lines.push("### 主营核心压舱石业务");
      for (const b of bi.core_businesses) {
        lines.push(
          `- **${b.name}**（${b.development_stage}｜${b.revenue_share_hint}）：${b.current_status}`
        );
      }
      lines.push("");
    }

    if (bi.upcoming_event_alerts.length > 0) {
      lines.push("### 未来关键事件与节点提醒");
      for (const ev of bi.upcoming_event_alerts) {
        lines.push(
          `- **[${ev.importance}优先级 · ${ev.category} · ${ev.impact_direction}] ${ev.event_title}**（窗口：${ev.expected_window}｜波及业务：${ev.affected_business}）`
        );
        lines.push(`  - 传导机制：${ev.impact_mechanism}`);
        if (ev.watch_signal) lines.push(`  - 跟踪信号：${ev.watch_signal}`);
      }
      lines.push("");
    }
  }

  lines.push("## 三、四维度专项深度分析");
  for (const key of ["fundamental", "technical", "capital", "news"] as const) {
    const d = dimensions[key];
    if (!d) continue;
    lines.push(`### ${d.title}（${d.score}分 · ${d.stance}）`);
    lines.push(`> ${d.summary}`);
    lines.push("");
    lines.push(d.detailed_analysis);
    lines.push("");
    if (d.highlights.length) {
      lines.push("- **积极信号**：" + d.highlights.join("；"));
    }
    if (d.risks.length) {
      lines.push("- **关注风险**：" + d.risks.join("；"));
    }
    lines.push("");
  }

  lines.push("---");
  lines.push(advice.disclaimer);
  return lines.join("\n");
}

export function downloadReportMarkdown(report: StockAnalysisReport): void {
  const md = buildReportMarkdown(report);
  const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  const datePart = report.created_at.slice(0, 10) || "report";
  a.href = url;
  a.download = `${report.stock.symbol}_${report.stock.name}_投研报告_${datePart}.md`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
