"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, ArrowRight, Briefcase, Clock, Package } from "lucide-react";

import { AnalyticsFilterBar } from "@/components/bi/AnalyticsFilterBar";
import {
  AnalyticsEmptyFilterState,
  AnalyticsNoDatasetState,
  AnalyticsNoticesBanner,
} from "@/components/bi/AnalyticsStates";
import { EditorialBarChart } from "@/components/charts/EditorialCharts";
import {
  DataTable,
  type DataTableColumn,
} from "@/components/data-display/DataDisplay";
import { ErrorState, LoadingSkeleton } from "@/components/feedback/Feedback";
import { Tabs } from "@/components/navigation/Navigation";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, MetricCard } from "@/components/ui/Card";
import {
  OverlineLabel,
  PageHeading,
  SectionHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { useAnalyticsFilters } from "@/hooks/useAnalyticsFilters";
import { useSystemStatus } from "@/hooks/useSystemStatus";
import { apiClient, ApiClientError } from "@/lib/api";
import { colors } from "@/lib/design-tokens";
import {
  formatCompactInr,
  formatInr,
  formatNumber,
  formatPct,
} from "@/lib/utils";
import type {
  EmployeeOperationsItem,
  InventoryReorderAlertsResponse,
  InventorySnapshotItem,
  InventorySummaryResponse,
  OperationsSummaryResponse,
} from "@/types/api";

function renderSnapshotBadge(status: string) {
  switch (status) {
    case "out_of_stock_snapshot":
      return <Badge variant="critical">Zero Stock Snapshot</Badge>;
    case "at_or_below_reorder":
      return <Badge variant="warning">At/Below Reorder</Badge>;
    case "near_reorder_buffer":
      return <Badge variant="informational">Near Reorder</Badge>;
    case "healthy_snapshot":
      return <Badge variant="success">Healthy Snapshot</Badge>;
    default:
      return <Badge variant="neutral">Missing Snapshot</Badge>;
  }
}

export function InventoryOperationsView() {
  const { activeDataset } = useSystemStatus();
  const { filters, resetFilters } = useAnalyticsFilters();

  const [activeTab, setActiveTab] = useState("stock");

  const [invSummary, setInvSummary] = useState<InventorySummaryResponse | null>(null);
  const [reorderAlerts, setReorderAlerts] =
    useState<InventoryReorderAlertsResponse | null>(null);
  const [opsSummary, setOpsSummary] = useState<OperationsSummaryResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [noActiveDataset, setNoActiveDataset] = useState(false);

  const loadInventoryOps = useCallback(async () => {
    setLoading(true);
    setError(null);
    setNoActiveDataset(false);
    try {
      const [inv, alerts, ops] = await Promise.all([
        apiClient.getInventorySummary(filters),
        apiClient.getInventoryReorderAlerts(filters, true),
        apiClient.getOperationsSummary(filters),
      ]);
      setInvSummary(inv);
      setReorderAlerts(alerts);
      setOpsSummary(ops);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 404) {
        setNoActiveDataset(true);
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to load inventory and operations analytics."
        );
      }
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => {
    void loadInventoryOps();
  }, [loadInventoryOps]);

  const snapshotColumns: DataTableColumn<InventorySnapshotItem>[] = [
    {
      key: "product",
      header: "Product",
      render: (r) => (
        <div>
          <p className="font-medium text-ink">{r.product_name}</p>
          <p className="font-mono text-[11px] text-text-muted">
            {r.product_id}
            {r.category ? ` • ${r.category}` : ""}
          </p>
        </div>
      ),
    },
    {
      key: "status",
      header: "Snapshot Status",
      render: (r) => renderSnapshotBadge(r.snapshot_status),
    },
    {
      key: "stock",
      header: "Stock at Order",
      align: "right",
      numeric: true,
      render: (r) =>
        r.stock_on_hand_at_order !== null ? formatNumber(r.stock_on_hand_at_order) : "Missing",
    },
    {
      key: "reorder",
      header: "Reorder Level",
      align: "right",
      numeric: true,
      render: (r) => (r.reorder_level !== null ? formatNumber(r.reorder_level) : "Missing"),
    },
    {
      key: "gap",
      header: "Gap to Reorder",
      align: "right",
      numeric: true,
      render: (r) =>
        r.stock_gap_to_reorder !== null
          ? r.stock_gap_to_reorder > 0
            ? `+${r.stock_gap_to_reorder} short`
            : `${Math.abs(r.stock_gap_to_reorder)} buffer`
          : "—",
    },
    {
      key: "snapshot_date",
      header: "Latest Order Snapshot",
      align: "right",
      render: (r) => r.snapshot_order_date ?? "—",
    },
    {
      key: "revenue",
      header: "Scope Revenue",
      align: "right",
      numeric: true,
      render: (r) => formatInr(r.revenue_in_scope),
    },
  ];

  const employeeColumns: DataTableColumn<EmployeeOperationsItem>[] = [
    {
      key: "employee",
      header: "Employee",
      render: (r) => (
        <div>
          <p className="font-medium text-ink">{r.employee_name}</p>
          <p className="font-mono text-[11px] text-text-muted">{r.employee_id}</p>
        </div>
      ),
    },
    { key: "orders", header: "Orders", align: "right", numeric: true, render: (r) => formatNumber(r.orders) },
    { key: "units", header: "Units", align: "right", numeric: true, render: (r) => formatNumber(r.units_sold) },
    { key: "revenue", header: "Revenue", align: "right", numeric: true, render: (r) => formatInr(r.revenue) },
    { key: "net_profit", header: "Net Profit", align: "right", numeric: true, render: (r) => formatInr(r.net_profit) },
    { key: "hours", header: "Recorded Hours", align: "right", numeric: true, render: (r) => `${r.recorded_hours.toFixed(1)}h` },
    { key: "missing_h", header: "Missing Hours Rows", align: "right", numeric: true, render: (r) => formatNumber(r.missing_hours_records) },
    {
      key: "rev_hr",
      header: "Illustrative Rev/Hr",
      align: "right",
      numeric: true,
      render: (r) => formatInr(r.illustrative_revenue_per_hour),
    },
    { key: "share", header: "Rev Share", align: "right", numeric: true, render: (r) => formatPct(r.revenue_share_pct) },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Analytics &amp; Operations</OverlineLabel>
            <Badge variant="success">Python Engine Connected</Badge>
          </div>
          <PageHeading className="mt-1">Inventory &amp; Operations</PageHeading>
          <SupportingText className="mt-1">
            Latest transaction stock snapshots, reorder threshold watchlists, and
            illustrative per-employee fulfillment workload summaries.
          </SupportingText>
        </div>
        <Link href="/predictions?tab=demand">
          <Button variant="secondary" size="sm" rightIcon={<ArrowRight className="h-3.5 w-3.5" />}>
            Weekly Demand Forecast
          </Button>
        </Link>
      </div>

      <AnalyticsFilterBar
        datasetName={invSummary?.dataset_name ?? activeDataset?.original_filename}
        filteredRowCount={invSummary?.filtered_row_count}
        sourceRowCount={invSummary?.source_row_count}
      />

      {error && (
        <ErrorState
          title="Unable to load inventory and operations analytics"
          message={error}
          onRetry={() => void loadInventoryOps()}
        />
      )}

      {noActiveDataset ? (
        <AnalyticsNoDatasetState />
      ) : loading && !invSummary ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((idx) => (
            <Card key={idx} className="p-5">
              <LoadingSkeleton lines={3} />
            </Card>
          ))}
        </div>
      ) : invSummary && invSummary.filtered_row_count === 0 ? (
        <AnalyticsEmptyFilterState onReset={resetFilters} />
      ) : invSummary && opsSummary ? (
        <>
          <AnalyticsNoticesBanner
            methodology={
              activeTab === "operations"
                ? opsSummary.methodology
                : invSummary.methodology
            }
            warnings={[
              ...(invSummary.warnings ?? []),
              ...(opsSummary.warnings ?? []),
            ]}
          />

          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              label="Tracked SKUs (Snapshot)"
              value={formatNumber(invSummary.products_tracked)}
              statusLabel={`${formatNumber(invSummary.healthy_count)} healthy`}
              statusVariant="success"
              helperText={`Total latest snapshot units: ${formatNumber(invSummary.total_snapshot_units)}`}
              icon={<Package className="h-4 w-4" />}
            />
            <MetricCard
              label="Reorder Watchlist SKUs"
              value={formatNumber(
                invSummary.out_of_stock_count + invSummary.below_reorder_count
              )}
              statusLabel={
                invSummary.out_of_stock_count > 0
                  ? `${invSummary.out_of_stock_count} zero stock`
                  : `${invSummary.near_reorder_count} near buffer`
              }
              statusVariant={
                invSummary.out_of_stock_count > 0 ? "critical" : "warning"
              }
              helperText={`${invSummary.below_reorder_count} at/below reorder • ${invSummary.near_reorder_count} near`}
              icon={<AlertTriangle className="h-4 w-4" />}
              accentTone="coral"
            />
            <MetricCard
              label="Active Staff (In Scope)"
              value={formatNumber(opsSummary.total_employees)}
              statusLabel={`${formatNumber(opsSummary.total_orders)} orders`}
              statusVariant="informational"
              helperText={`Revenue handled: ${formatCompactInr(opsSummary.total_revenue)}`}
              icon={<Briefcase className="h-4 w-4" />}
              accentTone="plum"
            />
            <MetricCard
              label="Illustrative Rev / Hour"
              value={formatInr(opsSummary.illustrative_revenue_per_recorded_hour)}
              statusLabel={`${opsSummary.total_recorded_hours.toFixed(1)}h recorded`}
              statusVariant="neutral"
              helperText={`Avg ${opsSummary.average_hours_per_order.toFixed(2)}h/order • ${opsSummary.missing_hours_records} missing row(s) excluded`}
              icon={<Clock className="h-4 w-4" />}
              accentTone="lime"
            />
          </section>

          <Tabs
            activeTab={activeTab}
            onChange={setActiveTab}
            tabs={[
              {
                id: "stock",
                label: "Stock Snapshots & Alerts",
                badge: String(reorderAlerts?.alert_count ?? 0),
              },
              {
                id: "operations",
                label: "Employee Operations",
                badge: String(opsSummary.total_employees),
              },
            ]}
          />

          {activeTab === "stock" && (
            <div className="space-y-5">
              <SectionHeading>
                Reorder Watchlist ({reorderAlerts?.alert_count ?? 0} SKU(s))
              </SectionHeading>
              <DataTable
                columns={snapshotColumns}
                rows={reorderAlerts?.alerts ?? []}
                rowKey={(r) => `alert-${r.product_id}`}
                emptyMessage="No SKUs are at, below, or near reorder_level in the latest snapshots."
              />

              <SectionHeading>All Product Stock Snapshots</SectionHeading>
              <DataTable
                columns={snapshotColumns}
                rows={invSummary.snapshots}
                rowKey={(r) => r.product_id}
                emptyMessage="No product snapshots found."
              />
            </div>
          )}

          {activeTab === "operations" && (
            <div className="space-y-5">
              <EditorialBarChart
                title="Revenue Handled per Employee"
                subtitle="Illustrative workload distribution across filtered orders"
                data={opsSummary.employees.map((e) => ({
                  employee: e.employee_name,
                  revenue: e.revenue,
                  net_profit: e.net_profit,
                }))}
                xKey="employee"
                unitLabel="₹"
                series={[
                  { dataKey: "revenue", label: "Revenue (INR)", color: colors.chart.primary },
                  { dataKey: "net_profit", label: "Net Profit (INR)", color: colors.chart.tertiary },
                ]}
              />
              <DataTable
                columns={employeeColumns}
                rows={opsSummary.employees}
                rowKey={(r) => r.employee_id}
              />
            </div>
          )}
        </>
      ) : null}
    </div>
  );
}
