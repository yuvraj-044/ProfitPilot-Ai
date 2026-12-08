"use client";

import { useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Database,
  RefreshCw,
  Sparkles,
} from "lucide-react";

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
import { MetricDisplay } from "@/components/data-display/DataDisplay";
import {
  ErrorState,
  SuccessNotification,
} from "@/components/feedback/Feedback";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, InsightCard, MetricCard } from "@/components/ui/Card";
import {
  BodyText,
  CardHeading,
  DisplayHeading,
  OverlineLabel,
  SectionHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { useSystemStatus } from "@/hooks/useSystemStatus";
import { colors } from "@/lib/design-tokens";

const DESIGN_PREVIEW_TREND_DATA = [
  { period: "Jan", baseline: 42, target: 46 },
  { period: "Feb", baseline: 45, target: 48 },
  { period: "Mar", baseline: 44, target: 50 },
  { period: "Apr", baseline: 51, target: 53 },
  { period: "May", baseline: 54, target: 56 },
  { period: "Jun", baseline: 58, target: 60 },
];

const DESIGN_PREVIEW_CATEGORY_DATA = [
  { category: "Cat A", indexValue: 64 },
  { category: "Cat B", indexValue: 52 },
  { category: "Cat C", indexValue: 41 },
  { category: "Cat D", indexValue: 34 },
  { category: "Cat E", indexValue: 28 },
];

export function ExecutiveOverview() {
  const {
    loading,
    registering,
    backendReachable,
    error,
    actionMessage,
    activeDataset,
    sampleSummary,
    refresh,
    registerSampleDataset,
  } = useSystemStatus();

  const [chartMode, setChartMode] = useState<"empty" | "layout-preview">("empty");
  const [dismissedNotice, setDismissedNotice] = useState(false);

  const isLayoutPreview = chartMode === "layout-preview";

  return (
    <div className="space-y-6">
      {/* Executive Welcome Banner */}
      <section className="rounded-md border border-ink bg-surface-elevated p-5 sm:p-7 shadow-subtle">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-2xl space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <OverlineLabel>ProfitPilot AI • Executive Overview</OverlineLabel>
              <Badge variant="informational">Synthetic Demonstration Dataset</Badge>
            </div>
            <DisplayHeading>Clarity for every business decision.</DisplayHeading>
            <BodyText className="text-text-secondary">
              A smarter way to understand performance, discover opportunities and
              drive growth. Dataset readiness and backend health are live below;
              analytical KPI calculations connect in Phase 5.
            </BodyText>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              variant="outline"
              size="md"
              loading={loading}
              leftIcon={<RefreshCw className="h-4 w-4" />}
              onClick={() => void refresh()}
            >
              Verify Backend
            </Button>
            <Button
              variant="primary"
              size="md"
              loading={registering}
              disabled={!backendReachable || !sampleSummary?.available}
              leftIcon={<Database className="h-4 w-4" />}
              onClick={() => {
                setDismissedNotice(false);
                void registerSampleDataset();
              }}
            >
              {sampleSummary?.registered_in_db
                ? "Sample Dataset Registered"
                : "Register Sample Dataset"}
            </Button>
          </div>
        </div>

        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-border-subtle pt-4">
          <DatasetStatusIndicator
            backendReachable={backendReachable}
            available={
              Boolean(activeDataset) || Boolean(sampleSummary?.available)
            }
            registeredInDb={
              Boolean(activeDataset) || Boolean(sampleSummary?.registered_in_db)
            }
            filename={
              activeDataset?.original_filename ??
              sampleSummary?.original_filename
            }
            rowCount={activeDataset?.row_count ?? sampleSummary?.row_count}
          />
          <div className="flex flex-wrap items-center gap-3 text-xs text-text-secondary">
            <span className="font-mono">
              {sampleSummary?.available
                ? `${sampleSummary.date_range.start} → ${sampleSummary.date_range.end} • ${sampleSummary.currency}`
                : "Awaiting backend dataset check"}
            </span>
            <Link
              href="/data"
              className="inline-flex items-center gap-1 font-heading font-semibold text-ink underline-offset-4 hover:underline"
            >
              <span>Data Management</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </section>

      {error && (
        <ErrorState
          title="Backend connectivity issue"
          message={error}
          onRetry={() => void refresh()}
        />
      )}

      {actionMessage && !dismissedNotice && (
        <SuccessNotification
          title="Dataset registration updated"
          message={actionMessage}
          onDismiss={() => setDismissedNotice(true)}
        />
      )}

      {/* Executive KPI Grid */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <SectionHeading>Executive KPI Summary</SectionHeading>
            <SupportingText>
              KPI values remain unassigned until the Phase 5 Python calculation
              engine is connected.
            </SupportingText>
          </div>
          <Badge variant="neutral">Analytics Not Connected Yet</Badge>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <RevenueMetric />
          <ProfitMetric label="Gross Profit (INR)" tone="lime" />
          <ProfitMetric label="Net Profit (INR)" tone="plum" />
          <MetricCard
            label="Profit Margin (%)"
            value="—"
            statusLabel="Analytics not connected yet"
            statusVariant="neutral"
            helperText="Gross and net margin percentages compute in Phase 5."
            accentTone="coral"
          />
        </div>
      </section>

      {/* Synthetic Sample Dataset Identity & Quality */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="p-4 sm:p-5 lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
            <div>
              <OverlineLabel>Synthetic Sample Dataset Telemetry</OverlineLabel>
              <CardHeading className="mt-0.5">
                {sampleSummary?.dataset_name ||
                  "ProfitPilot Retail Business Sample (INR)"}
              </CardHeading>
            </div>
            <Badge variant={sampleSummary?.is_valid ? "success" : "neutral"} dot>
              {sampleSummary?.is_valid ? "Validated Read-Only" : "Checking"}
            </Badge>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <MetricDisplay
              label="Unique Orders"
              value={
                sampleSummary?.available
                  ? sampleSummary.unique_orders.toLocaleString()
                  : "—"
              }
            />
            <MetricDisplay
              label="Customers"
              value={
                sampleSummary?.available
                  ? String(sampleSummary.unique_customers)
                  : "—"
              }
            />
            <MetricDisplay
              label="Products"
              value={
                sampleSummary?.available
                  ? String(sampleSummary.unique_products)
                  : "—"
              }
            />
            <MetricDisplay
              label="Employees"
              value={
                sampleSummary?.available
                  ? String(sampleSummary.unique_employees)
                  : "—"
              }
            />
          </div>
        </Card>

        <DataQualityIndicator summary={sampleSummary} />
      </section>

      {/* Performance Charts */}
      <section className="space-y-3">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <SectionHeading>Sales &amp; Category Trends</SectionHeading>
            <SupportingText>
              Toggle between the live disconnected state and a design-only layout
              preview.
            </SupportingText>
          </div>
          <div className="inline-flex rounded-md border border-border-default bg-surface-secondary p-1">
            <button
              type="button"
              onClick={() => setChartMode("empty")}
              className={`rounded px-3 py-1 font-heading text-xs font-semibold transition-colors ${
                !isLayoutPreview
                  ? "bg-ink text-canvas"
                  : "text-text-secondary hover:text-ink"
              }`}
            >
              Honest Empty State
            </button>
            <button
              type="button"
              onClick={() => setChartMode("layout-preview")}
              className={`rounded px-3 py-1 font-heading text-xs font-semibold transition-colors ${
                isLayoutPreview
                  ? "bg-ink text-canvas"
                  : "text-text-secondary hover:text-ink"
              }`}
            >
              Layout Preview (Placeholder)
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          <div className="min-w-0 lg:col-span-7">
            <EditorialAreaChart
              title="Sales & Revenue Trajectory"
              subtitle={
                isLayoutPreview
                  ? "Design-only placeholder curve — not real dataset sales"
                  : "Awaiting Phase 5 daily/monthly aggregation"
              }
              data={isLayoutPreview ? DESIGN_PREVIEW_TREND_DATA : []}
              xKey="period"
              designPreviewOnly={isLayoutPreview}
              unitLabel="idx"
              series={[
                {
                  dataKey: "baseline",
                  label: "Placeholder Series A",
                  color: colors.chart.primary,
                },
                {
                  dataKey: "target",
                  label: "Placeholder Reference",
                  color: colors.chart.secondary,
                  dashed: true,
                },
              ]}
            />
          </div>

          <div className="min-w-0 lg:col-span-5">
            <EditorialBarChart
              title="Category Performance"
              subtitle={
                isLayoutPreview
                  ? "Design-only category index — not real sales"
                  : "Awaiting Phase 5 category revenue breakdown"
              }
              data={isLayoutPreview ? DESIGN_PREVIEW_CATEGORY_DATA : []}
              xKey="category"
              designPreviewOnly={isLayoutPreview}
              unitLabel="idx"
              series={[
                {
                  dataKey: "indexValue",
                  label: "Placeholder Index",
                  color: colors.chart.tertiary,
                },
              ]}
            />
          </div>
        </div>
      </section>

      {/* Key Insights & Module Shortcuts */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <SectionHeading>Business Insights &amp; Workspaces</SectionHeading>
            <SupportingText>
              Navigate directly to specialized analytical and decision-intelligence
              views.
            </SupportingText>
          </div>
          <Badge variant="informational">Phase 3 Multi-Route Shell</Badge>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <InsightCard
            category="Sales & Revenue"
            severity="high"
            title="Analytics not connected yet"
            summary="Explore product, category, regional, and channel breakdown shells prepared for Phase 5 aggregation."
            sourceLabel="Route: /sales"
            action={
              <Link
                href="/sales"
                className="font-heading text-xs font-semibold text-ink underline underline-offset-4"
              >
                Open Sales Analytics →
              </Link>
            }
          />
          <InsightCard
            category="Profit & Finance"
            severity="medium"
            title="Analytics not connected yet"
            summary="Inspect the P&L structure (Revenue, COGS, Gross Profit, OpEx, Net Profit, Discounts) awaiting calculation."
            sourceLabel="Route: /finance"
            action={
              <Link
                href="/finance"
                className="font-heading text-xs font-semibold text-ink underline underline-offset-4"
              >
                Open Profit &amp; Finance →
              </Link>
            }
          />
          <InsightCard
            category="AI Business Assistant"
            severity="info"
            title="Groq agents not connected yet"
            summary="Preview the citation-ready assistant workspace connected to live backend Groq configuration status."
            sourceLabel="Route: /assistant"
            action={
              <Link
                href="/assistant"
                className="inline-flex items-center gap-1 font-heading text-xs font-semibold text-ink underline-offset-4"
              >
                <Sparkles className="h-3.5 w-3.5" />
                <span>Open Assistant →</span>
              </Link>
            }
          />
        </div>
      </section>
    </div>
  );
}
