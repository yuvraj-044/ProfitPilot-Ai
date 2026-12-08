"use client";

import { useCallback, useEffect, useState } from "react";
import { BarChart3, Layers, Percent, ShoppingCart } from "lucide-react";

import { AnalyticsFilterBar } from "@/components/bi/AnalyticsFilterBar";
import {
  AnalyticsEmptyFilterState,
  AnalyticsNoDatasetState,
  AnalyticsNoticesBanner,
} from "@/components/bi/AnalyticsStates";
import {
  EditorialBarChart,
  EditorialDonutChart,
  EditorialLineChart,
} from "@/components/charts/EditorialCharts";
import {
  DataTable,
  type DataTableColumn,
} from "@/components/data-display/DataDisplay";
import { ErrorState, LoadingSkeleton } from "@/components/feedback/Feedback";
import { Tabs } from "@/components/navigation/Navigation";
import { Badge } from "@/components/ui/Badge";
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
  CategoryPerformanceItem,
  ChannelPerformanceItem,
  CityPerformanceItem,
  PaymentPerformanceItem,
  ProductPerformanceItem,
  ProductSortBy,
  RegionPerformanceItem,
  SalesCategoriesResponse,
  SalesChannelsResponse,
  SalesPaymentsResponse,
  SalesProductsResponse,
  SalesRegionsResponse,
  SalesSummaryResponse,
  SalesTrendsResponse,
  TrendGranularity,
} from "@/types/api";

export function SalesAnalyticsView() {
  const { activeDataset } = useSystemStatus();
  const { filters, resetFilters } = useAnalyticsFilters();

  const [activeTab, setActiveTab] = useState("trends");
  const [granularity, setGranularity] = useState<TrendGranularity>("monthly");
  const [sortBy, setSortBy] = useState<ProductSortBy>("revenue");

  const [summaryRes, setSummaryRes] = useState<SalesSummaryResponse | null>(null);
  const [trendsRes, setTrendsRes] = useState<SalesTrendsResponse | null>(null);
  const [productsRes, setProductsRes] = useState<SalesProductsResponse | null>(null);
  const [categoriesRes, setCategoriesRes] = useState<SalesCategoriesResponse | null>(null);
  const [regionsRes, setRegionsRes] = useState<SalesRegionsResponse | null>(null);
  const [channelsRes, setChannelsRes] = useState<SalesChannelsResponse | null>(null);
  const [paymentsRes, setPaymentsRes] = useState<SalesPaymentsResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [noActiveDataset, setNoActiveDataset] = useState(false);

  const loadSales = useCallback(async () => {
    setLoading(true);
    setError(null);
    setNoActiveDataset(false);
    try {
      const [sum, tr, prod, cat, reg, ch, pay] = await Promise.all([
        apiClient.getSalesSummary(filters),
        apiClient.getSalesTrends(filters, granularity),
        apiClient.getSalesProducts(filters, { sortBy, limit: 50 }),
        apiClient.getSalesCategories(filters),
        apiClient.getSalesRegions(filters),
        apiClient.getSalesChannels(filters),
        apiClient.getSalesPayments(filters),
      ]);
      setSummaryRes(sum);
      setTrendsRes(tr);
      setProductsRes(prod);
      setCategoriesRes(cat);
      setRegionsRes(reg);
      setChannelsRes(ch);
      setPaymentsRes(pay);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 404) {
        setNoActiveDataset(true);
      } else {
        setError(
          err instanceof Error ? err.message : "Failed to load sales analytics."
        );
      }
    } finally {
      setLoading(false);
    }
  }, [filters, granularity, sortBy]);

  useEffect(() => {
    void loadSales();
  }, [loadSales]);

  const productColumns: DataTableColumn<ProductPerformanceItem>[] = [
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
      key: "asp",
      header: "ASP",
      align: "right",
      numeric: true,
      render: (row) => formatInr(row.average_selling_price),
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

  const categoryColumns: DataTableColumn<CategoryPerformanceItem>[] = [
    { key: "category", header: "Category", render: (r) => <span className="font-medium text-ink">{r.category}</span> },
    { key: "orders", header: "Orders", align: "right", numeric: true, render: (r) => formatNumber(r.orders) },
    { key: "units", header: "Units", align: "right", numeric: true, render: (r) => formatNumber(r.units_sold) },
    { key: "revenue", header: "Revenue", align: "right", numeric: true, render: (r) => formatInr(r.revenue) },
    { key: "net_profit", header: "Net Profit", align: "right", numeric: true, render: (r) => formatInr(r.net_profit) },
    { key: "share", header: "Rev Share", align: "right", numeric: true, render: (r) => formatPct(r.revenue_share_pct) },
    { key: "margin", header: "Net Margin", align: "right", numeric: true, render: (r) => formatPct(r.net_margin_pct) },
  ];

  const regionColumns: DataTableColumn<RegionPerformanceItem>[] = [
    { key: "region", header: "Region", render: (r) => <span className="font-medium text-ink">{r.region}</span> },
    { key: "orders", header: "Orders", align: "right", numeric: true, render: (r) => formatNumber(r.orders) },
    { key: "revenue", header: "Revenue", align: "right", numeric: true, render: (r) => formatInr(r.revenue) },
    { key: "net_profit", header: "Net Profit", align: "right", numeric: true, render: (r) => formatInr(r.net_profit) },
    { key: "share", header: "Share", align: "right", numeric: true, render: (r) => formatPct(r.revenue_share_pct) },
    { key: "margin", header: "Net Margin", align: "right", numeric: true, render: (r) => formatPct(r.net_margin_pct) },
  ];

  const cityColumns: DataTableColumn<CityPerformanceItem>[] = [
    { key: "city", header: "City", render: (r) => <span className="font-medium text-ink">{r.city}</span> },
    { key: "region", header: "Region", render: (r) => r.region },
    { key: "orders", header: "Orders", align: "right", numeric: true, render: (r) => formatNumber(r.orders) },
    { key: "revenue", header: "Revenue", align: "right", numeric: true, render: (r) => formatInr(r.revenue) },
    { key: "net_profit", header: "Net Profit", align: "right", numeric: true, render: (r) => formatInr(r.net_profit) },
    { key: "share", header: "Share", align: "right", numeric: true, render: (r) => formatPct(r.revenue_share_pct) },
  ];

  const channelColumns: DataTableColumn<ChannelPerformanceItem>[] = [
    { key: "channel", header: "Sales Channel", render: (r) => <span className="font-medium text-ink">{r.sales_channel}</span> },
    { key: "orders", header: "Orders", align: "right", numeric: true, render: (r) => formatNumber(r.orders) },
    { key: "revenue", header: "Revenue", align: "right", numeric: true, render: (r) => formatInr(r.revenue) },
    { key: "net_profit", header: "Net Profit", align: "right", numeric: true, render: (r) => formatInr(r.net_profit) },
    { key: "share", header: "Rev Share", align: "right", numeric: true, render: (r) => formatPct(r.revenue_share_pct) },
    { key: "margin", header: "Net Margin", align: "right", numeric: true, render: (r) => formatPct(r.net_margin_pct) },
  ];

  const paymentColumns: DataTableColumn<PaymentPerformanceItem>[] = [
    { key: "method", header: "Payment Method", render: (r) => <span className="font-medium text-ink">{r.payment_method}</span> },
    { key: "orders", header: "Orders", align: "right", numeric: true, render: (r) => formatNumber(r.orders) },
    { key: "order_share", header: "Order Share", align: "right", numeric: true, render: (r) => formatPct(r.order_share_pct) },
    { key: "revenue", header: "Revenue", align: "right", numeric: true, render: (r) => formatInr(r.revenue) },
    { key: "rev_share", header: "Rev Share", align: "right", numeric: true, render: (r) => formatPct(r.revenue_share_pct) },
  ];

  const sum = summaryRes?.summary;
  const combinedWarnings = [
    ...(summaryRes?.warnings ?? []),
    ...(trendsRes?.warnings ?? []),
    ...(regionsRes?.warnings ?? []),
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Analytics &amp; Operations</OverlineLabel>
            <Badge variant="success">Python Engine Connected</Badge>
          </div>
          <PageHeading className="mt-1">Sales Analytics</PageHeading>
          <SupportingText className="mt-1">
            Order trends, SKU rankings, category contributions, regional reach,
            sales channels, and payment preferences.
          </SupportingText>
        </div>
      </div>

      <AnalyticsFilterBar
        datasetName={summaryRes?.dataset_name ?? activeDataset?.original_filename}
        filteredRowCount={summaryRes?.filtered_row_count}
        sourceRowCount={summaryRes?.source_row_count}
        showExtendedFilters
      />

      {error && (
        <ErrorState
          title="Unable to load sales analytics"
          message={error}
          onRetry={() => void loadSales()}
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
          <AnalyticsNoticesBanner warnings={combinedWarnings} />

          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard
              label="Total Sales Revenue"
              value={formatCompactInr(sum.total_revenue)}
              helperText={`Exact: ${formatInr(sum.total_revenue)}`}
              icon={<BarChart3 className="h-4 w-4" />}
            />
            <MetricCard
              label="Unique Orders & Units"
              value={formatNumber(sum.total_orders)}
              statusLabel={`${formatNumber(sum.total_units_sold)} units`}
              statusVariant="informational"
              helperText={`Across ${sum.number_of_products} active products`}
              icon={<ShoppingCart className="h-4 w-4" />}
              accentTone="lime"
            />
            <MetricCard
              label="Average Order Value"
              value={formatInr(sum.average_order_value)}
              helperText={`Average selling price: ${formatInr(sum.average_selling_price)}`}
              icon={<Layers className="h-4 w-4" />}
              accentTone="plum"
            />
            <MetricCard
              label="Average Discount Rate"
              value={formatPct(sum.average_discount_pct)}
              statusLabel={formatCompactInr(sum.total_discount_amount)}
              statusVariant="neutral"
              helperText={`${sum.number_of_customers} customers • ${sum.number_of_regions} regions`}
              icon={<Percent className="h-4 w-4" />}
              accentTone="coral"
            />
          </section>

          <Tabs
            activeTab={activeTab}
            onChange={setActiveTab}
            tabs={[
              { id: "trends", label: "Trends" },
              { id: "products", label: "Products", badge: String(productsRes?.items.length ?? 0) },
              { id: "categories", label: "Categories", badge: String(categoriesRes?.items.length ?? 0) },
              { id: "regions", label: "Regions & Cities", badge: String(regionsRes?.regions.length ?? 0) },
              { id: "channels", label: "Channels & Payments" },
            ]}
          />

          {activeTab === "trends" && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <SectionHeading>Time-Series Sales Trends</SectionHeading>
                <div className="w-44">
                  <Select
                    aria-label="Sales trend granularity"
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
              <EditorialLineChart
                title="Revenue, Gross Profit & Net Profit"
                subtitle={`${granularity.charAt(0).toUpperCase() + granularity.slice(1)} trajectory`}
                data={(trendsRes?.points ?? []).map((p) => ({
                  period: p.period,
                  revenue: p.revenue,
                  gross_profit: p.gross_profit,
                  net_profit: p.net_profit,
                }))}
                xKey="period"
                unitLabel="₹"
                loading={loading}
                series={[
                  { dataKey: "revenue", label: "Revenue (INR)", color: colors.chart.primary },
                  { dataKey: "gross_profit", label: "Gross Profit (INR)", color: colors.chart.secondary },
                  { dataKey: "net_profit", label: "Net Profit (INR)", color: colors.chart.tertiary },
                ]}
              />
            </div>
          )}

          {activeTab === "products" && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <SectionHeading>Product Performance Rankings</SectionHeading>
                <div className="w-48">
                  <Select
                    aria-label="Sort products by"
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value as ProductSortBy)}
                    options={[
                      { value: "revenue", label: "Sort by Revenue" },
                      { value: "profit", label: "Sort by Net Profit" },
                      { value: "units_sold", label: "Sort by Units Sold" },
                    ]}
                  />
                </div>
              </div>
              <EditorialBarChart
                title="Top 10 Products"
                subtitle={`Ranked by ${sortBy.replace("_", " ")}`}
                data={(productsRes?.items ?? []).slice(0, 10).map((p) => ({
                  name: p.product_name,
                  revenue: p.revenue,
                  net_profit: p.net_profit,
                }))}
                xKey="name"
                unitLabel="₹"
                series={[
                  { dataKey: "revenue", label: "Revenue (INR)", color: colors.chart.primary },
                  { dataKey: "net_profit", label: "Net Profit (INR)", color: colors.chart.tertiary },
                ]}
              />
              <DataTable
                columns={productColumns}
                rows={productsRes?.items ?? []}
                rowKey={(r) => r.product_id}
                emptyMessage="No products in the selected scope."
              />
            </div>
          )}

          {activeTab === "categories" && (
            <div className="space-y-4">
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
                <EditorialBarChart
                  title="Category Revenue vs. Net Profit"
                  data={(categoriesRes?.items ?? []).map((c) => ({
                    category: c.category,
                    revenue: c.revenue,
                    net_profit: c.net_profit,
                  }))}
                  xKey="category"
                  unitLabel="₹"
                  series={[
                    { dataKey: "revenue", label: "Revenue (INR)", color: colors.chart.primary },
                    { dataKey: "net_profit", label: "Net Profit (INR)", color: colors.chart.secondary },
                  ]}
                />
                <EditorialDonutChart
                  title="Revenue Share by Category"
                  data={(categoriesRes?.items ?? []).map((c) => ({
                    name: c.category,
                    value: c.revenue,
                  }))}
                  unitLabel="₹"
                />
              </div>
              <DataTable
                columns={categoryColumns}
                rows={categoriesRes?.items ?? []}
                rowKey={(r) => r.category}
              />
            </div>
          )}

          {activeTab === "regions" && (
            <div className="space-y-4">
              <EditorialBarChart
                title="Regional Revenue & Net Profit"
                subtitle={
                  regionsRes && regionsRes.missing_city_records > 0
                    ? `${regionsRes.missing_city_records} record(s) with missing city excluded from city breakdown`
                    : undefined
                }
                data={(regionsRes?.regions ?? []).map((r) => ({
                  region: r.region,
                  revenue: r.revenue,
                  net_profit: r.net_profit,
                }))}
                xKey="region"
                unitLabel="₹"
                series={[
                  { dataKey: "revenue", label: "Revenue (INR)", color: colors.chart.primary },
                  { dataKey: "net_profit", label: "Net Profit (INR)", color: colors.chart.quaternary },
                ]}
              />
              <SectionHeading>Regional Summary</SectionHeading>
              <DataTable
                columns={regionColumns}
                rows={regionsRes?.regions ?? []}
                rowKey={(r) => r.region}
              />
              <SectionHeading>City Breakdown</SectionHeading>
              <DataTable
                columns={cityColumns}
                rows={regionsRes?.cities ?? []}
                rowKey={(r) => `${r.region}-${r.city}`}
              />
            </div>
          )}

          {activeTab === "channels" && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
                <EditorialDonutChart
                  title="Revenue by Sales Channel"
                  data={(channelsRes?.items ?? []).map((c) => ({
                    name: c.sales_channel,
                    value: c.revenue,
                  }))}
                  unitLabel="₹"
                />
                <EditorialDonutChart
                  title="Revenue by Payment Method"
                  data={(paymentsRes?.items ?? []).map((p) => ({
                    name: p.payment_method,
                    value: p.revenue,
                  }))}
                  unitLabel="₹"
                />
              </div>
              <SectionHeading>Sales Channel Performance</SectionHeading>
              <DataTable
                columns={channelColumns}
                rows={channelsRes?.items ?? []}
                rowKey={(r) => r.sales_channel}
              />
              <SectionHeading>Payment Method Distribution</SectionHeading>
              <DataTable
                columns={paymentColumns}
                rows={paymentsRes?.items ?? []}
                rowKey={(r) => r.payment_method}
              />
            </div>
          )}
        </>
      ) : null}
    </div>
  );
}
