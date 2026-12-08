import {
  Activity,
  CheckCircle2,
  Database,
  IndianRupee,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";

import { Badge, type BadgeVariant } from "@/components/ui/Badge";
import { MetricCard } from "@/components/ui/Card";
import { ProgressIndicator } from "@/components/data-display/DataDisplay";
import type { DatasetValidationSummary } from "@/types/api";

export function RevenueMetric({
  connectedValue,
  subtitle,
}: {
  connectedValue?: string;
  subtitle?: string;
}) {
  const isConnected = Boolean(connectedValue);
  return (
    <MetricCard
      label="Total Revenue (INR)"
      value={connectedValue ?? "—"}
      statusLabel={isConnected ? "Verified Python KPI" : "Analytics not connected yet"}
      statusVariant={isConnected ? "success" : "neutral"}
      helperText={
        subtitle ??
        "Deterministic revenue calculation connects in Phase 5."
      }
      icon={<IndianRupee className="h-4 w-4" />}
      accentTone="default"
    />
  );
}

export function ProfitMetric({
  label,
  connectedValue,
  subtitle,
  tone = "lime",
}: {
  label: string;
  connectedValue?: string;
  subtitle?: string;
  tone?: "lime" | "plum" | "coral";
}) {
  const isConnected = Boolean(connectedValue);
  return (
    <MetricCard
      label={label}
      value={connectedValue ?? "—"}
      statusLabel={isConnected ? "Verified Python KPI" : "Analytics not connected yet"}
      statusVariant={isConnected ? "success" : "neutral"}
      helperText={
        subtitle ??
        "Awaiting Phase 5 Pandas profitability calculation engine."
      }
      icon={<TrendingUp className="h-4 w-4" />}
      accentTone={tone}
    />
  );
}

export function DataQualityIndicator({
  summary,
}: {
  summary: DatasetValidationSummary | null;
}) {
  if (!summary || !summary.available) {
    return (
      <div className="rounded-md border border-border-default bg-surface-elevated p-4">
        <div className="flex items-center justify-between gap-2">
          <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-text-secondary">
            Data Quality Indicator
          </span>
          <Badge variant="neutral">Pending</Badge>
        </div>
        <p className="mt-2 text-xs text-text-secondary">
          Connect the backend to inspect CSV completeness and schema checks.
        </p>
      </div>
    );
  }

  const totalCells = Math.max(1, summary.row_count * summary.column_count);
  const validCells = totalCells - summary.missing_values.total_missing_cells;
  const completenessPct = (validCells / totalCells) * 100;

  return (
    <div className="rounded-md border border-border-default bg-surface-elevated p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-ink" />
          <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-text-secondary">
            Data Quality Indicator
          </span>
        </div>
        <Badge variant={summary.is_valid ? "success" : "critical"} dot>
          {summary.is_valid ? "Schema Validated" : "Schema Issues"}
        </Badge>
      </div>

      <ProgressIndicator
        label="Cell Completeness"
        value={completenessPct}
        tone="lime"
      />

      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-text-secondary">
        <span>
          Missing cells:{" "}
          <strong className="font-mono text-ink">
            {summary.missing_values.total_missing_cells}
          </strong>
        </span>
        <span>
          &quot;None&quot; campaign category:{" "}
          <strong className="font-mono text-ink">
            {summary.marketing_campaign_none_preserved ? "Preserved" : "Unverified"}
          </strong>
        </span>
      </div>
    </div>
  );
}

export function InsightSeverityBadge({
  severity,
}: {
  severity: "high" | "medium" | "low" | "info";
}) {
  const map: Record<typeof severity, { variant: BadgeVariant; text: string }> = {
    high: { variant: "critical", text: "Critical Leak" },
    medium: { variant: "warning", text: "Watch" },
    low: { variant: "success", text: "Growth Lever" },
    info: { variant: "informational", text: "AI Brief" },
  };
  const cfg = map[severity];
  return (
    <Badge variant={cfg.variant} dot>
      {cfg.text}
    </Badge>
  );
}

export function DatasetStatusIndicator({
  backendReachable,
  available,
  registeredInDb,
  filename,
  rowCount,
}: {
  backendReachable: boolean;
  available: boolean;
  registeredInDb: boolean;
  filename?: string;
  rowCount?: number;
}) {
  const statusVariant: BadgeVariant = !backendReachable
    ? "critical"
    : available && registeredInDb
      ? "success"
      : available
        ? "warning"
        : "critical";

  const label = !backendReachable
    ? "Backend Offline"
    : available && registeredInDb
      ? "Sample Active in DB"
      : available
        ? "CSV Ready (Unregistered)"
        : "Dataset Missing";

  return (
    <div className="inline-flex flex-wrap items-center gap-2 rounded-md border border-border-default bg-surface-elevated px-3 py-1.5 text-xs">
      {registeredInDb ? (
        <CheckCircle2 className="h-3.5 w-3.5 text-text-signal" />
      ) : backendReachable ? (
        <Database className="h-3.5 w-3.5 text-text-secondary" />
      ) : (
        <Activity className="h-3.5 w-3.5 text-alert" />
      )}
      <span className="font-mono font-medium text-ink truncate max-w-[200px]">
        {filename || "profitpilot_retail_business.csv"}
      </span>
      {typeof rowCount === "number" && rowCount > 0 && (
        <span className="hidden font-mono text-[11px] text-text-muted sm:inline tabular-nums">
          ({rowCount.toLocaleString()} rows)
        </span>
      )}
      <Badge variant={statusVariant}>{label}</Badge>
    </div>
  );
}
