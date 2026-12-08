"use client";

import { useState } from "react";

import { ProfitMetric, RevenueMetric } from "@/components/bi/BusinessIntelligence";
import {
  EditorialAreaChart,
  EditorialComparisonChart,
} from "@/components/charts/EditorialCharts";
import { DataTable, type DataTableColumn } from "@/components/data-display/DataDisplay";
import { Tabs } from "@/components/navigation/Navigation";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, MetricCard } from "@/components/ui/Card";
import { DateRangeControl, Select } from "@/components/ui/Input";
import {
  OverlineLabel,
  PageHeading,
  SectionHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { colors } from "@/lib/design-tokens";

interface PnlLineSlot {
  lineItem: string;
  sourceColumn: string;
  value: string;
  state: string;
}

const PNL_SLOTS: PnlLineSlot[] = [
  {
    lineItem: "Net Revenue (INR)",
    sourceColumn: "revenue_inr",
    value: "—",
    state: "Pending Phase 5",
  },
  {
    lineItem: "Discounts Granted (INR)",
    sourceColumn: "discount_amount_inr / discount_pct",
    value: "—",
    state: "Pending Phase 5",
  },
  {
    lineItem: "Cost of Goods Sold (COGS)",
    sourceColumn: "cogs_inr",
    value: "—",
    state: "Pending Phase 5",
  },
  {
    lineItem: "Gross Profit (INR)",
    sourceColumn: "gross_profit_inr",
    value: "—",
    state: "Pending Phase 5",
  },
  {
    lineItem: "Shipping Cost (INR)",
    sourceColumn: "shipping_cost_inr",
    value: "—",
    state: "Pending Phase 5",
  },
  {
    lineItem: "Operating Expenses (INR)",
    sourceColumn: "operating_expense_inr",
    value: "—",
    state: "Pending Phase 5",
  },
  {
    lineItem: "Net Profit (INR)",
    sourceColumn: "net_profit_inr",
    value: "—",
    state: "Pending Phase 5",
  },
];

export function ProfitFinanceView() {
  const [activeTab, setActiveTab] = useState("pnl");
  const [startDate, setStartDate] = useState("2025-01-01");
  const [endDate, setEndDate] = useState("2025-12-31");
  const [discountThreshold, setDiscountThreshold] = useState("15");

  const columns: DataTableColumn<PnlLineSlot>[] = [
    { key: "lineItem", header: "P&L Line Item", render: (r) => r.lineItem },
    {
      key: "sourceColumn",
      header: "CSV Field",
      numeric: true,
      render: (r) => r.sourceColumn,
    },
    {
      key: "value",
      header: "Computed Total",
      align: "right",
      numeric: true,
      render: (r) => r.value,
    },
    {
      key: "state",
      header: "Engine Status",
      align: "right",
      render: (r) => <Badge variant="neutral">{r.state}</Badge>,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Analytics &amp; Operations</OverlineLabel>
            <Badge variant="neutral">Analytics Not Connected Yet</Badge>
          </div>
          <PageHeading className="mt-1">Profit &amp; Finance</PageHeading>
          <SupportingText className="mt-1">
            Structured P&amp;L hierarchy covering Revenue, COGS, Gross Profit,
            Operating Expenses, Net Profit, Margins, and Discount Leakage.
          </SupportingText>
        </div>

        <Button
          variant="outline"
          size="sm"
          disabled
          title="P&L export activates in Phase 5 after calculation engine is connected"
        >
          Export P&amp;L (Phase 5)
        </Button>
      </div>

      {/* Controls */}
      <Card className="p-4 sm:p-5">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <DateRangeControl
            label="Fiscal Reporting Window"
            startDate={startDate}
            endDate={endDate}
            onStartDateChange={setStartDate}
            onEndDateChange={setEndDate}
          />
          <Select
            label="Discount Leakage Threshold"
            value={discountThreshold}
            onChange={(e) => setDiscountThreshold(e.target.value)}
            helperText="Applied in Phase 5 discount abuse detection"
            options={[
              { value: "10", label: "Flag discounts > 10%" },
              { value: "15", label: "Flag discounts > 15%" },
              { value: "20", label: "Flag discounts > 20%" },
            ]}
          />
        </div>
      </Card>

      {/* P&L KPI Slots */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <RevenueMetric />
        <MetricCard
          label="COGS (INR)"
          value="—"
          statusLabel="Analytics not connected yet"
          helperText="Computes from cogs_inr in Phase 5."
          accentTone="default"
        />
        <ProfitMetric label="Gross Profit (INR)" tone="lime" />
        <ProfitMetric label="Net Profit (INR)" tone="plum" />
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <MetricCard
          label="Gross Margin (%)"
          value="—"
          statusLabel="Analytics not connected yet"
          accentTone="lime"
        />
        <MetricCard
          label="Net Margin (%)"
          value="—"
          statusLabel="Analytics not connected yet"
          accentTone="plum"
        />
        <MetricCard
          label={`Discounts > ${discountThreshold}%`}
          value="—"
          statusLabel="Analytics not connected yet"
          accentTone="coral"
        />
      </div>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "pnl", label: "P&L Statement Bridge" },
          { id: "margins", label: "Margin & Expense Trends" },
          { id: "discounts", label: "Discount Impact" },
        ]}
      />

      {activeTab === "pnl" && (
        <section className="space-y-3">
          <SectionHeading>P&amp;L Line Items (Awaiting Phase 5 Engine)</SectionHeading>
          <DataTable
            columns={columns}
            rows={PNL_SLOTS}
            rowKey={(r) => r.lineItem}
          />
        </section>
      )}

      {activeTab === "margins" && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="min-w-0">
            <EditorialComparisonChart
              title="Revenue vs. Net Profit Margin"
              subtitle={`Window: ${startDate} → ${endDate}`}
              data={[]}
              xKey="period"
              barSeries={{
                dataKey: "rev",
                label: "Revenue",
                color: colors.chart.primary,
              }}
              lineSeries={{
                dataKey: "margin",
                label: "Margin %",
                color: colors.chart.secondary,
              }}
              emptyTitle="Profitability series not connected yet"
              emptyDescription="Deterministic monthly Revenue, COGS, and Net Profit calculate in Phase 5."
            />
          </div>
          <div className="min-w-0">
            <EditorialAreaChart
              title="Shipping &amp; Operating Expense Ratio"
              subtitle="shipping_cost_inr + operating_expense_inr"
              data={[]}
              xKey="period"
              series={[]}
              emptyTitle="Expense ratio not connected yet"
              emptyDescription="Expense-to-revenue ratios calculate in Phase 5."
            />
          </div>
        </div>
      )}

      {activeTab === "discounts" && (
        <EditorialAreaChart
          title={`Discount Leakage Analysis (> ${discountThreshold}% threshold)`}
          subtitle="Tracks discount_pct and margin impact by product & channel"
          data={[]}
          xKey="period"
          series={[]}
          emptyTitle="Discount analysis not connected yet"
          emptyDescription="Excessive discount detection connects in Phase 5."
        />
      )}
    </div>
  );
}
