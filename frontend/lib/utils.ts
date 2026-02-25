import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: any[]) {
  return twMerge(clsx(inputs));
}

export function clamp(n: number, lo = 0, hi = 100) {
  return Math.max(lo, Math.min(hi, n));
}

export function riskCategory(score: number) {
  const s = clamp(score);
  if (s >= 67) return "High";
  if (s >= 34) return "Medium";
  return "Low";
}

export function riskGlow(score: number) {
  const s = clamp(score);
  if (s >= 67) return "glow-high";
  if (s >= 34) return "glow-medium";
  return "glow-low";
}

export function formatMoney(v: number, currency = "KZT") {
  try {
    return new Intl.NumberFormat(undefined, {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(v);
  } catch {
    return `${Math.round(v).toLocaleString()} ${currency}`;
  }
}

export function formatCompactMoney(v: number, currency = "KZT") {
  const n = Number(v) || 0;
  const abs = Math.abs(n);

  const suffix = abs >= 1_000_000 ? "M" : abs >= 1_000 ? "K" : "";
  const denom = abs >= 1_000_000 ? 1_000_000 : abs >= 1_000 ? 1_000 : 1;

  const val = denom === 1 ? Math.round(n) : Math.round((n / denom) * 10) / 10;
  return `${val}${suffix}`;
}

// Versioned storage key so switching backend/env doesn't "freeze" the UI on one old analysis.
function storageKey() {
  const host = typeof window === "undefined" ? "ssr" : window.location.host;
  return `tenderguard:last_analysis:v2:${host}`;
}

const MAX_AGE_MS = 2 * 60 * 60 * 1000; // 2 hours

function isMostlyDemo(v: any) {
  const p = v?.price_intelligence?.data_source;
  const h = v?.history_intelligence?.data_source;
  const hasRealText = String(v?.spec_text ?? "").trim().length > 40;
  const risk = Number(v?.risk_score ?? 0);

  const demoish =
    (p === "demo" || p === undefined || p === null) &&
    (h === "demo" || h === undefined || h === null);

  if (demoish && !hasRealText) return true;
  if (demoish && (risk === 0 || risk === 11 || risk === 27)) return true;

  return false;
}

export function saveAnalysis(v: any) {
  if (typeof window === "undefined") return;
  if (!v) return;
  if (isMostlyDemo(v)) return;

  const payload = { __ts: Date.now(), data: v };
  try {
    localStorage.setItem(storageKey(), JSON.stringify(payload));
  } catch {
    // ignore
  }
}

export function loadAnalysis<T = any>(): T | null {
  if (typeof window === "undefined") return null;
  const s = localStorage.getItem(storageKey());
  if (!s) return null;

  try {
    const obj = JSON.parse(s) as any;
    const ts = Number(obj?.__ts ?? 0);
    if (!ts || Date.now() - ts > MAX_AGE_MS) return null;

    const data = obj?.data ?? null;
    if (!data) return null;
    if (isMostlyDemo(data)) return null;

    return data as T;
  } catch {
    return null;
  }
}

export function clearSavedAnalysis() {
  if (typeof window === "undefined") return;
  try {
    localStorage.removeItem(storageKey());
  } catch {
    // ignore
  }
}