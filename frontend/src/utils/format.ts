export function formatNum(val: number | null | undefined, digits = 2, suffix = ""): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  return `${val.toFixed(digits)}${suffix}`;
}

export function formatSignedPct(val: number | null | undefined, digits = 2): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "--";
  const sign = val > 0 ? "+" : "";
  return `${sign}${val.toFixed(digits)}%`;
}

export function formatWanOrYi(wan: number | null | undefined): string {
  if (wan === null || wan === undefined || Number.isNaN(wan)) return "--";
  const sign = wan > 0 ? "+" : "";
  if (Math.abs(wan) >= 10000) {
    return `${sign}${(wan / 10000).toFixed(2)}亿`;
  }
  return `${sign}${wan.toFixed(0)}万`;
}

// A-share convention: Red = up/positive, Green = down/negative
export function changeColorClass(val: number | null | undefined): string {
  if (val === null || val === undefined || val === 0) return "text-slate-300";
  return val > 0 ? "text-red-400" : "text-emerald-400";
}

export function ratingStyle(rating: string): { bg: string; text: string; border: string } {
  switch (rating) {
    case "强烈关注":
      return {
        bg: "bg-red-500/15",
        text: "text-red-400",
        border: "border-red-500/40",
      };
    case "逢低关注":
      return {
        bg: "bg-amber-500/15",
        text: "text-amber-300",
        border: "border-amber-500/40",
      };
    case "中性观望":
      return {
        bg: "bg-cyan-500/15",
        text: "text-cyan-300",
        border: "border-cyan-500/40",
      };
    case "谨慎回避":
      return {
        bg: "bg-emerald-500/15",
        text: "text-emerald-400",
        border: "border-emerald-500/40",
      };
    default:
      return {
        bg: "bg-slate-700/40",
        text: "text-slate-200",
        border: "border-slate-600",
      };
  }
}

export function stanceStyle(stance: string): string {
  switch (stance) {
    case "看多":
      return "bg-red-500/15 text-red-400 border-red-500/30";
    case "偏多":
      return "bg-orange-500/15 text-orange-300 border-orange-500/30";
    case "中性":
      return "bg-slate-600/30 text-slate-300 border-slate-500/40";
    case "偏空":
      return "bg-teal-500/15 text-teal-300 border-teal-500/30";
    case "看空":
      return "bg-emerald-500/15 text-emerald-400 border-emerald-500/30";
    default:
      return "bg-slate-700/40 text-slate-300 border-slate-600";
  }
}

export function scoreColor(score: number): string {
  if (score >= 78) return "#EF4444";
  if (score >= 62) return "#F59E0B";
  if (score >= 45) return "#38BDF8";
  return "#22C55E";
}
