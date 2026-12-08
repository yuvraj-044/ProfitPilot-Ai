"use client";

import { useState } from "react";
import {
  CheckCircle2,
  Database,
  Layers,
  RefreshCw,
  Sparkles,
} from "lucide-react";

import {
  DataQualityIndicator,
  DatasetStatusIndicator,
  ProfitMetric,
  RevenueMetric,
} from "@/components/bi/BusinessIntelligence";
import { MetricDisplay } from "@/components/data-display/DataDisplay";
import {
  EditorialAreaChart,
  EditorialBarChart,
} from "@/components/charts/EditorialCharts";
import {
  ErrorState,
  SuccessNotification,
} from "@/components/feedback/Feedback";
import { Tabs } from "@/components/navigation/Navigation";
import type { ModuleId } from "@/components/shell/navConfig";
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
import { DesignSystemShowcase } from "@/features/dashboard-preview/DesignSystemShowcase";
import type { SystemStatusState } from "@/hooks/useSystemStatus";
import { colors } from "@/lib/design-tokens";

/**
 * Design-only placeholder series used strictly when the user switches to
 * "Design Preview Layout". Never presented as actual dataset analytics.
 */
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

interface DashboardPreviewProps {
  status: SystemStatusState;
  onNavigateModule: (id: ModuleId) => void;
}

export function DashboardPreview({
  status,
  onNavigateModule,
}: DashboardPreviewProps) {
  const [activeTab, setActiveTab] = useState<"preview" | "design-system">("preview");
  const [chartMode, setChartMode] = useState<"empty" | "layout-preview">("empty");
  const [dismissedNotice, setDismissedNotice] = useState(false);

  const {
    loading,
    registering,
    backendReachable,
    error,
    actionMessage,
    sampleSummary,
    refresh,
    registerSampleDataset,
  } = status;

  const isLayoutPreview = chartMode === "layout-preview";

  return (
    <div className="space-y-6">
      {/* Editorial Hero Header */}
      <section className="rounded-md border border-ink bg-surface-elevated p-5 sm:p-7 shadow-subtle">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-2xl space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <OverlineLabel>ProfitPilot AI • Business Intelligence</OverlineLabel>
              <Badge variant="informational">Phase 2 Design System</Badge>
            </div>
            <DisplayHeading>
              Clarity for every business decision.
            </DisplayHeading>
            <BodyText className="text-text-secondary">
              A smarter way to understand performance, discover opportunities and
              drive growth. Verified sample dataset connectivity is live below;
              calculation metrics remain disconnected until Phase 5.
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
              onClick={() => void registerSampleDataset()}
            >
              {sampleSummary?.registered_in_db
                ? "Sample Dataset Registered"
                : "Register Sample Dataset"}
            </Button>
          </div>
        </div>

        {/* Live Sample Dataset Identity Bar */}
        <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t border-border-subtle pt-4">
          <DatasetStatusIndicator
            backendReachable={backendReachable}
            available={Boolean(sampleSummary?.available)}
            registeredInDb={Boolean(sampleSummary?.registered_in_db)}
            filename={sampleSummary?.original_filename}
            rowCount={sampleSummary?.row_count}
          />
          <div className="flex flex-wrap items-center gap-2 text-xs text-text-secondary">
            <span className="font-mono">
              {sampleSummary?.available
                ? `${sampleSummary.date_range.start} → ${sampleSummary.date_range.end} • ${sampleSummary.currency}`
                : "Sample CSV awaiting backend check"}
            </span>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => onNavigateModule("data-centre")}
            >
              Open Data Centre →
            </Button>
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

      {/* Workspace Tabs: Dashboard Design Preview vs Full Design System Library */}
      <Tabs
        activeTab={activeTab}
        onChange={(id) => setActiveTab(id as "preview" | "design-system")}
        tabs={[
          { id: "preview", label: "Dashboard Design Preview" },
          {
            id: "design-system",
            label: "Design System Components",
            badge: "Library",
          },
        ]}
      />

      {activeTab === "design-system" ? (
        <DesignSystemShowcase sampleSummary={sampleSummary} />
      ) : (
        <div className="space-y-6">
          {/* KPI Metric Placeholders (No Fake Figures) */}
          <section aria-labelledby="kpi-preview-heading" className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <SectionHeading>
                  Executive KPI Grid (Design State)
                </SectionHeading>
                <SupportingText>
                  Metric slots remain unpopulated until Phase 5 Python
                  calculations are connected.
                </SupportingText>
              </div>
              <Badge variant="neutral">Zero Synthetic KPI Figures</Badge>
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
                helperText="Gross & net margin percentages compute in Phase 5."
                accentTone="coral"
              />
            </div>
          </section>

          {/* Sample Dataset Structural Telemetry + Quality */}
          <section className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <Card className="p-4 sm:p-5 lg:col-span-2">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
                <div>
                  <OverlineLabel>Active Sample Dataset Identity</OverlineLabel>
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
                  label="Orders"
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

          {/* Chart Design Preview Section */}
          <section className="space-y-3">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <SectionHeading>Visualization Architecture</SectionHeading>
                <SupportingText>
                  Toggle between the live disconnected state and a clearly
                  labeled structural layout preview.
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
                  title="Revenue Trend Chart Design"
                  subtitle={
                    isLayoutPreview
                      ? "Design-only structural placeholder — not actual business performance"
                      : "Awaiting Phase 5 time-series aggregation from profitpilot_retail_business.csv"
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
                  footer={
                    isLayoutPreview ? (
                      <span className="font-mono text-[11px] text-text-plum">
                        Notice: Placeholder index values shown solely to demonstrate
                        Recharts styling.
                      </span>
                    ) : undefined
                  }
                />
              </div>

              <div className="min-w-0 lg:col-span-5">
                <EditorialBarChart
                  title="Category Performance Chart Design"
                  subtitle={
                    isLayoutPreview
                      ? "Design-only category bar placeholder — not real sales"
                      : "Awaiting Phase 5 category revenue & margin breakdown"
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
                  footer={
                    isLayoutPreview ? (
                      <span className="font-mono text-[11px] text-text-plum">
                        Notice: Placeholder values only; 6 retail categories connect in
                        Phase 5.
                      </span>
                    ) : undefined
                  }
                />
              </div>
            </div>
          </section>

          {/* Business Insights Section (Design Preview) */}
          <section className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <SectionHeading>Business Insights Architecture</SectionHeading>
                <SupportingText>
                  Structured editorial insight cards designed for deterministic
                  evidence + Groq reasoning.
                </SupportingText>
              </div>
              <Badge variant="informational">Phase 5–6 Target Format</Badge>
            </div>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <InsightCard
                category="Revenue Leakage Slot"
                severity="high"
                title="Analytics not connected yet"
                summary="Discount abuse and margin erosion detectors will populate this card from Python calculations on sample_data/profitpilot_retail_business.csv."
                sourceLabel="Module: Revenue Intelligence (Phase 5)"
                action={
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => onNavigateModule("revenue")}
                  >
                    View Module Spec
                  </Button>
                }
              />
              <InsightCard
                category="Customer & Churn Slot"
                severity="medium"
                title="Analytics not connected yet"
                summary="RFM segmentation and churn risk flags across the 250 customers in the sample dataset will surface here once ML scoring is wired."
                sourceLabel="Module: Customer Intelligence (Phase 5)"
                action={
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => onNavigateModule("customers")}
                  >
                    View Module Spec
                  </Button>
                }
              />
              <InsightCard
                category="AI Copilot Brief Slot"
                severity="info"
                title="Groq reasoning not connected yet"
                summary="Tool-grounded narrative briefs via backend GroqClient will appear here with inline citations and one-click Action Centre conversion."
                sourceLabel="Module: AI Copilot (Phase 6)"
                action={
                  <Button
                    variant="outline"
                    size="sm"
                    leftIcon={<Sparkles className="h-3.5 w-3.5" />}
                    onClick={() => onNavigateModule("copilot")}
                  >
                    View Module Spec
                  </Button>
                }
              />
            </div>

            <Card className="flex flex-wrap items-center justify-between gap-3 bg-surface-secondary/50 px-5 py-3.5 text-xs text-text-secondary">
              <span className="inline-flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-text-signal" />
                Design system tokens, Recharts wrappers, and accessible primitives
                are available in the Design System Components tab.
              </span>
              <Button
                variant="secondary"
                size="sm"
                leftIcon={<Layers className="h-3.5 w-3.5" />}
                onClick={() => setActiveTab("design-system")}
              >
                Inspect Component Library
              </Button>
            </Card>
          </section>
        </div>
      )}
    </div>
  );
}
