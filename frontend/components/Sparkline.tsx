"use client";

import type { ChartPoint } from "@/lib/utils";
import { useI18n } from "@/lib/i18n";

export default function Sparkline({
  points,
  height = 140,
  ariaLabel,
}: {
  points: ChartPoint[];
  height?: number;
  ariaLabel?: string;
}) {
  const { t } = useI18n();
  if (points.length === 0) {
    return <p className="muted rounded-lg border border-dashed border-line p-6 text-center">{t("noData")}</p>;
  }

  const width = 480;
  const pad = { top: 12, right: 12, bottom: 26, left: 12 };
  const values = points.map((point) => point.value);
  const min = Math.min(...values, 0);
  const max = Math.max(...values, min + 1);
  const span = max - min || 1;
  const step = points.length > 1 ? (width - pad.left - pad.right) / (points.length - 1) : 0;
  const coordinates = points.map((point, index) => {
    const x = pad.left + index * step;
    const y = height - pad.bottom - ((point.value - min) / span) * (height - pad.top - pad.bottom);
    return { x, y, point };
  });
  const line = coordinates.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const area = `${pad.left},${height - pad.bottom} ${line} ${(pad.left + (points.length - 1) * step).toFixed(1)},${height - pad.bottom}`;

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      className="h-auto w-full"
      role="img"
      aria-label={ariaLabel ?? `Chart: ${points.map((p) => `${p.label} ${p.value}`).join(", ")}`}
      preserveAspectRatio="xMidYMid meet"
    >
      <line x1={pad.left} x2={width - pad.right} y1={height - pad.bottom} y2={height - pad.bottom} className="stroke-line" strokeWidth="1" />
      <polygon points={area} className="fill-brand/10" />
      <polyline points={line} fill="none" className="stroke-brand" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round" />
      {coordinates.map((c, index) => (
        <g key={`${c.point.label}-${index}`}>
          <circle cx={c.x} cy={c.y} r="3.5" className="fill-brand" />
          <text x={c.x} y={height - 7} textAnchor="middle" className="fill-muted text-[10px]">
            {c.point.label.length > 9 ? `${c.point.label.slice(0, 8)}…` : c.point.label}
          </text>
          <title>{`${c.point.label}: ${c.point.value}`}</title>
        </g>
      ))}
    </svg>
  );
}
