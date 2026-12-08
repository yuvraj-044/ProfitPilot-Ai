"use client";

import { useCallback, useEffect, useState } from "react";
import { Percent, Receipt, Wallet } from "lucide-react";

import { AnalyticsFilterBar } from "@/components/bi/AnalyticsFilterBar";
import {
  AnalyticsEmptyFilterState,
  AnalyticsNoDatasetState,
  AnalyticsNoticesBanner,
} from "@/components/bi/AnalyticsStates";
import { ProfitMetric, RevenueMetric } from "@/components/bi/BusinessIntelligence";
import {
  EditorialAreaChart,
  EditorialBarChart,
  EditorialComparisonChart,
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
  DiscountBucketItem,
  ExpenseBreakdownItem,
  FinanceDiscountsResponse,
  FinanceExpensesResponse,
  FinanceSummaryResponse,
  FinanceTrendsResponse,
  TrendGranularity,
} from "@/types/api";

export function ProfitFinanceView() {
  const { activeDataset } = useSystemStatus();
  const { filters, resetFilters } = useAnalyticsFilters();

  const [activeTab, setActiveTab] = useState("pnl");
  const [granularity, setGranularity] = useState<TrendGranularity>("monthly");
  const [thresholdPct, setThresholdPct] = useState(15);

  const [summaryRes, setSummaryRes] = useState<FinanceSummaryResponse | null>(null);
  const [trendsRes, setTrendsRes] = useState<FinanceTrendsResponse | null>(null);
  const [expensesRes, setExpensesRes] = useState<FinanceExpensesResponse | null>(null);
  const [discountsRes, setDiscountsRes] = useState<FinanceDiscountsResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [noActiveDataset, setNoActiveDataset] = useState(false);

  const loadFinance = useCallback(async () => {
    setLoading(true);
    setError(null);
    setNoActiveDataset(false);
    try {
      const [sum, tr, exp, disc] = await Promise.all([
        apiClient.getFinanceSummary(filters),
        apiClient.getFinanceTrends(filters, granularity),
        apiClient.getFinanceExpenses(filters),
        apiClient.getFinanceDiscounts(filters, thresholdPct),
      ]);
      setSummaryRes(sum);
      setTrendsRes(tr);
      setExpensesRes(exp);
      setDiscountsRes(disc);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 404) {
        setNoActiveDataset(true);
      } else {
        setError(
          err instanceof Error ? err.message : "Failed to load financial analytics."
        );
      }
    } finally {
      setLoading(false);
    }
  }, [filters, granularity, thresholdPct]);

  useEffect(() => {
    void loadFinance();
  }, [loadFinance]);

  const expenseColumns: DataTableColumn<ExpenseBreakdownItem>[] = [
    { key: "component", header: "Cost Component", render: (r) => <span className="font-medium text-ink">{r.component}</span> },
    { key: "amount", header: "Amount (INR)", align: "right", numeric: true, render: (r) => formatInr(r.amount) },
    { key: "pct_rev", header: "% of Revenue", align: "right", numeric: true, render: (r) => formatPct(r.pct_of_revenue) },
    { key: "pct_cost", header: "% of Total Costs", align: "right", numeric: true, render: (r) => formatPct(r.pct_of_total_costs) },
  ];

  const categoryMarginColumns: DataTableColumn<CategoryPerformanceItem>[] = [
    { key: "category", header: "Category", render: (r) => <span className="font-medium text-ink">{r.category}</span> },
    { key: "revenue", header: "Revenue", align: "right", numeric: true, render: (r) => formatInr(r.revenue) },
    { key: "cogs", header: "COGS", align: "right", numeric: true, render: (r) => formatInr(r.cogs) },
    { key: "gp", header: "Gross Profit", align: "right", numeric: true, render: (r) => formatInr(r.gross_profit) },
    { key: "np", header: "Net Profit", align: "right", numeric: true, render: (r) => formatInr(r.net_profit) },
    { key: "gm", header: "Gross Margin", align: "right", numeric: true, render: (r) => formatPct(r.gross_margin_pct) },
    { key: "nm", header: "Net Margin", align: "right", numeric: true, render: (r) => formatPct(r.net_margin_pct) },
  ];

  const discountColumns: DataTableColumn<DiscountBucketItem>[] = [
    { key: "bucket", header: "Discount Tier", render: (r) => <span className="font-medium text-ink">{r.bucket}</span> },
    { key: "orders", header: "Orders", align: "right", numeric: true, render: (r) => formatNumber(r.orders) },
    { key: "rev", header: "Revenue After Disc.", align: "right", numeric: true, render: (r) => formatInr(r.revenue_after_discounts) },
    { key: "disc", header: "Discount Amount", align: "right", numeric: true, render: (r) => formatInr(r.discount_amount) },
    { key: "avg", header: "Avg Disc %", align: "right", numeric: true, render: (r) => formatPct(r.average_discount_pct) },
    { key: "np", header: "Net Profit", align: "right", numeric: true, render: (r) => formatInr(r.net_profit) },
    { key: "nm", header: "Net Margin", align: "right", numeric: true, render: (r) => formatPct(r.net_margin_pct) },
  ];

  const k = summaryRes?.kpis;

  return (
    <div className="space-y-6">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <OverlineLabel>Analytics &amp; Operations</OverlineLabel>
          <Badge variant="success">Python Engine Connected</Badge>
        </div>
        <PageHeading className="mt-1">Profit &amp; Finance</PageHeading>
        <SupportingText className="mt-1">
          Revenue-to-net-profit P&amp;L waterfall, cost structure breakdown,
          category margins, and observational discount tier analysis.
        </SupportingText>
      </div>

      <AnalyticsFilterBar
        datasetName={summaryRes?.dataset_name ?? activeDataset?.original_filename}
        filteredRowCount={summaryRes?.filtered_row_count}
        sourceRowCount={summaryRes?.source_row_count}
      />

      {error && (
        <ErrorState
          title="Unable to load financial analytics"
          message={error}
          onRetry={() => void loadFinance()}
        />
      )}

      {noActiveDataset ? (
        <AnalyticsNoDatasetState />
      ) : loading && !k ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((idx) => (
            <Card key={idx} className="p-5">
              <LoadingSkeleton lines={3} />
            </Card>
          ))}
        </div>
      ) : summaryRes && summaryRes.filtered_row_count === 0 ? (
        <AnalyticsEmptyFilterState onReset={resetFilters} />
      ) : k ? (
        <>
          <AnalyticsNoticesBanner
            methodology={
              summaryRes?.disclaimer
                ? `${summaryRes.methodology ?? ""} ${summaryRes.disclaimer}`
                : summaryRes?.methodology
            }
            warnings={[
              ...(summaryRes?.warnings ?? []),
              ...(trendsRes?.warnings ?? []),
            ]}
          />

          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <RevenueMetric
              connectedValue={formatCompactInr(k.revenue)}
              subtitle={`Exact: ${formatInr(k.revenue)} • ${formatInr(k.revenue_per_order)} / order`}
            />
            <ProfitMetric
              label="Gross Profit (INR)"
              connectedValue={formatCompactInr(k.gross_profit)}
              subtitle={`COGS ${formatCompactInr(k.cogs)} • Gross margin ${formatPct(k.gross_profit_margin_pct)}`}
              tone="lime"
            />
            <ProfitMetric
              label="Net Profit (INR)"
              connectedValue={formatCompactInr(k.net_profit)}
              subtitle={`Exact: ${formatInr(k.net_profit)} • ${formatInr(k.profit_per_order)} / order`}
              tone="plum"
            />
            <MetricCard
              label="Operating + Shipping"
              value={formatCompactInr(k.shipping_expenses + k.operating_expenses)}
              statusLabel={`Net Margin ${formatPct(k.net_profit_margin_pct)}`}
              statusVariant="informational"
              helperText={`Shipping ${formatCompactInr(k.shipping_expenses)} • OpEx ${formatCompactInr(k.operating_expenses)}`}
              icon={<Wallet className="h-4 w-4" />}
              accentTone="coral"
            />
          </section>

          <Tabs
            activeTab={activeTab}
            onChange={setActiveTab}
            tabs={[
              { id: "pnl", label: "P&L Trends" },
              { id: "expenses", label: "Expenses & Margins" },
              { id: "discounts", label: "Discount Analysis" },
            ]}
          />

          {activeTab === "pnl" && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <SectionHeading>Financial P&amp;L Trajectory</SectionHeading>
                <div className="w-44">
                  <Select
                    aria-label="Finance trend granularity"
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
              <EditorialComparisonChart
                title="Revenue vs. Net Profit Over Time"
                subtitle={`${granularity.charAt(0).toUpperCase() + granularity.slice(1)} P&L comparison`}
                data={(trendsRes?.points ?? []).map((p) => ({
                  period: p.period,
                  revenue: p.revenue,
                  net_profit: p.net_profit,
                }))}
                xKey="period"
                unitLabel="₹"
                barSeries={{
                  dataKey: "revenue",
                  label: "Revenue (INR)",
                  color: colors.chart.primary,
                }}
                lineSeries={{
                  dataKey: "net_profit",
                  label: "Net Profit (INR)",
                  color: colors.chart.tertiary,
                }}
              />
              <EditorialAreaChart
                title="COGS, Shipping & Operating Expense Composition"
                data={(trendsRes?.points ?? []).map((p) => ({
                  period: p.period,
                  cogs: p.cogs,
                  shipping_cost: p.shipping_cost,
                  operating_expense: p.operating_expense,
                }))}
                xKey="period"
                unitLabel="₹"
                series={[
                  { dataKey: "cogs", label: "COGS (INR)", color: colors.chart.quaternary },
                  { dataKey: "shipping_cost", label: "Shipping (INR)", color: colors.chart.secondary },
                  { dataKey: "operating_expense", label: "OpEx (INR)", color: colors.chart.primary },
                ]}
              />
            </div>
          )}

          {activeTab === "expenses" && (
            <div className="space-y-5">
              <EditorialBarChart
                title="Cost Component Breakdown"
                subtitle={`Total Costs: ${formatInr(expensesRes?.total_costs)} against Revenue ${formatInr(expensesRes?.total_revenue)}`}
                data={(expensesRes?.breakdown ?? []).map((b) => ({
                  component: b.component,
                  amount: b.amount,
                }))}
                xKey="component"
                unitLabel="₹"
                series={[
                  { dataKey: "amount", label: "Amount (INR)", color: colors.chart.quaternary },
                ]}
              />
              <SectionHeading>Expense Structure</SectionHeading>
              <DataTable
                columns={expenseColumns}
                rows={expensesRes?.breakdown ?? []}
                rowKey={(r) => r.component}
              />
              <SectionHeading>Profitability by Category</SectionHeading>
              <DataTable
                columns={categoryMarginColumns}
                rows={summaryRes.profit_by_category}
                rowKey={(r) => r.category}
              />
            </div>
          )}

          {activeTab === "discounts" && discountsRes && (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <SectionHeading>Discount Impact &amp; Tier Comparison</SectionHeading>
                <div className="w-52">
                  <Select
                    aria-label="High discount threshold percentage"
                    value={String(thresholdPct)}
                    onChange={(e) => setThresholdPct(Number(e.target.value))}
                    options={[
                      { value: "10", label: "High Discount >= 10%" },
                      { value: "15", label: "High Discount >= 15%" },
                      { value: "20", label: "High Discount >= 20%" },
                      { value: "25", label: "High Discount >= 25%" },
                    ]}
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <MetricCard
                  label="Total Discounts Granted"
                  value={formatCompactInr(discountsRes.total_discount_amount)}
                  helperText={`Exact: ${formatInr(discountsRes.total_discount_amount)}`}
                  icon={<Receipt className="h-4 w-4" />}
                  accentTone="coral"
                />
                <MetricCard
                  label="Gross Sales Before Discounts"
                  value={formatCompactInr(discountsRes.gross_revenue_before_discounts)}
                  statusLabel={`${formatPct(discountsRes.discount_share_of_gross_revenue_pct)} discounted`}
                  statusVariant="warning"
                  helperText={`Net revenue after discounts: ${formatCompactInr(discountsRes.revenue_after_discounts)}`}
                />
                <MetricCard
                  label="Discounted vs. Full-Price Orders"
                  value={`${formatNumber(discountsRes.discounted_orders)} / ${formatNumber(discountsRes.zero_discount_orders)}`}
                  helperText={`Overall average discount: ${formatPct(discountsRes.average_discount_pct)}`}
                  icon={<Percent className="h-4 w-4" />}
                  accentTone="plum"
                />
              </div>

              <AnalyticsNoticesBanner methodology={discountsRes.methodology} />

              <DataTable
                columns={discountColumns}
                rows={discountsRes.buckets}
                rowKey={(r) => r.bucket}
              />
            </div>
          )}
        </>
      ) : null}
    </div>
  );
}
