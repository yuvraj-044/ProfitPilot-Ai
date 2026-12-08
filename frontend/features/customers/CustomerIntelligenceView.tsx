"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, Repeat, UserCheck, Users } from "lucide-react";

import { AnalyticsFilterBar } from "@/components/bi/AnalyticsFilterBar";
import {
  AnalyticsEmptyFilterState,
  AnalyticsNoDatasetState,
  AnalyticsNoticesBanner,
} from "@/components/bi/AnalyticsStates";
import {
  EditorialBarChart,
  EditorialDonutChart,
} from "@/components/charts/EditorialCharts";
import {
  DataTable,
  type DataTableColumn,
} from "@/components/data-display/DataDisplay";
import { ErrorState, LoadingSkeleton } from "@/components/feedback/Feedback";
import { Tabs } from "@/components/navigation/Navigation";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, MetricCard } from "@/components/ui/Card";
import { Select } from "@/components/ui/Input";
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
  CustomerSegmentItem,
  CustomersSegmentsResponse,
  CustomersSummaryResponse,
  CustomersTopResponse,
  TopCustomerItem,
} from "@/types/api";

export function CustomerIntelligenceView() {
  const { activeDataset } = useSystemStatus();
  const { filters, resetFilters } = useAnalyticsFilters();

  const [activeTab, setActiveTab] = useState("segments");
  const [topLimit, setTopLimit] = useState(20);

  const [summaryRes, setSummaryRes] = useState<CustomersSummaryResponse | null>(null);
  const [segmentsRes, setSegmentsRes] = useState<CustomersSegmentsResponse | null>(null);
  const [topRes, setTopRes] = useState<CustomersTopResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [noActiveDataset, setNoActiveDataset] = useState(false);

  const loadCustomers = useCallback(async () => {
    setLoading(true);
    setError(null);
    setNoActiveDataset(false);
    try {
      const [sum, seg, top] = await Promise.all([
        apiClient.getCustomersSummary(filters),
        apiClient.getCustomersSegments(filters),
        apiClient.getCustomersTop(filters, topLimit),
      ]);
      setSummaryRes(sum);
      setSegmentsRes(seg);
      setTopRes(top);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 404) {
        setNoActiveDataset(true);
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Failed to load customer analytics."
        );
      }
    } finally {
      setLoading(false);
    }
  }, [filters, topLimit]);

  useEffect(() => {
    void loadCustomers();
  }, [loadCustomers]);

  const segmentColumns: DataTableColumn<CustomerSegmentItem>[] = [
    { key: "segment", header: "Customer Segment", render: (r) => <span className="font-medium text-ink">{r.customer_segment}</span> },
    { key: "customers", header: "Customers", align: "right", numeric: true, render: (r) => formatNumber(r.customers) },
    { key: "repeat", header: "Repeat Rate", align: "right", numeric: true, render: (r) => formatPct(r.repeat_rate_pct) },
    { key: "orders", header: "Orders", align: "right", numeric: true, render: (r) => formatNumber(r.orders) },
    { key: "aov", header: "AOV", align: "right", numeric: true, render: (r) => formatInr(r.average_order_value) },
    { key: "revenue", header: "Revenue", align: "right", numeric: true, render: (r) => formatInr(r.revenue) },
    { key: "net_profit", header: "Net Profit", align: "right", numeric: true, render: (r) => formatInr(r.net_profit) },
    { key: "share", header: "Rev Share", align: "right", numeric: true, render: (r) => formatPct(r.revenue_share_pct) },
  ];

  const topCustomerColumns: DataTableColumn<TopCustomerItem>[] = [
    {
      key: "customer_id",
      header: "Customer",
      render: (r) => (
        <div>
          <p className="font-mono text-xs font-semibold text-ink">{r.customer_id}</p>
          <p className="text-[11px] text-text-muted">
            {r.customer_segment ?? "Unspecified"}
            {r.region ? ` • ${r.region}` : ""}
          </p>
        </div>
      ),
    },
    {
      key: "repeat",
      header: "Status",
      render: (r) => (
        <Badge variant={r.is_repeat_customer ? "success" : "neutral"}>
          {r.is_repeat_customer ? "Repeat" : "Single-Order"}
        </Badge>
      ),
    },
    { key: "orders", header: "Orders", align: "right", numeric: true, render: (r) => formatNumber(r.orders) },
    { key: "units", header: "Units", align: "right", numeric: true, render: (r) => formatNumber(r.units_sold) },
    { key: "aov", header: "AOV", align: "right", numeric: true, render: (r) => formatInr(r.average_order_value) },
    { key: "revenue", header: "Revenue", align: "right", numeric: true, render: (r) => formatInr(r.revenue) },
    { key: "net_profit", header: "Net Profit", align: "right", numeric: true, render: (r) => formatInr(r.net_profit) },
    {
      key: "recency",
      header: "Last Order (Recency)",
      align: "right",
      numeric: true,
      render: (r) =>
        r.last_order_date ? (
          <span>
            {r.last_order_date}
            {r.days_since_last_order !== null ? ` (${r.days_since_last_order}d)` : ""}
          </span>
        ) : (
          "—"
        ),
    },
  ];

  const sum = summaryRes?.summary;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Analytics &amp; Operations</OverlineLabel>
            <Badge variant="success">Python Engine Connected</Badge>
          </div>
          <PageHeading className="mt-1">Customer Intelligence</PageHeading>
          <SupportingText className="mt-1">
            Unique customer cohorts, repeat-order behavior, segment contribution,
            and top customer revenue concentration.
          </SupportingText>
        </div>
        <Link href="/predictions?tab=inactivity">
          <Button variant="secondary" size="sm" rightIcon={<ArrowRight className="h-3.5 w-3.5" />}>
            Inactivity Risk Indicators
          </Button>
        </Link>
      </div>

      <AnalyticsFilterBar
        datasetName={summaryRes?.dataset_name ?? activeDataset?.original_filename}
        filteredRowCount={summaryRes?.filtered_row_count}
        sourceRowCount={summaryRes?.source_row_count}
      />

      {error && (
        <ErrorState
          title="Unable to load customer analytics"
          message={error}
          onRetry={() => void loadCustomers()}
        />
      )}

      {noActiveDataset ? (
        <AnalyticsNoDatasetState />
      ) : loading && !sum ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((idx) => (
            <Card key={idx} className="p-5">
              <LoadingSkeleton lines={3} />
            </Card>
          ))}
        </div>
      ) : summaryRes && summaryRes.filtered_row_count === 0 ? (
        <AnalyticsEmptyFilterState onReset={resetFilters} />
      ) : sum ? (
        <>
          <AnalyticsNoticesBanner
            methodology={summaryRes?.methodology}
            warnings={summaryRes?.warnings}
          />

          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              label="Unique Customers"
              value={formatNumber(sum.total_customers)}
              statusLabel={`${formatNumber(sum.total_orders)} orders`}
              statusVariant="informational"
              helperText={`${sum.orders_per_customer.toFixed(2)} avg orders per customer`}
              icon={<Users className="h-4 w-4" />}
            />
            <MetricCard
              label="Repeat Customers"
              value={formatNumber(sum.repeat_customers)}
              statusLabel={formatPct(sum.repeat_customer_rate_pct)}
              statusVariant="success"
              helperText={`${formatNumber(sum.one_time_customers)} single-order customers`}
              icon={<Repeat className="h-4 w-4" />}
              accentTone="lime"
            />
            <MetricCard
              label="Revenue per Customer"
              value={formatInr(sum.revenue_per_customer)}
              helperText={`Total revenue: ${formatCompactInr(sum.total_revenue)}`}
              icon={<UserCheck className="h-4 w-4" />}
              accentTone="plum"
            />
            <MetricCard
              label="Reference Recency Date"
              value={sum.reference_date ?? "—"}
              helperText="Latest order_date in filtered scope (recency baseline)"
              accentTone="coral"
            />
          </section>

          <Tabs
            activeTab={activeTab}
            onChange={setActiveTab}
            tabs={[
              {
                id: "segments",
                label: "Segment Mix",
                badge: String(segmentsRes?.items.length ?? 0),
              },
              {
                id: "top",
                label: "Top Customers",
                badge: String(topRes?.items.length ?? 0),
              },
            ]}
          />

          {activeTab === "segments" && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
                <EditorialBarChart
                  title="Revenue & Net Profit by Segment"
                  data={(segmentsRes?.items ?? []).map((s) => ({
                    segment: s.customer_segment,
                    revenue: s.revenue,
                    net_profit: s.net_profit,
                  }))}
                  xKey="segment"
                  unitLabel="₹"
                  series={[
                    { dataKey: "revenue", label: "Revenue (INR)", color: colors.chart.primary },
                    { dataKey: "net_profit", label: "Net Profit (INR)", color: colors.chart.tertiary },
                  ]}
                />
                <EditorialDonutChart
                  title="Segment Revenue Share"
                  data={(segmentsRes?.items ?? []).map((s) => ({
                    name: s.customer_segment,
                    value: s.revenue,
                  }))}
                  unitLabel="₹"
                />
              </div>
              <DataTable
                columns={segmentColumns}
                rows={segmentsRes?.items ?? []}
                rowKey={(r) => r.customer_segment}
              />
            </div>
          )}

          {activeTab === "top" && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <SectionHeading>Top Revenue Accounts</SectionHeading>
                  <SupportingText>
                    Recency days computed relative to {topRes?.reference_date ?? "latest dataset date"}.
                  </SupportingText>
                </div>
                <div className="w-40">
                  <Select
                    aria-label="Top customers limit"
                    value={String(topLimit)}
                    onChange={(e) => setTopLimit(Number(e.target.value))}
                    options={[
                      { value: "10", label: "Top 10" },
                      { value: "20", label: "Top 20" },
                      { value: "50", label: "Top 50" },
                    ]}
                  />
                </div>
              </div>
              <DataTable
                columns={topCustomerColumns}
                rows={topRes?.items ?? []}
                rowKey={(r) => r.customer_id}
              />
            </div>
          )}
        </>
      ) : null}
    </div>
  );
}
