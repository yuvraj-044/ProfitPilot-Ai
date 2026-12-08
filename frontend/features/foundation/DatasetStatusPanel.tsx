"use client";

import { motion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Database,
  FileSpreadsheet,
  RefreshCw,
  Server,
} from "lucide-react";

import { apiClient } from "@/lib/api";
import type { SystemStatusState } from "@/hooks/useSystemStatus";

interface DatasetStatusPanelProps {
  status: SystemStatusState;
}

export function DatasetStatusPanel({ status }: DatasetStatusPanelProps) {
  const {
    loading,
    registering,
    backendReachable,
    error,
    actionMessage,
    health,
    sampleSummary,
    preview,
    refresh,
    registerSampleDataset,
  } = status;

  return (
    <motion.section
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-6"
    >
      {/* Connectivity & Infrastructure Status Row */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {/* Backend API Check */}
        <div className="rounded border border-border-default bg-surface-secondary p-4">
          <div className="flex items-center justify-between">
            <span className="font-mono text-xs uppercase tracking-wider text-text-secondary">
              Backend API
            </span>
            <Server className="h-4 w-4 text-text-secondary" />
          </div>
          <div className="mt-3 flex items-center gap-2">
            {loading ? (
              <span className="font-mono text-sm text-text-muted">
                Checking connectivity...
              </span>
            ) : backendReachable && health ? (
              <>
                <CheckCircle2 className="h-4 w-4 text-text-signal" />
                <span className="font-semibold text-ink">
                  Connected ({health.application.version})
                </span>
              </>
            ) : (
              <>
                <AlertTriangle className="h-4 w-4 text-alert" />
                <span className="font-semibold text-text-alert">Unreachable</span>
              </>
            )}
          </div>
          <p className="mt-2 truncate font-mono text-xs text-text-muted">
            {apiClient.getBaseUrl()}
          </p>
        </div>

        {/* SQLite Database Check */}
        <div className="rounded border border-border-default bg-surface-secondary p-4">
          <div className="flex items-center justify-between">
            <span className="font-mono text-xs uppercase tracking-wider text-text-secondary">
              SQLite Database
            </span>
            <Database className="h-4 w-4 text-text-secondary" />
          </div>
          <div className="mt-3 flex items-center gap-2">
            {health?.database.connected ? (
              <>
                <CheckCircle2 className="h-4 w-4 text-text-signal" />
                <span className="font-semibold text-ink">Connected</span>
              </>
            ) : (
              <>
                <AlertTriangle className="h-4 w-4 text-text-muted" />
                <span className="font-semibold text-text-secondary">
                  {loading ? "Checking..." : "Unavailable"}
                </span>
              </>
            )}
          </div>
          <p className="mt-2 font-mono text-xs text-text-muted">
            {health?.database.detail || "Awaiting health check"}
          </p>
        </div>

        {/* Groq Provider Config Check */}
        <div className="rounded border border-border-default bg-surface-secondary p-4">
          <div className="flex items-center justify-between">
            <span className="font-mono text-xs uppercase tracking-wider text-text-secondary">
              Groq Provider
            </span>
            <Cpu className="h-4 w-4 text-accent" />
          </div>
          <div className="mt-3 flex items-center gap-2">
            <span
              className={`rounded border px-2 py-0.5 font-mono text-xs font-medium ${
                health?.groq.configured
                  ? "border-ink bg-signal/30 text-text-signal"
                  : "border-accent bg-accent/15 text-ink"
              }`}
            >
              {health ? health.groq.status.toUpperCase() : "UNKNOWN"}
            </span>
            {health?.groq.model && (
              <span className="truncate font-mono text-xs text-text-secondary">
                {health.groq.model}
              </span>
            )}
          </div>
          <p className="mt-2 text-xs text-text-secondary">
            {health?.groq.message || "Configuration checked on backend only."}
          </p>
        </div>
      </div>

      {/* Dataset Connection Status Area */}
      <div className="rounded border border-ink bg-surface-secondary p-5 sm:p-6">
        <div className="flex flex-col gap-4 border-b border-border-subtle pb-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-start gap-3">
            <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded border border-border-default bg-canvas">
              <FileSpreadsheet className="h-5 w-5 text-ink" />
            </div>
            <div>
              <h2 className="font-display text-2xl text-ink">
                Dataset Connection Status
              </h2>
              <p className="text-sm text-text-secondary">
                Sample retail dataset verification and SQLite metadata registration.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => void refresh()}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded border border-ink bg-canvas px-3.5 py-2 text-sm font-medium text-ink transition-colors hover:bg-surface-tertiary disabled:opacity-50"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              Check API
            </button>

            <button
              type="button"
              onClick={() => void registerSampleDataset()}
              disabled={!backendReachable || !sampleSummary?.available || registering}
              className="inline-flex items-center gap-2 rounded border border-ink bg-signal px-4 py-2 text-sm font-semibold text-text-signal transition-colors hover:brightness-95 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {registering
                ? "Registering..."
                : sampleSummary?.registered_in_db
                  ? "Registered in Database"
                  : "Register Sample Dataset"}
            </button>
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2.5 rounded border border-alert bg-alert/10 p-3.5 text-sm text-text-alert"
          >
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {actionMessage && (
          <div className="mt-4 flex items-start gap-2.5 rounded border border-ink bg-signal/25 p-3.5 text-sm text-text-signal">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{actionMessage}</span>
          </div>
        )}

        {sampleSummary ? (
          <div className="mt-5 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2 rounded border border-border-subtle bg-canvas px-4 py-3">
              <div>
                <p className="text-sm font-semibold text-ink">
                  {sampleSummary.dataset_name}
                </p>
                <p className="font-mono text-xs text-text-secondary">
                  {sampleSummary.original_filename} • Currency:{" "}
                  {sampleSummary.currency}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`rounded px-2.5 py-1 font-mono text-xs font-medium ${
                    sampleSummary.available && sampleSummary.is_valid
                      ? "bg-signal/35 text-text-signal"
                      : "bg-alert/20 text-text-alert"
                  }`}
                >
                  {sampleSummary.available
                    ? sampleSummary.is_valid
                      ? "CSV VALIDATED"
                      : "VALIDATION FAILED"
                    : "CSV MISSING"}
                </span>
                <span
                  className={`rounded border px-2.5 py-1 font-mono text-xs ${
                    sampleSummary.registered_in_db
                      ? "border-ink bg-surface-secondary text-ink"
                      : "border-border-default text-text-secondary"
                  }`}
                >
                  {sampleSummary.registered_in_db
                    ? "DB REGISTERED"
                    : "NOT REGISTERED"}
                </span>
              </div>
            </div>

            {sampleSummary.available && (
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
                <div className="rounded border border-border-subtle bg-canvas p-3">
                  <p className="font-mono text-[11px] uppercase text-text-secondary">
                    Rows
                  </p>
                  <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-ink">
                    {sampleSummary.row_count.toLocaleString()}
                  </p>
                </div>
                <div className="rounded border border-border-subtle bg-canvas p-3">
                  <p className="font-mono text-[11px] uppercase text-text-secondary">
                    Columns
                  </p>
                  <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-ink">
                    {sampleSummary.column_count}
                  </p>
                </div>
                <div className="rounded border border-border-subtle bg-canvas p-3">
                  <p className="font-mono text-[11px] uppercase text-text-secondary">
                    Customers
                  </p>
                  <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-ink">
                    {sampleSummary.unique_customers}
                  </p>
                </div>
                <div className="rounded border border-border-subtle bg-canvas p-3">
                  <p className="font-mono text-[11px] uppercase text-text-secondary">
                    Products
                  </p>
                  <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-ink">
                    {sampleSummary.unique_products}
                  </p>
                </div>
                <div className="rounded border border-border-subtle bg-canvas p-3">
                  <p className="font-mono text-[11px] uppercase text-text-secondary">
                    Employees
                  </p>
                  <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-ink">
                    {sampleSummary.unique_employees}
                  </p>
                </div>
                <div className="rounded border border-border-subtle bg-canvas p-3">
                  <p className="font-mono text-[11px] uppercase text-text-secondary">
                    Missing Cells
                  </p>
                  <p className="mt-1 font-mono text-xl font-semibold tabular-nums text-ink">
                    {sampleSummary.missing_values.total_missing_cells}
                  </p>
                </div>
              </div>
            )}

            {sampleSummary.available && (
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <div className="rounded border border-border-subtle bg-canvas p-4">
                  <h3 className="font-mono text-xs font-medium uppercase tracking-wider text-text-secondary">
                    Validation Details
                  </h3>
                  <dl className="mt-3 space-y-2 text-sm">
                    <div className="flex justify-between gap-4">
                      <dt className="text-text-secondary">Date Range</dt>
                      <dd className="font-mono text-ink">
                        {sampleSummary.date_range.start} →{" "}
                        {sampleSummary.date_range.end}
                      </dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-text-secondary">
                        Categories / Regions / Channels
                      </dt>
                      <dd className="font-mono text-ink">
                        {sampleSummary.unique_categories} /{" "}
                        {sampleSummary.unique_regions} /{" "}
                        {sampleSummary.unique_sales_channels}
                      </dd>
                    </div>
                    <div className="flex justify-between gap-4">
                      <dt className="text-text-secondary">
                        Campaign &quot;None&quot; Preserved
                      </dt>
                      <dd className="font-mono text-ink">
                        {sampleSummary.marketing_campaign_none_preserved
                          ? `Yes (${sampleSummary.marketing_campaign_values.None ?? 0} rows)`
                          : "No"}
                      </dd>
                    </div>
                  </dl>
                </div>

                <div className="rounded border border-border-subtle bg-canvas p-4">
                  <h3 className="font-mono text-xs font-medium uppercase tracking-wider text-text-secondary">
                    Missing Values Breakdown
                  </h3>
                  {Object.keys(sampleSummary.missing_values.columns_with_missing)
                    .length === 0 ? (
                    <p className="mt-3 text-sm text-text-secondary">
                      No missing cells detected.
                    </p>
                  ) : (
                    <dl className="mt-3 space-y-2 text-sm">
                      {Object.entries(
                        sampleSummary.missing_values.columns_with_missing
                      ).map(([col, count]) => (
                        <div key={col} className="flex justify-between gap-4">
                          <dt className="font-mono text-xs text-text-secondary">
                            {col}
                          </dt>
                          <dd className="font-mono text-xs font-semibold tabular-nums text-ink">
                            {count} missing
                          </dd>
                        </div>
                      ))}
                    </dl>
                  )}
                </div>
              </div>
            )}

            {preview && preview.records.length > 0 && (
              <div className="rounded border border-border-subtle bg-canvas p-4">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="font-mono text-xs font-medium uppercase tracking-wider text-text-secondary">
                    Sample Preview ({preview.returned_rows} of{" "}
                    {preview.total_rows.toLocaleString()} rows)
                  </h3>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-border-default font-mono text-text-secondary">
                        <th className="py-2 pr-4">order_id</th>
                        <th className="py-2 pr-4">order_date</th>
                        <th className="py-2 pr-4">product_name</th>
                        <th className="py-2 pr-4">category</th>
                        <th className="py-2 pr-4">sales_channel</th>
                        <th className="py-2 pr-4">marketing_campaign</th>
                        <th className="py-2 text-right">revenue_inr</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border-subtle font-mono">
                      {preview.records.map((row, idx) => (
                        <tr key={`${String(row.order_id ?? idx)}`}>
                          <td className="py-2 pr-4 text-ink">
                            {String(row.order_id ?? "")}
                          </td>
                          <td className="py-2 pr-4 text-text-secondary">
                            {String(row.order_date ?? "")}
                          </td>
                          <td className="py-2 pr-4 font-sans text-ink">
                            {String(row.product_name ?? "")}
                          </td>
                          <td className="py-2 pr-4 font-sans text-text-secondary">
                            {String(row.category ?? "")}
                          </td>
                          <td className="py-2 pr-4 font-sans text-text-secondary">
                            {String(row.sales_channel ?? "")}
                          </td>
                          <td className="py-2 pr-4 font-sans text-text-secondary">
                            {row.marketing_campaign === null
                              ? "—"
                              : String(row.marketing_campaign)}
                          </td>
                          <td className="py-2 text-right tabular-nums text-ink">
                            {row.revenue_inr !== null &&
                            row.revenue_inr !== undefined
                              ? `₹${Number(row.revenue_inr).toLocaleString("en-IN")}`
                              : "—"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        ) : (
          <p className="mt-4 text-sm text-text-secondary">
            {loading
              ? "Inspecting backend dataset availability..."
              : "Connect the FastAPI backend to inspect and register the sample retail dataset."}
          </p>
        )}
      </div>
    </motion.section>
  );
}
