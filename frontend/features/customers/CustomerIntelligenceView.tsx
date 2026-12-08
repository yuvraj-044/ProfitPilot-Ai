"use client";

import { useState } from "react";
import { Users } from "lucide-react";

import {
  EditorialBarChart,
  EditorialDonutChart,
} from "@/components/charts/EditorialCharts";
import { EmptyState } from "@/components/feedback/Feedback";
import { Tabs } from "@/components/navigation/Navigation";
import { Badge } from "@/components/ui/Badge";
import { Card, MetricCard } from "@/components/ui/Card";
import { SearchInput, Select } from "@/components/ui/Input";
import {
  OverlineLabel,
  PageHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { useSystemStatus } from "@/hooks/useSystemStatus";

export function CustomerIntelligenceView() {
  const { sampleSummary } = useSystemStatus();
  const [activeTab, setActiveTab] = useState("segments");
  const [segmentFilter, setSegmentFilter] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");

  return (
    <div className="space-y-6">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <OverlineLabel>Analytics &amp; Operations</OverlineLabel>
          <Badge variant="neutral">Analytics &amp; ML Not Connected Yet</Badge>
        </div>
        <PageHeading className="mt-1">Customer Intelligence</PageHeading>
        <SupportingText className="mt-1">
          Customer segmentation, purchasing behaviour, top customer rankings, and
          predictive churn modeling prepared for Phase 5.
        </SupportingText>
      </div>

      {/* Filters */}
      <Card className="p-4 sm:p-5">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <Select
            label="Customer Segment Filter"
            value={segmentFilter}
            onChange={(e) => setSegmentFilter(e.target.value)}
            options={[
              { value: "all", label: "All Segments" },
              { value: "Loyal", label: "Loyal" },
              { value: "Regular", label: "Regular" },
              { value: "New", label: "New" },
              { value: "High Value", label: "High Value" },
            ]}
          />
          <SearchInput
            label="Search Customer ID"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onClear={() => setSearchQuery("")}
            placeholder="e.g. C0241 (queries activate in Phase 5)..."
          />
        </div>
      </Card>

      {/* Customer Metrics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Unique Customers (Sample CSV)"
          value={
            sampleSummary?.available
              ? String(sampleSummary.unique_customers)
              : "—"
          }
          statusLabel={
            sampleSummary?.available ? "Verified Count" : "Awaiting Backend"
          }
          statusVariant={sampleSummary?.available ? "success" : "neutral"}
          helperText="Observed distinct customer_id count in synthetic CSV."
          icon={<Users className="h-4 w-4" />}
          accentTone="lime"
        />
        <MetricCard
          label="Repeat Purchase Rate"
          value="—"
          statusLabel="Analytics not connected yet"
          helperText="Computes from order history in Phase 5."
        />
        <MetricCard
          label="Average Customer LTV (INR)"
          value="—"
          statusLabel="Analytics not connected yet"
          helperText="Computes in Phase 5."
          accentTone="plum"
        />
        <MetricCard
          label="Churn Risk Cohort"
          value="—"
          statusLabel="ML not connected yet"
          helperText="Scikit-learn churn model connects in Phase 5."
          accentTone="coral"
        />
      </div>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "segments", label: "Segment Breakdown" },
          { id: "behaviour", label: "Purchasing Behaviour" },
          { id: "top", label: "Top Customers" },
        ]}
      />

      {activeTab === "segments" && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="min-w-0">
            <EditorialDonutChart
              title="Customer Segment Distribution"
              subtitle={`Filter: ${segmentFilter}`}
              data={[]}
              emptyTitle="Customer segmentation not connected yet"
              emptyDescription="Segment counts and revenue shares calculate in Phase 5."
            />
          </div>
          <div className="min-w-0">
            <EditorialBarChart
              title="Segment Revenue Contribution"
              subtitle="Grouped by customer_segment"
              data={[]}
              xKey="segment"
              series={[]}
              emptyTitle="Segment revenue not connected yet"
              emptyDescription="Deterministic segment aggregations connect in Phase 5."
            />
          </div>
        </div>
      )}

      {activeTab === "behaviour" && (
        <EditorialBarChart
          title="Order Frequency & Basket Size Distribution"
          subtitle="Awaiting Python cohort & RFM calculations"
          data={[]}
          xKey="bucket"
          series={[]}
          emptyTitle="Purchasing behaviour not connected yet"
          emptyDescription="RFM and repeat order distributions compute in Phase 5."
        />
      )}

      {activeTab === "top" && (
        <EmptyState
          title="Top customers table not connected yet"
          description={`Customer rankings and LTV scores across the ${
            sampleSummary?.available ? sampleSummary.unique_customers : 250
          } synthetic customers will load here in Phase 5.`}
        />
      )}
    </div>
  );
}
