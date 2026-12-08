"use client";

import { useState } from "react";
import Link from "next/link";
import { BarChart3 } from "lucide-react";

import {
  EditorialBarChart,
  EditorialDonutChart,
  EditorialLineChart,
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
import { useSystemStatus } from "@/hooks/useSystemStatus";

interface DimensionSlotRow {
  dimension: string;
  csvField: string;
  observedCardinality: string;
  status: string;
}

export function SalesAnalyticsView() {
  const { sampleSummary } = useSystemStatus();
  const [activeTab, setActiveTab] = useState("trends");
  const [startDate, setStartDate] = useState("2025-01-01");
  const [endDate, setEndDate] = useState("2025-12-31");
  const [channel, setChannel] = useState("all");
  const [region, setRegion] = useState("all");

  const resetFilters = () => {
    setStartDate("2025-01-01");
    setEndDate("2025-12-31");
    setChannel("all");
    setRegion("all");
  };

  const dimensionRows: DimensionSlotRow[] = [
    {
      dimension: "Products",
      csvField: "product_id / product_name",
      observedCardinality: sampleSummary?.available
        ? `${sampleSummary.unique_products} unique`
        : "Pending",
      status: "Analytics pending (Phase 5)",
    },
    {
      dimension: "Categories",
      csvField: "category",
      observedCardinality: sampleSummary?.available
        ? `${sampleSummary.unique_categories} unique`
        : "Pending",
      status: "Analytics pending (Phase 5)",
    },
    {
      dimension: "Regions",
      csvField: "region",
      observedCardinality: sampleSummary?.available
        ? `${sampleSummary.unique_regions} unique`
        : "Pending",
      status: "Analytics pending (Phase 5)",
    },
    {
      dimension: "Sales Channels",
      csvField: "sales_channel",
      observedCardinality: sampleSummary?.available
        ? `${sampleSummary.unique_sales_channels} unique`
        : "Pending",
      status: "Analytics pending (Phase 5)",
    },
    {
      dimension: "Customer Segments",
      csvField: "customer_segment",
      observedCardinality: "Schema verified",
      status: "Analytics pending (Phase 5)",
    },
  ];

  const columns: DataTableColumn<DimensionSlotRow>[] = [
    { key: "dimension", header: "Dimension", render: (r) => r.dimension },
    {
      key: "csvField",
      header: "Source Columns",
      numeric: true,
      render: (r) => r.csvField,
    },
    {
      key: "observedCardinality",
      header: "Observed in Sample CSV",
      numeric: true,
      render: (r) => r.observedCardinality,
    },
    {
      key: "status",
      header: "Aggregation State",
      align: "right",
      render: (r) => <Badge variant="neutral">{r.status}</Badge>,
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
          <PageHeading className="mt-1">Sales Analytics</PageHeading>
          <SupportingText className="mt-1">
            Sales trends, product rankings, categories, regions, channels, and
            customer segment breakdowns prepared for Phase 5 Python execution.
          </SupportingText>
        </div>

        <Link
          href="/data"
          className="font-heading text-xs font-semibold text-ink underline underline-offset-4"
        >
          Inspect Source CSV in Data Management →
        </Link>
      </div>

      {/* Interactive Filter Toolbar */}
      <Card className="p-4 sm:p-5 space-y-4">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <DateRangeControl
            label="Order Date Window"
            startDate={startDate}
            endDate={endDate}
            onStartDateChange={setStartDate}
            onEndDateChange={setEndDate}
          />
          <Select
            label="Sales Channel"
            value={channel}
            onChange={(e) => setChannel(e.target.value)}
            options={[
              { value: "all", label: "All Channels (3)" },
              { value: "Online", label: "Online" },
              { value: "Marketplace", label: "Marketplace" },
              { value: "In-Store", label: "In-Store" },
            ]}
          />
          <Select
            label="Region"
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            options={[
              { value: "all", label: "All Regions (5)" },
              { value: "North", label: "North" },
              { value: "West", label: "West" },
              { value: "South", label: "South" },
              { value: "East", label: "East" },
              { value: "Central", label: "Central" },
            ]}
          />
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border-subtle pt-3 text-xs text-text-secondary">
          <span className="font-mono">
            Active filter scope: {startDate} → {endDate} • Channel: {channel} •
            Region: {region}
          </span>
          <Button variant="ghost" size="sm" onClick={resetFilters}>
            Reset Filters
          </Button>
        </div>
      </Card>

      {/* Honest KPI Placeholders */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Total Sales Revenue (INR)"
          value="—"
          statusLabel="Analytics not connected yet"
          helperText="Computes from revenue_inr in Phase 5."
          icon={<BarChart3 className="h-4 w-4" />}
        />
        <MetricCard
          label="Units Sold"
          value="—"
          statusLabel="Analytics not connected yet"
          helperText="Computes from quantity in Phase 5."
          accentTone="lime"
        />
        <MetricCard
          label="Average Order Value"
          value="—"
          statusLabel="Analytics not connected yet"
          helperText="Computed across filtered orders in Phase 5."
          accentTone="plum"
        />
        <MetricCard
          label="Filtered Orders"
          value="—"
          statusLabel="Analytics not connected yet"
          helperText={
            sampleSummary?.available
              ? `${sampleSummary.unique_orders.toLocaleString()} total orders in synthetic CSV`
              : "Awaiting backend summary"
          }
          accentTone="coral"
        />
      </div>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "trends", label: "Trends & Channels" },
          { id: "products", label: "Products & Categories" },
          { id: "segments", label: "Regions & Segments" },
        ]}
      />

      {activeTab === "trends" && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="min-w-0 lg:col-span-7">
            <EditorialLineChart
              title="Sales Trend Over Time"
              subtitle={`Filter scope: ${startDate} to ${endDate} (${channel})`}
              data={[]}
              xKey="period"
              series={[]}
              emptyTitle="Sales trend analytics not connected yet"
              emptyDescription="Monthly and daily order_date aggregations will populate here in Phase 5."
            />
          </div>
          <div className="min-w-0 lg:col-span-5">
            <EditorialDonutChart
              title="Revenue by Sales Channel"
              subtitle="Online, Marketplace, and In-Store split"
              data={[]}
              emptyTitle="Channel split not connected yet"
              emptyDescription="Channel share calculates deterministically in Phase 5."
            />
          </div>
        </div>
      )}

      {activeTab === "products" && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="min-w-0">
            <EditorialBarChart
              title="Top Product Performance"
              subtitle="12 retail SKUs in sample schema"
              data={[]}
              xKey="product"
              series={[]}
              emptyTitle="Product ranking not connected yet"
              emptyDescription="Product-level revenue and unit rankings connect in Phase 5."
            />
          </div>
          <div className="min-w-0">
            <EditorialBarChart
              title="Category Performance"
              subtitle="6 retail product categories"
              data={[]}
              xKey="category"
              series={[]}
              emptyTitle="Category breakdown not connected yet"
              emptyDescription="Category aggregations connect in Phase 5."
            />
          </div>
        </div>
      )}

      {activeTab === "segments" && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="min-w-0">
            <EditorialBarChart
              title="Regional Sales Distribution"
              subtitle="North, West, South, East, Central"
              data={[]}
              xKey="region"
              series={[]}
              emptyTitle="Regional breakdown not connected yet"
              emptyDescription="Regional revenue aggregations connect in Phase 5."
            />
          </div>
          <div className="min-w-0">
            <EditorialDonutChart
              title="Customer Segment Contribution"
              subtitle="Grouped by customer_segment"
              data={[]}
              emptyTitle="Segment breakdown not connected yet"
              emptyDescription="Segment sales share connects in Phase 5."
            />
          </div>
        </div>
      )}

      <section className="space-y-3">
        <SectionHeading>Sales Schema Dimensions Ready</SectionHeading>
        <DataTable
          columns={columns}
          rows={dimensionRows}
          rowKey={(r) => r.dimension}
        />
      </section>
    </div>
  );
}
