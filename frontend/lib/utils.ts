import type { WeeklyData } from "./types";

export function cn(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(" ");
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

export function asRecord(value: unknown): Record<string, unknown> {
  return isRecord(value) ? value : {};
}

export function asArray(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

export function asString(value: unknown, fallback = ""): string {
  if (typeof value === "string") return value;
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  return fallback;
}

export function asNumber(value: unknown, fallback: number | null = null): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim() !== "") {
    const parsed = Number(value);
    if (Number.isFinite(parsed)) return parsed;
  }
  return fallback;
}

export function asStringArray(value: unknown): string[] {
  if (Array.isArray(value)) return value.map((item) => asString(item)).filter(Boolean);
  if (isRecord(value)) return Object.values(value).map((item) => asString(item)).filter(Boolean);
  if (typeof value === "string" && value.trim()) return [value];
  return [];
}

export function displayValue(value: unknown, fallback = "—"): string {
  if (value === undefined || value === null || value === "") return fallback;
  if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") {
    return String(value);
  }
  if (Array.isArray(value)) {
    return value.map((item) => displayValue(item, "")).filter(Boolean).join(", ") || fallback;
  }
  if (isRecord(value)) {
    try {
      return JSON.stringify(value);
    } catch {
      return fallback;
    }
  }
  return fallback;
}

export function countWords(text: string): number {
  const trimmed = text.trim();
  if (!trimmed) return 0;
  return trimmed.split(/\s+/).length;
}

export function formatDuration(totalSeconds: number): string {
  const seconds = Math.max(0, Math.floor(totalSeconds));
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  return hours > 0 ? `${hours}:${pad(minutes)}:${pad(rest)}` : `${pad(minutes)}:${pad(rest)}`;
}

export function formatDate(value: unknown): string {
  if (typeof value !== "string" && typeof value !== "number") return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return date.toLocaleString();
}

export function bandRange(range: unknown): string {
  const values = asArray(range).map((item) => asNumber(item)).filter((n): n is number => n !== null);
  if (values.length === 0) return "—";
  if (values.length === 1) return values[0].toFixed(1);
  return `${Math.min(...values).toFixed(1)}–${Math.max(...values).toFixed(1)}`;
}

export interface ChartPoint {
  label: string;
  value: number;
}

export function weekSeries(data: WeeklyData | null | undefined): ChartPoint[] {
  const source = data?.days ?? data?.history ?? data?.data ?? data?.series;
  return asArray(source).map((entry, index) => {
    const record = asRecord(entry);
    const label = asString(record.date ?? record.day ?? record.label ?? record.name, `D${index + 1}`);
    const raw = record.hours ?? record.value ?? record.score ?? record.band ?? record.learning_hours;
    let value = asNumber(raw) ?? 0;
    if (raw === undefined && record.minutes !== undefined) {
      value = (asNumber(record.minutes, 0) ?? 0) / 60;
    }
    return { label, value };
  });
}

export function optionsList(options: unknown): Array<{ value: string; label: string }> {
  if (Array.isArray(options)) {
    return options.map((option, index) => {
      const letter = String.fromCharCode(65 + index);
      return { value: asString(option, letter), label: asString(option, letter) };
    });
  }
  if (isRecord(options)) {
    return Object.entries(options).map(([key, value]) => ({ value: key, label: asString(value, key) }));
  }
  return [];
}

export function answerKey(value: unknown): string {
  return asString(value).trim();
}
