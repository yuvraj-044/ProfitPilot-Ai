"use client";

import { useState } from "react";
import { Briefcase, Package } from "lucide-react";

import { EditorialBarChart } from "@/components/charts/EditorialCharts";
import { EmptyState } from "@/components/feedback/Feedback";
import { Tabs } from "@/components/navigation/Navigation";
import { Badge } from "@/components/ui/Badge";
import { Card, MetricCard } from "@/components/ui/Card";
import { Select } from "@/components/ui/Input";
import {
  OverlineLabel,
  PageHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { useSystemStatus } from "@/hooks/useSystemStatus";

export function InventoryOperationsView() {
  const { sampleSummary } = useSystemStatus();
  const [activeTab, setActiveTab] = useState("stock");
  const [category, setCategory] = useState("all");

  const missingEmployeeHours =
    sampleSummary?.missing_values.columns_with_missing.employee_hours_for_order;

  return (
    <div className="space-y-6">
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <OverlineLabel>Analytics &amp; Operations</OverlineLabel>
          <Badge variant="neutral">Analytics Not Connected Yet</Badge>
        </div>
        <PageHeading className="mt-1">Inventory &amp; Operations</PageHeading>
        <SupportingText className="mt-1">
          Stock indicators, reorder levels, product operations, and employee
          sales target performance prepared for Phase 5 calculation engines.
        </SupportingText>
      </div>

      <Card className="p-4 sm:p-5">
        <div className="max-w-sm">
          <Select
            label="Product Category Scope"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            options={[
              { value: "all", label: "All Categories (6)" },
              { value: "Electronics", label: "Electronics" },
              { value: "Clothing", label: "Clothing" },
              { value: "Accessories", label: "Accessories" },
              { value: "Footwear", label: "Footwear" },
              { value: "Home", label: "Home" },
              { value: "Personal Care", label: "Personal Care" },
            ]}
          />
        </div>
      </Card>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Products Tracked (Sample CSV)"
          value={
            sampleSummary?.available
              ? String(sampleSummary.unique_products)
              : "—"
          }
          statusLabel={
            sampleSummary?.available ? "Verified Count" : "Awaiting Backend"
          }
          statusVariant={sampleSummary?.available ? "success" : "neutral"}
          helperText="Distinct product_id count in synthetic CSV."
          icon={<Package className="h-4 w-4" />}
          accentTone="lime"
        />
        <MetricCard
          label="Employees Tracked (Sample CSV)"
          value={
            sampleSummary?.available
              ? String(sampleSummary.unique_employees)
              : "—"
          }
          statusLabel={
            sampleSummary?.available ? "Verified Count" : "Awaiting Backend"
          }
          statusVariant={sampleSummary?.available ? "success" : "neutral"}
          helperText={
            typeof missingEmployeeHours === "number"
              ? `${missingEmployeeHours} blank employee_hours_for_order values preserved`
              : "Distinct employee_id count in synthetic CSV."
          }
          icon={<Briefcase className="h-4 w-4" />}
        />
        <MetricCard
          label="Reorder Alerts"
          value="—"
          statusLabel="Analytics not connected yet"
          helperText="stock_on_hand_at_order vs. reorder_level computes in Phase 5."
          accentTone="coral"
        />
        <MetricCard
          label="Target Attainment (%)"
          value="—"
          statusLabel="Analytics not connected yet"
          helperText="employee_monthly_sales_target_inr analysis connects in Phase 5."
          accentTone="plum"
        />
      </div>

      <Tabs
        activeTab={activeTab}
        onChange={setActiveTab}
        tabs={[
          { id: "stock", label: "Stock & Reorder Levels" },
          { id: "operations", label: "Product Operations" },
          { id: "workforce", label: "Employee Performance" },
        ]}
      />

      {activeTab === "stock" && (
        <EditorialBarChart
          title="Stock on Hand vs. Reorder Level"
          subtitle={`Category scope: ${category}`}
          data={[]}
          xKey="product"
          series={[]}
          emptyTitle="Inventory diagnostics not connected yet"
          emptyDescription="Reorder alerts, inventory turnover, and stockout risks calculate in Phase 5."
        />
      )}

      {activeTab === "operations" && (
        <EmptyState
          title="Product operations table not connected yet"
          description="Unit cost, unit velocity, and fulfillment shipping cost metrics will populate from Python analytics in Phase 5."
        />
      )}

      {activeTab === "workforce" && (
        <EmptyState
          title="Employee performance view not connected yet"
          description="Monthly sales target attainment and order-hour efficiency across all 15 employees (handling blank hours without zero-imputation) connect in Phase 5."
        />
      )}
    </div>
  );
}
