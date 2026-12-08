"use client";

import { ArrowLeft, Database, Layers } from "lucide-react";

import {
  DataQualityIndicator,
  DatasetStatusIndicator,
} from "@/components/bi/BusinessIntelligence";
import {
  DataTable,
  MetricDisplay,
  type DataTableColumn,
} from "@/components/data-display/DataDisplay";
import { EmptyState, ErrorState, SuccessNotification } from "@/components/feedback/Feedback";
import { NAV_ITEMS, type ModuleId } from "@/components/shell/navConfig";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, InfoCard } from "@/components/ui/Card";
import {
  OverlineLabel,
  PageHeading,
  SectionHeading,
  SupportingText,
} from "@/components/ui/Typography";
import type { SystemStatusState } from "@/hooks/useSystemStatus";

type PreviewRow = Record<string, string | number | null>;

export function ModulePreviewPanel({
  moduleId,
  status,
  onBackToDashboard,
}: {
  moduleId: ModuleId;
  status: SystemStatusState;
  onBackToDashboard: () => void;
}) {
  const item = NAV_ITEMS.find((n) => n.id === moduleId) ?? NAV_ITEMS[0];
  const Icon = item.icon;

  if (moduleId === "data-centre") {
    const {
      loading,
      registering,
      backendReachable,
      error,
      actionMessage,
      sampleSummary,
      preview,
      refresh,
      registerSampleDataset,
    } = status;

    const previewColumns: DataTableColumn<PreviewRow>[] = [
      {
        key: "order_id",
        header: "Order ID",
        numeric: true,
        render: (r) => String(r.order_id ?? ""),
      },
      {
        key: "order_date",
        header: "Order Date",
        numeric: true,
        render: (r) => String(r.order_date ?? ""),
      },
      {
        key: "product_name",
        header: "Product",
        render: (r) => String(r.product_name ?? ""),
      },
      {
        key: "category",
        header: "Category",
        render: (r) => String(r.category ?? ""),
      },
      {
        key: "sales_channel",
        header: "Channel",
        render: (r) => String(r.sales_channel ?? ""),
      },
      {
        key: "marketing_campaign",
        header: "Campaign",
        render: (r) =>
          r.marketing_campaign === null ? "—" : String(r.marketing_campaign),
      },
      {
        key: "revenue_inr",
        header: "Revenue (INR)",
        align: "right",
        numeric: true,
        render: (r) =>
          r.revenue_inr !== null && r.revenue_inr !== undefined
            ? `₹${Number(r.revenue_inr).toLocaleString("en-IN")}`
            : "—",
      },
    ];

    return (
      <div className="space-y-6">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <OverlineLabel>Phase 1 Live Integration</OverlineLabel>
            <PageHeading className="mt-1">Data Centre</PageHeading>
            <SupportingText className="mt-1">
              Connected to FastAPI sample dataset validation, SQLite registration,
              and bounded CSV preview endpoints.
            </SupportingText>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button
              variant="outline"
              size="sm"
              loading={loading}
              onClick={() => void refresh()}
            >
              Refresh Status
            </Button>
            <Button
              variant="primary"
              size="sm"
              loading={registering}
              disabled={!backendReachable || !sampleSummary?.available}
              leftIcon={<Database className="h-4 w-4" />}
              onClick={() => void registerSampleDataset()}
            >
              {sampleSummary?.registered_in_db
                ? "Registered in SQLite"
                : "Register Sample Dataset"}
            </Button>
          </div>
        </div>

        {error && (
          <ErrorState
            title="Backend unavailable"
            message={error}
            onRetry={() => void refresh()}
          />
        )}

        {actionMessage && (
          <SuccessNotification title="Database registration" message={actionMessage} />
        )}

        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Card className="p-5 lg:col-span-2 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <SectionHeading>Dataset Identity</SectionHeading>
              <DatasetStatusIndicator
                backendReachable={backendReachable}
                available={Boolean(sampleSummary?.available)}
                registeredInDb={Boolean(sampleSummary?.registered_in_db)}
                filename={sampleSummary?.original_filename}
                rowCount={sampleSummary?.row_count}
              />
            </div>
            {sampleSummary?.available && (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <MetricDisplay
                  label="Rows × Columns"
                  value={`${sampleSummary.row_count.toLocaleString()} × ${sampleSummary.column_count}`}
                />
                <MetricDisplay
                  label="Date Range"
                  value={`${sampleSummary.date_range.start} → ${sampleSummary.date_range.end}`}
                />
                <MetricDisplay
                  label='Campaign "None"'
                  value={`${sampleSummary.marketing_campaign_values.None ?? 0} rows`}
                />
              </div>
            )}
          </Card>
          <DataQualityIndicator summary={sampleSummary} />
        </div>

        <section className="space-y-3">
          <SectionHeading>Bounded CSV Preview (First 5 Rows)</SectionHeading>
          {preview && preview.records.length > 0 ? (
            <DataTable
              columns={previewColumns}
              rows={preview.records}
              rowKey={(r, idx) => `${String(r.order_id ?? idx)}`}
            />
          ) : (
            <EmptyState
              title="Preview unavailable"
              description="Start the FastAPI backend to inspect bounded sample rows."
            />
          )}
        </section>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <OverlineLabel>{item.group}</OverlineLabel>
            <Badge variant="informational">{item.phase}</Badge>
          </div>
          <PageHeading className="mt-1">{item.label}</PageHeading>
        </div>
        <Button
          variant="outline"
          size="sm"
          leftIcon={<ArrowLeft className="h-4 w-4" />}
          onClick={onBackToDashboard}
        >
          Back to Main Dashboard
        </Button>
      </div>

      <InfoCard
        eyebrow="Phase 2 Navigation Shell Placeholder"
        title={`${item.label} — Scheduled for ${item.phase}`}
        description={item.description}
        icon={<Icon className="h-4 w-4" />}
        meta={
          <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-text-secondary">
            <span>
              Analytics not connected yet. Full module pages are intentionally
              deferred beyond Phase 2.
            </span>
            <Badge variant="neutral">No Fake Metrics</Badge>
          </div>
        }
      />

      <EmptyState
        title={`${item.label} workspace not enabled yet`}
        description="Use Main Dashboard for the complete Phase 2 design system preview or Data Centre for live Phase 1 dataset validation."
        icon={<Layers className="h-5 w-5" />}
        action={
          <Button variant="primary" size="sm" onClick={onBackToDashboard}>
            Return to Dashboard Preview
          </Button>
        }
      />
    </div>
  );
}
