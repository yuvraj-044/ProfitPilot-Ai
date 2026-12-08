"use client";

import type { ReactNode } from "react";
import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight } from "lucide-react";

import { Button } from "@/components/ui/Button";
import { SearchInput } from "@/components/ui/Input";
import { cn } from "@/lib/utils";

export interface DataTableColumn<T> {
  key: string;
  header: string;
  align?: "left" | "right";
  numeric?: boolean;
  sortable?: boolean;
  render: (row: T) => ReactNode;
}

export interface DataTableProps<T> {
  columns: DataTableColumn<T>[];
  rows: T[];
  rowKey: (row: T, index: number) => string;
  sortKey?: string;
  sortDirection?: "asc" | "desc";
  onSort?: (key: string) => void;
  emptyMessage?: string;
  className?: string;
}

export function DataTable<T>({
  columns,
  rows,
  rowKey,
  sortKey,
  sortDirection,
  onSort,
  emptyMessage = "No records to display.",
  className,
}: DataTableProps<T>) {
  return (
    <div
      className={cn(
        "overflow-hidden rounded-md border border-border-default bg-surface-elevated",
        className
      )}
    >
      {/* Desktop / Laptop horizontal scroll table */}
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full border-collapse text-left text-[13px]">
          <thead>
            <tr className="border-b border-border-default bg-surface-secondary/75">
              {columns.map((col) => (
                <th
                  key={col.key}
                  scope="col"
                  className={cn(
                    "whitespace-nowrap px-4 py-2.5 font-mono text-[11px] font-semibold uppercase tracking-wider text-text-secondary",
                    col.align === "right" && "text-right"
                  )}
                >
                  {col.sortable && onSort ? (
                    <button
                      type="button"
                      onClick={() => onSort(col.key)}
                      className="inline-flex items-center gap-1 hover:text-ink"
                    >
                      <span>{col.header}</span>
                      {sortKey === col.key &&
                        (sortDirection === "asc" ? (
                          <ArrowUp className="h-3 w-3" />
                        ) : (
                          <ArrowDown className="h-3 w-3" />
                        ))}
                    </button>
                  ) : (
                    col.header
                  )}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border-subtle">
            {rows.length === 0 ? (
              <tr>
                <td
                  colSpan={columns.length}
                  className="px-4 py-8 text-center text-sm text-text-secondary"
                >
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              rows.map((row, idx) => (
                <tr
                  key={rowKey(row, idx)}
                  className="transition-colors hover:bg-surface-secondary/50"
                >
                  {columns.map((col) => (
                    <td
                      key={col.key}
                      className={cn(
                        "whitespace-nowrap px-4 py-2.5 text-ink",
                        col.align === "right" && "text-right",
                        col.numeric && "font-mono tabular-nums"
                      )}
                    >
                      {col.render(row)}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Mobile & small-tablet stacked card rows (no horizontal squeeze) */}
      <div className="divide-y divide-border-subtle md:hidden">
        {rows.length === 0 ? (
          <p className="px-4 py-6 text-center text-sm text-text-secondary">
            {emptyMessage}
          </p>
        ) : (
          rows.map((row, idx) => (
            <div key={rowKey(row, idx)} className="space-y-1.5 p-3.5">
              {columns.map((col) => (
                <div
                  key={col.key}
                  className="flex items-baseline justify-between gap-3 text-xs"
                >
                  <span className="font-mono text-[10px] uppercase tracking-wider text-text-muted">
                    {col.header}
                  </span>
                  <span
                    className={cn(
                      "text-right text-ink",
                      col.numeric && "font-mono tabular-nums font-medium"
                    )}
                  >
                    {col.render(row)}
                  </span>
                </div>
              ))}
            </div>
          ))
        )}
      </div>
    </div>
  );
}

export function TableToolbar({
  searchValue,
  onSearchChange,
  searchPlaceholder = "Filter records...",
  summaryText,
  actions,
  className,
}: {
  searchValue: string;
  onSearchChange: (val: string) => void;
  searchPlaceholder?: string;
  summaryText?: string;
  actions?: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between",
        className
      )}
    >
      <div className="w-full sm:max-w-xs">
        <SearchInput
          value={searchValue}
          onChange={(e) => onSearchChange(e.target.value)}
          onClear={() => onSearchChange("")}
          placeholder={searchPlaceholder}
          aria-label={searchPlaceholder}
        />
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3 sm:justify-end">
        {summaryText && (
          <span className="font-mono text-xs text-text-secondary tabular-nums">
            {summaryText}
          </span>
        )}
        {actions}
      </div>
    </div>
  );
}

export function Pagination({
  page,
  totalPages,
  onPageChange,
  className,
}: {
  page: number;
  totalPages: number;
  onPageChange: (nextPage: number) => void;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "flex flex-wrap items-center justify-between gap-3 text-xs",
        className
      )}
    >
      <span className="font-mono text-text-secondary tabular-nums">
        Page {page} of {Math.max(1, totalPages)}
      </span>
      <div className="flex items-center gap-2">
        <Button
          variant="outline"
          size="sm"
          disabled={page <= 1}
          leftIcon={<ChevronLeft className="h-3.5 w-3.5" />}
          onClick={() => onPageChange(page - 1)}
        >
          Previous
        </Button>
        <Button
          variant="outline"
          size="sm"
          disabled={page >= totalPages}
          rightIcon={<ChevronRight className="h-3.5 w-3.5" />}
          onClick={() => onPageChange(page + 1)}
        >
          Next
        </Button>
      </div>
    </div>
  );
}

export function MetricDisplay({
  label,
  value,
  unit,
  hint,
}: {
  label: string;
  value: string;
  unit?: string;
  hint?: string;
}) {
  return (
    <div className="rounded-md border border-border-subtle bg-canvas px-3.5 py-2.5">
      <p className="font-mono text-[10px] uppercase tracking-wider text-text-secondary">
        {label}
      </p>
      <div className="mt-1 flex items-baseline gap-1.5">
        <span className="font-heading text-lg font-semibold tabular-nums text-ink">
          {value}
        </span>
        {unit && (
          <span className="font-mono text-xs text-text-muted">{unit}</span>
        )}
      </div>
      {hint && <p className="mt-0.5 text-[11px] text-text-muted">{hint}</p>}
    </div>
  );
}

export function ProgressIndicator({
  label,
  value,
  max = 100,
  tone = "ink",
}: {
  label: string;
  value: number;
  max?: number;
  tone?: "ink" | "lime" | "coral" | "plum";
}) {
  const pct = Math.max(0, Math.min(100, (value / Math.max(1, max)) * 100));
  const barTone = {
    ink: "bg-ink",
    lime: "bg-[#7DA83B]",
    coral: "bg-alert",
    plum: "bg-accent",
  }[tone];

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium text-ink">{label}</span>
        <span className="font-mono tabular-nums text-text-secondary">
          {pct.toFixed(1)}%
        </span>
      </div>
      <div
        role="progressbar"
        aria-valuenow={Math.round(pct)}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label={label}
        className="h-2 w-full overflow-hidden rounded-full bg-surface-tertiary"
      >
        <div
          className={cn("h-full rounded-full transition-all duration-300", barTone)}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

export interface ChartLegendItem {
  label: string;
  color: string;
  value?: string;
}

export function ChartLegend({
  items,
  className,
}: {
  items: ChartLegendItem[];
  className?: string;
}) {
  return (
    <ul className={cn("flex flex-wrap items-center gap-4 text-xs", className)}>
      {items.map((item) => (
        <li key={item.label} className="inline-flex items-center gap-2">
          <span
            aria-hidden="true"
            className="h-2.5 w-2.5 rounded-sm border border-ink/20"
            style={{ backgroundColor: item.color }}
          />
          <span className="text-text-secondary">{item.label}</span>
          {item.value && (
            <span className="font-mono font-medium tabular-nums text-ink">
              {item.value}
            </span>
          )}
        </li>
      ))}
    </ul>
  );
}
