"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Database,
  Layers,
  Percent,
  RefreshCw,
  ShoppingBag,
  Users,
} from "lucide-react";

import { AnalyticsFilterBar } from "@/components/bi/AnalyticsFilterBar";
import {
  AnalyticsEmptyFilterState,
  AnalyticsNoDatasetState,
  AnalyticsNoticesBanner,
  mapInsightSeverity,
} from "@/components/bi/AnalyticsStates";
import {
  DataQualityIndicator,
  DatasetStatusIndicator,
  ProfitMetric,
  RevenueMetric,
} from "@/components/bi/BusinessIntelligence";
import {
  EditorialAreaChart,
  EditorialBarChart,
} from "@/components/charts/EditorialCharts";
import {
  DataTable,
  type DataTableColumn,
} from "@/components/data-display/DataDisplay";
import { ErrorState, LoadingSkeleton } from "@/components/feedback/Feedback";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, InsightCard, MetricCard } from "@/components/ui/Card";
import { Select } from "@/components/ui/Input";
import {
  BodyText,
  DisplayHeading,
  OverlineLabel,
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
  formatSignedPct,
} from "@/lib/utils";
import type {
  OverviewAnalyticsResponse,
  ProductPerformanceItem,
  TrendGranularity,
} from "@/types/api";

export function ExecutiveOverview() {
  const { sampleSummary, activeDataset, backendReachable, refresh } =
    useSystemStatus();
  const { filters, resetFilters } = useAnalyticsFilters();

  const [granularity, setGranularity] = useState<TrendGranularity>("monthly");
  const [data, setData] = useState<OverviewAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [noActiveDataset, setNoActiveDataset] = useState(false);

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError(null);
    setNoActiveDataset(false);
    try {
      const res = await apiClient.getAnalyticsOverview(filters, granularity);
      setData(res);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 404) {
        setNoActiveDataset(true);
        setData(null);
      } else {
        setError(
          err instanceof Error ? err.message : "Failed to load executive analytics."
        );
      }
    } finally {
      setLoading(false);
    }
  }, [filters, granularity]);

  useEffect(() => {
    void loadOverview();
  }, [loadOverview]);

  const trendChartData = (data?.trends ?? []).map((pt) => ({
    period: pt.period,
    revenue: pt.revenue,
    net_profit: pt.net_profit,
  }));

  const categoryChartData = (data?.categories ?? []).map((cat) => ({
    category: cat.category,
    revenue: cat.revenue,
    net_profit: cat.net_profit,
  }));

  const regionChartData = (data?.regions ?? []).map((reg) => ({
    region: reg.region,
    revenue: reg.revenue,
    net_profit: reg.net_profit,
  }));

  const topProductColumns: DataTableColumn<ProductPerformanceItem>[] = [
    {
      key: "product_name",
      header: "Product",
      render: (row) => (
        <div>
          <p className="font-medium text-ink">{row.product_name}</p>
          <p className="font-mono text-[11px] text-text-muted">
            {row.product_id}
            {row.category ? ` • ${row.category}` : ""}
          </p>
        </div>
      ),
    },
    {
      key: "orders",
      header: "Orders",
      align: "right",
      numeric: true,
      render: (row) => formatNumber(row.orders),
    },
    {
      key: "units_sold",
      header: "Units",
      align: "right",
      numeric: true,
      render: (row) => formatNumber(row.units_sold),
    },
    {
      key: "revenue",
      header: "Revenue",
      align: "right",
      numeric: true,
      render: (row) => formatInr(row.revenue),
    },
    {
      key: "net_profit",
      header: "Net Profit",
      align: "right",
      numeric: true,
      render: (row) => formatInr(row.net_profit),
    },
    {
      key: "net_margin_pct",
      header: "Net Margin",
      align: "right",
      numeric: true,
      render: (row) => (
        <Badge variant={row.net_margin_pct >= 20 ? "success" : "neutral"}>
          {formatPct(row.net_margin_pct)}
        </Badge>
      ),
    },
  ];

  const m = data?.metrics;
  const revDelta = data?.period_comparison.deltas.total_revenue;
  const netDelta = data?.period_comparison.deltas.net_profit;

  return (
    <div className="space-y-6">
      {/* Editorial Hero Section */}
      <section className="rounded-md border border-border-default bg-surface-elevated p-5 shadow-subtle sm:p-6">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-end">
          <div className="lg:col-span-8">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="success">Python Analytics Active</Badge>
              {data && (
                <Badge variant="neutral">
                  {data.dataset_name} ({formatNumber(data.filtered_row_count)} rows)
                </Badge>
              )}
            </div>
            <DisplayHeading className="mt-3">
              Clarity for every business decision.
            </DisplayHeading>
            <BodyText className="mt-2 max-w-2xl">
              Deterministic financial, sales, regional, and operational intelligence
              computed directly by Pandas and NumPy from your active dataset.
            </BodyText>
          </div>

          <div className="flex flex-wrap gap-2.5 lg:col-span-4 lg:justify-end">
            <Button
              variant="secondary"
              size="md"
              onClick={() => {
                void refresh();
                void loadOverview();
              }}
              leftIcon={<RefreshCw className="h-4 w-4" />}
            >
              Refresh Metrics
            </Button>
            <Link href="/data">
              <Button
                variant="primary"
                size="md"
                leftIcon={<Database className="h-4 w-4" />}
              >
                {activeDataset ? "Manage Datasets" : "Select Dataset"}
              </Button>
            </Link>
          </div>
        </div>
      </section>

      <AnalyticsFilterBar
        datasetName={data?.dataset_name ?? activeDataset?.original_filename}
        filteredRowCount={data?.filtered_row_count}
        sourceRowCount={data?.source_row_count}
      />

      {error && (
        <ErrorState
          title="Analytics Error"
          message={error}
          onRetry={() => void loadOverview()}
        />
      )}

      {noActiveDataset ? (
        <AnalyticsNoDatasetState />
      ) : loading && !data ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((idx) => (
            <Card key={idx} className="p-5">
              <LoadingSkeleton lines={3} />
            </Card>
          ))}
        </div>
      ) : data && data.filtered_row_count === 0 ? (
        <AnalyticsEmptyFilterState onReset={resetFilters} />
      ) : m ? (
        <>
          <AnalyticsNoticesBanner
            methodology={data?.methodology}
            warnings={[
              ...(data?.warnings ?? []),
              ...(data?.period_comparison.incomplete_period_warning
                ? [data.period_comparison.incomplete_period_warning]
                : []),
            ]}
          />

          {/* Primary KPI Row */}
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <RevenueMetric
              connectedValue={formatCompactInr(m.total_revenue)}
              subtitle={`Exact: ${formatInr(m.total_revenue)} • ${
                revDelta?.pct_delta !== null && revDelta?.pct_delta !== undefined
                  ? `${formatSignedPct(revDelta.pct_delta)} vs prior period`
                  : `${formatNumber(m.total_orders)} unique orders`
              }`}
            />
            <ProfitMetric
              label="Gross Profit (INR)"
              connectedValue={formatCompactInr(m.gross_profit)}
              subtitle={`Exact: ${formatInr(m.gross_profit)} • Margin ${formatPct(m.gross_profit_margin_pct)}`}
              tone="lime"
            />
            <ProfitMetric
              label="Net Profit (INR)"
              connectedValue={formatCompactInr(m.net_profit)}
              subtitle={`Exact: ${formatInr(m.net_profit)} • ${
                netDelta?.pct_delta !== null && netDelta?.pct_delta !== undefined
                  ? `${formatSignedPct(netDelta.pct_delta)} vs prior period`
                  : `Net margin ${formatPct(m.net_profit_margin_pct)}`
              }`}
              tone="plum"
            />
            <MetricCard
              label="Average Order Value"
              value={formatInr(m.average_order_value)}
              statusLabel={`${formatNumber(m.total_orders)} Orders`}
              statusVariant="informational"
              helperText={`${formatNumber(m.total_units_sold)} units • ASP ${formatInr(m.average_selling_price)}`}
              icon={<ShoppingBag className="h-4 w-4" />}
              accentTone="coral"
            />
          </section>

          {/* Secondary KPI Strip */}
          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              label="Gross / Net Margin"
              value={`${formatPct(m.gross_profit_margin_pct)} / ${formatPct(m.net_profit_margin_pct)}`}
              helperText={`COGS ${formatCompactInr(m.total_cogs)} • OpEx ${formatCompactInr(m.operating_expenses)}`}
              icon={<Percent className="h-4 w-4" />}
            />
            <MetricCard
              label="Total Discounts"
              value={formatCompactInr(m.total_discount_amount)}
              statusLabel={`Avg ${formatPct(m.average_discount_pct)}`}
              statusVariant="neutral"
              helperText={`Exact: ${formatInr(m.total_discount_amount)}`}
            />
            <MetricCard
              label="Customer & SKU Breadth"
              value={`${formatNumber(m.number_of_customers)} / ${formatNumber(m.number_of_products)}`}
              helperText={`Unique customers / active SKUs across ${m.number_of_regions} regions`}
              icon={<Users className="h-4 w-4" />}
            />
            <MetricCard
              label="Net Profit / Order"
              value={formatInr(m.net_profit_per_order)}
              helperText={`Revenue/order ${formatInr(m.revenue_per_order)} • Shipping ${formatCompactInr(m.shipping_costs)}`}
              icon={<Layers className="h-4 w-4" />}
              accentTone="lime"
            />
          </section>

          {/* Main Charts Section */}
          <section className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <div className="lg:col-span-7 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <SectionHeading>Revenue &amp; Net Profit Trajectory</SectionHeading>
                <div className="w-40">
                  <Select
                    aria-label="Trend granularity"
                    value={granularity}
                    onChange={(e) =>
                      setGranularity(e.target.value as TrendGranularity)
                    }
                    options={[
                      { value: "daily", label: "Daily" },
                      { value: "weekly", label: "Weekly" },
                      { value: "monthly", label: "Monthly" },
                      { value: "quarterly", label: "Quarterly" },
                    ]}
                  />
                </div>
              </div>
              <EditorialAreaChart
                title="Revenue vs. Net Profit Over Time"
                subtitle={`${granularity.charAt(0).toUpperCase() + granularity.slice(1)} aggregation from order_date`}
                data={trendChartData}
                xKey="period"
                unitLabel="₹"
                loading={loading}
                series={[
                  {
                    dataKey: "revenue",
                    label: "Revenue (INR)",
                    color: colors.chart.primary,
                  },
                  {
                    dataKey: "net_profit",
                    label: "Net Profit (INR)",
                    color: colors.chart.tertiary,
                  },
                ]}
                footer={
                  data.period_comparison.methodology
                    ? data.period_comparison.methodology
                    : undefined
                }
              />
            </div>

            <div className="lg:col-span-5 space-y-3">
              <SectionHeading>Category Contribution</SectionHeading>
              <EditorialBarChart
                title="Revenue & Net Profit by Category"
                subtitle="Sorted by total revenue contribution"
                data={categoryChartData}
                xKey="category"
                unitLabel="₹"
                loading={loading}
                series={[
                  {
                    dataKey: "revenue",
                    label: "Revenue (INR)",
                    color: colors.chart.primary,
                  },
                  {
                    dataKey: "net_profit",
                    label: "Net Profit (INR)",
                    color: colors.chart.secondary,
                  },
                ]}
              />
            </div>
          </section>

          {/* Regional Breakdown + Top Products */}
          <section className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <EditorialBarChart
                title="Regional Performance"
                subtitle="Revenue & net profit across active regions"
                data={regionChartData}
                xKey="region"
                unitLabel="₹"
                loading={loading}
                series={[
                  {
                    dataKey: "revenue",
                    label: "Revenue (INR)",
                    color: colors.chart.primary,
                  },
                  {
                    dataKey: "net_profit",
                    label: "Net Profit (INR)",
                    color: colors.chart.quaternary,
                  },
                ]}
              />
            </div>

            <div className="lg:col-span-7 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <SectionHeading>Top 5 Products by Revenue</SectionHeading>
                <Link
                  href="/sales"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-ink hover:underline"
                >
                  Full Product Matrix <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
              <DataTable
                columns={topProductColumns}
                rows={data.top_products}
                rowKey={(row) => row.product_id}
                emptyMessage="No products found in the filtered scope."
              />
            </div>
          </section>

          {/* Deterministic Business Insights */}
          <section className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <OverlineLabel>Rule-Based Intelligence</OverlineLabel>
                <SectionHeading className="mt-0.5">
                  Deterministic Business Insights
                </SectionHeading>
                <SupportingText>
                  Generated strictly from Python/Pandas thresholds (no generative LLM inference).
                </SupportingText>
              </div>
              <Badge variant="neutral">{data.insights.length} Insight(s)</Badge>
            </div>

            {data.insights.length === 0 ? (
              <Card className="p-5">
                <SupportingText>
                  No insight thresholds were triggered in the current filtered slice.
                </SupportingText>
              </Card>
            ) : (
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                {data.insights.map((ins) => (
                  <InsightCard
                    key={ins.id}
                    title={ins.title}
                    summary={`${ins.summary} Next check: ${ins.recommendation}`}
                    category={ins.category.replace(/_/g, " ")}
                    severity={mapInsightSeverity(ins.severity)}
                    sourceLabel={`${ins.metric_label}: ${ins.metric_value}`}
                  />
                ))}
              </div>
            )}
          </section>
        </>
      ) : null}

      {/* Active Dataset Health Strip */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <div className="rounded-md border border-border-default bg-surface-elevated p-4 flex flex-col justify-between gap-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <OverlineLabel>Active Dataset Connection</OverlineLabel>
            <DatasetStatusIndicator
              backendReachable={backendReachable}
              available={Boolean(sampleSummary?.available || activeDataset)}
              registeredInDb={Boolean(activeDataset)}
              filename={
                activeDataset?.original_filename ??
                sampleSummary?.original_filename
              }
              rowCount={activeDataset?.row_count ?? sampleSummary?.row_count}
            />
          </div>
          <SupportingText>
            Switch or upload datasets anytime in Data Management; every analytics view automatically recalculates from the active source.
          </SupportingText>
        </div>
        <DataQualityIndicator summary={sampleSummary} />
      </section>
    </div>
  );
}
