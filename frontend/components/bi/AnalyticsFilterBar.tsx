"use client";

import { useState } from "react";
import { Filter, RotateCcw, SlidersHorizontal } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { DateRangeControl, Select } from "@/components/ui/Input";
import { useAnalyticsFilters } from "@/hooks/useAnalyticsFilters";

export interface AnalyticsFilterBarProps {
  datasetName?: string | null;
  filteredRowCount?: number;
  sourceRowCount?: number;
  showExtendedFilters?: boolean;
  className?: string;
}

export function AnalyticsFilterBar({
  datasetName,
  filteredRowCount,
  sourceRowCount,
  showExtendedFilters = false,
  className,
}: AnalyticsFilterBarProps) {
  const {
    filters,
    options,
    optionsLoading,
    activeFilterCount,
    setFilter,
    resetFilters,
  } = useAnalyticsFilters();

  const [expanded, setExpanded] = useState(showExtendedFilters);

  const dateInvalid =
    Boolean(filters.start_date && filters.end_date) &&
    (filters.start_date as string) > (filters.end_date as string);

  return (
    <Card className={className ? `p-4 ${className}` : "p-4"}>
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border-subtle pb-3">
        <div className="flex flex-wrap items-center gap-2">
          <Filter className="h-4 w-4 text-ink" />
          <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-text-secondary">
            Active Analytics Scope
          </span>
          {datasetName && (
            <Badge variant="neutral">{datasetName}</Badge>
          )}
          {typeof filteredRowCount === "number" &&
            typeof sourceRowCount === "number" && (
              <Badge variant={filteredRowCount === 0 ? "warning" : "success"}>
                {filteredRowCount.toLocaleString("en-IN")} /{" "}
                {sourceRowCount.toLocaleString("en-IN")} rows
              </Badge>
            )}
          {activeFilterCount > 0 && (
            <Badge variant="informational">
              {activeFilterCount} filter{activeFilterCount > 1 ? "s" : ""} active
            </Badge>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setExpanded((prev) => !prev)}
            leftIcon={<SlidersHorizontal className="h-3.5 w-3.5" />}
          >
            {expanded ? "Fewer filters" : "More filters"}
          </Button>
          {activeFilterCount > 0 && (
            <Button
              variant="secondary"
              size="sm"
              onClick={resetFilters}
              leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
            >
              Reset
            </Button>
          )}
        </div>
      </div>

      <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-5">
        <div className="lg:col-span-2">
          <DateRangeControl
            label={
              options?.date_bounds.min_date && options?.date_bounds.max_date
                ? `Order Date (${options.date_bounds.min_date} to ${options.date_bounds.max_date})`
                : "Order Date Range"
            }
            startDate={filters.start_date ?? ""}
            endDate={filters.end_date ?? ""}
            onStartDateChange={(val) => setFilter("start_date", val || null)}
            onEndDateChange={(val) => setFilter("end_date", val || null)}
            disabled={optionsLoading}
          />
          {dateInvalid && (
            <p className="mt-1 text-xs font-medium text-text-alert">
              Start date cannot be after end date.
            </p>
          )}
        </div>

        <Select
          label="Region"
          value={filters.region ?? ""}
          onChange={(e) => setFilter("region", e.target.value || null)}
          disabled={optionsLoading}
          options={[
            { value: "", label: "All Regions" },
            ...(options?.regions ?? []).map((r) => ({ value: r, label: r })),
          ]}
        />

        <Select
          label="Category"
          value={filters.category ?? ""}
          onChange={(e) => setFilter("category", e.target.value || null)}
          disabled={optionsLoading}
          options={[
            { value: "", label: "All Categories" },
            ...(options?.categories ?? []).map((c) => ({ value: c, label: c })),
          ]}
        />

        <Select
          label="Sales Channel"
          value={filters.sales_channel ?? ""}
          onChange={(e) => setFilter("sales_channel", e.target.value || null)}
          disabled={optionsLoading}
          options={[
            { value: "", label: "All Channels" },
            ...(options?.sales_channels ?? []).map((ch) => ({
              value: ch,
              label: ch,
            })),
          ]}
        />
      </div>

      {expanded && (
        <div className="mt-3 grid grid-cols-1 gap-3 border-t border-border-subtle pt-3 sm:grid-cols-2 lg:grid-cols-5">
          <Select
            label="City"
            value={filters.city ?? ""}
            onChange={(e) => setFilter("city", e.target.value || null)}
            disabled={optionsLoading}
            options={[
              { value: "", label: "All Cities" },
              ...(options?.cities ?? []).map((city) => ({
                value: city,
                label: city,
              })),
            ]}
          />

          <Select
            label="Product"
            value={filters.product ?? ""}
            onChange={(e) => setFilter("product", e.target.value || null)}
            disabled={optionsLoading}
            options={[
              { value: "", label: "All Products" },
              ...(options?.products ?? []).map((p) => ({
                value: p.product_id,
                label: p.product_name,
              })),
            ]}
          />

          <Select
            label="Customer Segment"
            value={filters.customer_segment ?? ""}
            onChange={(e) =>
              setFilter("customer_segment", e.target.value || null)
            }
            disabled={optionsLoading}
            options={[
              { value: "", label: "All Segments" },
              ...(options?.customer_segments ?? []).map((seg) => ({
                value: seg,
                label: seg,
              })),
            ]}
          />

          <Select
            label="Payment Method"
            value={filters.payment_method ?? ""}
            onChange={(e) => setFilter("payment_method", e.target.value || null)}
            disabled={optionsLoading}
            options={[
              { value: "", label: "All Payment Methods" },
              ...(options?.payment_methods ?? []).map((pm) => ({
                value: pm,
                label: pm,
              })),
            ]}
          />

          <Select
            label="Marketing Campaign"
            value={filters.marketing_campaign ?? ""}
            onChange={(e) =>
              setFilter("marketing_campaign", e.target.value || null)
            }
            disabled={optionsLoading}
            options={[
              { value: "", label: "All Campaigns" },
              ...(options?.marketing_campaigns ?? []).map((mc) => ({
                value: mc,
                label: mc === "None" ? "None (No Campaign)" : mc,
              })),
            ]}
          />
        </div>
      )}
    </Card>
  );
}
