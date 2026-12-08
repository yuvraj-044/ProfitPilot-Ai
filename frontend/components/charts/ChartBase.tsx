"use client";

import type { ReactNode } from "react";
import { BarChart2 } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { ChartCard } from "@/components/ui/Card";
import { EmptyState, LoadingSkeleton } from "@/components/feedback/Feedback";
import { ChartLegend, type ChartLegendItem } from "@/components/data-display/DataDisplay";
import { colors } from "@/lib/design-tokens";

export interface ChartSeriesConfig {
  dataKey: string;
  label: string;
  color: string;
  dashed?: boolean;
}

export const EDITORIAL_AXIS_PROPS = {
  tick: {
    fontSize: 11,
    fill: colors.chart.axis,
    fontFamily: "var(--font-ibm-plex-mono), monospace",
  },
  axisLine: { stroke: colors.border.subtle },
  tickLine: false,
} as const;

export const EDITORIAL_GRID_PROPS = {
  stroke: colors.chart.grid,
  strokeDasharray: "3 3",
  vertical: false,
} as const;

interface CustomTooltipPayloadItem {
  name?: string;
  value?: number | string;
  color?: string;
}

interface CustomTooltipProps {
  active?: boolean;
  payload?: CustomTooltipPayloadItem[];
  label?: string;
  unitLabel?: string;
  designPreviewOnly?: boolean;
}

export function EditorialChartTooltip({
  active,
  payload,
  label,
  unitLabel,
  designPreviewOnly = false,
}: CustomTooltipProps) {
  if (!active || !payload || payload.length === 0) return null;

  return (
    <div className="rounded-md border border-ink bg-surface-elevated px-3 py-2 shadow-sm">
      {designPreviewOnly && (
        <p className="mb-1 font-mono text-[10px] uppercase tracking-wider text-text-plum">
          Design Preview Placeholder
        </p>
      )}
      {label && (
        <p className="font-mono text-[11px] font-semibold text-ink">{label}</p>
      )}
      <div className="mt-1 space-y-1">
        {payload.map((entry, idx) => (
          <div key={`${entry.name}-${idx}`} className="flex items-center gap-2 text-xs">
            <span
              className="h-2 w-2 rounded-full"
              style={{ backgroundColor: entry.color || colors.chart.primary }}
            />
            <span className="text-text-secondary">{entry.name}:</span>
            <span className="font-mono font-semibold tabular-nums text-ink">
              {entry.value}
              {unitLabel ? ` ${unitLabel}` : ""}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

export interface ChartShellProps {
  title: string;
  subtitle?: string;
  loading?: boolean;
  isEmpty?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  designPreviewOnly?: boolean;
  legendItems?: ChartLegendItem[];
  headerAction?: ReactNode;
  footer?: ReactNode;
  height?: number;
  children: ReactNode;
  className?: string;
}

export function ChartShell({
  title,
  subtitle,
  loading = false,
  isEmpty = false,
  emptyTitle = "Analytics not connected yet",
  emptyDescription = "Deterministic chart series will appear once Phase 5 analytics endpoints are wired.",
  designPreviewOnly = false,
  legendItems,
  headerAction,
  footer,
  height = 240,
  children,
  className,
}: ChartShellProps) {
  const badge = designPreviewOnly ? (
    <Badge variant="informational">Design Preview Only</Badge>
  ) : undefined;

  return (
    <ChartCard
      title={title}
      subtitle={subtitle}
      badge={badge}
      headerAction={headerAction}
      footer={
        footer ??
        (legendItems && legendItems.length > 0 ? (
          <ChartLegend items={legendItems} />
        ) : undefined)
      }
      className={className}
    >
      {loading ? (
        <div style={{ minHeight: height }} className="flex flex-col justify-center">
          <LoadingSkeleton lines={5} />
        </div>
      ) : isEmpty ? (
        <EmptyState
          title={emptyTitle}
          description={emptyDescription}
          icon={<BarChart2 className="h-5 w-5" />}
          className="min-h-[220px]"
        />
      ) : (
        <div
          style={{ height }}
          className="w-full min-w-0"
          role="img"
          aria-label={title}
        >
          {children}
        </div>
      )}
    </ChartCard>
  );
}
