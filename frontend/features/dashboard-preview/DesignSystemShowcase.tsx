"use client";

import { useState } from "react";
import {
  Download,
  Filter,
  Layers,
  Plus,
  RefreshCw,
  ShieldAlert,
  SlidersHorizontal,
  Trash2,
} from "lucide-react";

import {
  InsightSeverityBadge,
} from "@/components/bi/BusinessIntelligence";
import {
  EditorialComparisonChart,
  EditorialDonutChart,
  EditorialLineChart,
  EditorialPieChart,
} from "@/components/charts/EditorialCharts";
import {
  DataTable,
  MetricDisplay,
  Pagination,
  ProgressIndicator,
  TableToolbar,
  type DataTableColumn,
} from "@/components/data-display/DataDisplay";
import {
  ConfirmationDialog,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  SuccessNotification,
} from "@/components/feedback/Feedback";
import { Badge } from "@/components/ui/Badge";
import { Button, IconButton } from "@/components/ui/Button";
import { Card, FeatureCard, InfoCard } from "@/components/ui/Card";
import {
  Checkbox,
  DateRangeControl,
  SearchInput,
  Select,
  Textarea,
  TextInput,
} from "@/components/ui/Input";
import {
  CardHeading,
  OverlineLabel,
  SectionHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { colors } from "@/lib/design-tokens";
import type { DatasetValidationSummary } from "@/types/api";

interface TokenRow {
  token: string;
  role: string;
  hex: string;
}

const TOKEN_ROWS: TokenRow[] = [
  { token: "--color-canvas", role: "Primary Background (Warm Ivory)", hex: "#F4F0E8" },
  { token: "--color-ink", role: "Primary Text & Strong Rules (Charcoal)", hex: "#24251F" },
  { token: "--color-signal", role: "Primary Action Accent (Acid Lime)", hex: "#C6F36B" },
  { token: "--color-alert", role: "Secondary Accent / Alerts (Burnt Coral)", hex: "#E76B4A" },
  { token: "--color-accent", role: "Tertiary Accent / AI Briefs (Muted Plum)", hex: "#806B86" },
  { token: "--bg-elevated", role: "Elevated Card Surface", hex: "#FAF8F3" },
  { token: "--bg-secondary", role: "Secondary Panel Surface", hex: "#EAE4D8" },
  { token: "--text-secondary", role: "Supporting Editorial Copy", hex: "#4B4D44" },
];

const PAGE_SIZE = 5;

const PLACEHOLDER_SERIES = [
  { label: "Q1", seriesA: 38, seriesB: 32 },
  { label: "Q2", seriesA: 44, seriesB: 39 },
  { label: "Q3", seriesA: 41, seriesB: 43 },
  { label: "Q4", seriesA: 52, seriesB: 47 },
];

const PLACEHOLDER_RADIAL = [
  { name: "Segment A", value: 45, color: colors.chart.primary },
  { name: "Segment B", value: 30, color: colors.chart.secondary },
  { name: "Segment C", value: 25, color: colors.chart.tertiary },
];

export function DesignSystemShowcase({
  sampleSummary,
}: {
  sampleSummary: DatasetValidationSummary | null;
}) {
  const [searchTerm, setSearchTerm] = useState("");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");
  const [page, setPage] = useState(1);
  const [textVal, setTextVal] = useState("Retail FY2025 Baseline");
  const [selectVal, setSelectVal] = useState("monthly");
  const [startDate, setStartDate] = useState("2025-01-01");
  const [endDate, setEndDate] = useState("2025-12-31");
  const [checked, setChecked] = useState(true);
  const [notes, setNotes] = useState(
    "Preserve 'None' in marketing_campaign as a valid analytical category."
  );
  const [dialogOpen, setDialogOpen] = useState(false);
  const [dialogConfirmed, setDialogConfirmed] = useState(false);
  const [retryStatus, setRetryStatus] = useState<string | null>(null);

  const filteredTokens = TOKEN_ROWS.filter(
    (r) =>
      r.token.toLowerCase().includes(searchTerm.toLowerCase()) ||
      r.role.toLowerCase().includes(searchTerm.toLowerCase())
  ).sort((a, b) =>
    sortDir === "asc"
      ? a.token.localeCompare(b.token)
      : b.token.localeCompare(a.token)
  );

  const totalPages = Math.max(1, Math.ceil(filteredTokens.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pagedTokens = filteredTokens.slice(
    (safePage - 1) * PAGE_SIZE,
    safePage * PAGE_SIZE
  );

  const columns: DataTableColumn<TokenRow>[] = [
    {
      key: "token",
      header: "CSS Variable",
      sortable: true,
      numeric: true,
      render: (row) => row.token,
    },
    {
      key: "role",
      header: "Semantic Role",
      render: (row) => row.role,
    },
    {
      key: "hex",
      header: "Hex Value",
      align: "right",
      numeric: true,
      render: (row) => (
        <span className="inline-flex items-center gap-2">
          <span
            className="h-3 w-3 rounded-sm border border-ink/30"
            style={{ backgroundColor: row.hex }}
          />
          {row.hex}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-8">
      {/* 1. Buttons & Badges */}
      <section className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card className="p-5 space-y-4">
          <div>
            <OverlineLabel>6A. Interactive Controls</OverlineLabel>
            <CardHeading className="mt-0.5">Buttons &amp; States</CardHeading>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button variant="primary" leftIcon={<Plus className="h-4 w-4" />}>
              Primary
            </Button>
            <Button variant="secondary">Secondary</Button>
            <Button variant="outline" leftIcon={<Download className="h-4 w-4" />}>
              Outline
            </Button>
            <Button variant="ghost">Ghost</Button>
            <Button
              variant="danger"
              leftIcon={<Trash2 className="h-4 w-4" />}
              onClick={() => setDialogOpen(true)}
            >
              Danger Dialog
            </Button>
          </div>
          <div className="flex flex-wrap items-center gap-2.5 border-t border-border-subtle pt-3">
            <Button variant="primary" size="sm" loading>
              Loading
            </Button>
            <Button variant="outline" size="sm" disabled>
              Disabled
            </Button>
            <IconButton
              aria-label="Filter controls"
              icon={<Filter className="h-4 w-4" />}
            />
            <IconButton
              aria-label="Refresh view"
              variant="secondary"
              icon={<RefreshCw className="h-4 w-4" />}
            />
            <IconButton
              aria-label="Adjust sliders"
              variant="ghost"
              icon={<SlidersHorizontal className="h-4 w-4" />}
            />
          </div>
        </Card>

        <Card className="p-5 space-y-4">
          <div>
            <OverlineLabel>6C &amp; 6H. Status Semantics</OverlineLabel>
            <CardHeading className="mt-0.5">Badges &amp; Severity</CardHeading>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="success" dot>
              Success
            </Badge>
            <Badge variant="warning" dot>
              Warning
            </Badge>
            <Badge variant="critical" dot>
              Critical
            </Badge>
            <Badge variant="informational" dot>
              Informational
            </Badge>
            <Badge variant="neutral">Neutral</Badge>
          </div>
          <div className="flex flex-wrap items-center gap-2 border-t border-border-subtle pt-3">
            <InsightSeverityBadge severity="high" />
            <InsightSeverityBadge severity="medium" />
            <InsightSeverityBadge severity="low" />
            <InsightSeverityBadge severity="info" />
          </div>
          <div className="grid grid-cols-2 gap-3 pt-1">
            <MetricDisplay
              label="Sample Rows"
              value={
                sampleSummary?.available
                  ? sampleSummary.row_count.toLocaleString()
                  : "1,500"
              }
              unit="rows"
            />
            <MetricDisplay
              label="Schema Columns"
              value={
                sampleSummary?.available
                  ? String(sampleSummary.column_count)
                  : "29"
              }
              unit="fields"
            />
          </div>
        </Card>
      </section>

      {/* 2. Form Inputs */}
      <section className="rounded-md border border-border-default bg-surface-elevated p-5 space-y-4">
        <div>
          <OverlineLabel>6D. Form Controls</OverlineLabel>
          <SectionHeading className="mt-0.5">Inputs &amp; Validation</SectionHeading>
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <TextInput
            label="Workspace Label"
            value={textVal}
            onChange={(e) => setTextVal(e.target.value)}
            helperText="Stored locally in workspace metadata"
          />
          <Select
            label="Reporting Granularity"
            value={selectVal}
            onChange={(e) => setSelectVal(e.target.value)}
            options={[
              { value: "daily", label: "Daily" },
              { value: "weekly", label: "Weekly" },
              { value: "monthly", label: "Monthly" },
            ]}
          />
          <DateRangeControl
            label="Analysis Window"
            startDate={startDate}
            endDate={endDate}
            onStartDateChange={setStartDate}
            onEndDateChange={setEndDate}
          />
        </div>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <SearchInput
            label="Search Filter Input"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            onClear={() => setSearchTerm("")}
            placeholder="Filter token table below..."
          />
          <Textarea
            label="Analytical Assumption Note"
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
        </div>
        <Checkbox
          label="Preserve literal 'None' in marketing_campaign"
          description="Ensures non-campaign retail orders are never dropped as missing values."
          checked={checked}
          onChange={(e) => setChecked(e.target.checked)}
        />
      </section>

      {/* 3. Data Table + Toolbar + Pagination + Cards */}
      <section className="space-y-4">
        <div>
          <OverlineLabel>6F. Data Display</OverlineLabel>
          <SectionHeading className="mt-0.5">
            Design Token Registry Table
          </SectionHeading>
        </div>

        <TableToolbar
          searchValue={searchTerm}
          onSearchChange={(val) => {
            setSearchTerm(val);
            setPage(1);
          }}
          searchPlaceholder="Filter design tokens..."
          summaryText={`Showing ${pagedTokens.length} of ${filteredTokens.length} tokens`}
        />

        <DataTable
          columns={columns}
          rows={pagedTokens}
          rowKey={(r) => r.token}
          sortKey="token"
          sortDirection={sortDir}
          onSort={() => setSortDir((d) => (d === "asc" ? "desc" : "asc"))}
        />

        <Pagination page={safePage} totalPages={totalPages} onPageChange={setPage} />

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <InfoCard
            eyebrow="6B. Information Card"
            title="Editorial Industrial Hierarchy"
            description="Thin 1px borders, warm ivory surfaces, charcoal typography, and restrained shadows keep focus on analytical clarity."
            icon={<Layers className="h-4 w-4" />}
            meta={
              <ProgressIndicator
                label="Phase 2 Component Coverage"
                value={100}
                tone="ink"
              />
            }
          />
          <FeatureCard
            title="Deterministic Python Calculation Gate"
            description="Every financial KPI and ML forecast runs in Python/Scikit-learn; Groq only explains verified outputs."
            phaseLabel="Architecture Rule"
            status="active"
            icon={<ShieldAlert className="h-4 w-4" />}
          />
        </div>
      </section>

      {/* 4. Recharts Wrapper Suite (Placeholder-Marked) */}
      <section className="space-y-3">
        <div>
          <OverlineLabel>7. Chart Design Foundation</OverlineLabel>
          <SectionHeading className="mt-0.5">
            Recharts Wrapper Gallery (Design Placeholders)
          </SectionHeading>
          <SupportingText>
            All charts below render clearly labeled design-only placeholder values
            to verify Line, Comparison, Pie, and Donut wrapper styling.
          </SupportingText>
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2 [&>*]:min-w-0">
          <EditorialLineChart
            title="EditorialLineChart Wrapper"
            subtitle="Design-only placeholder curve"
            data={PLACEHOLDER_SERIES}
            xKey="label"
            designPreviewOnly
            series={[
              { dataKey: "seriesA", label: "Index A", color: colors.chart.primary },
              {
                dataKey: "seriesB",
                label: "Index B",
                color: colors.chart.secondary,
                dashed: true,
              },
            ]}
          />
          <EditorialComparisonChart
            title="EditorialComparisonChart Wrapper"
            subtitle="Bar + Line composed placeholder"
            data={PLACEHOLDER_SERIES}
            xKey="label"
            designPreviewOnly
            barSeries={{
              dataKey: "seriesA",
              label: "Bar Index",
              color: colors.chart.tertiary,
            }}
            lineSeries={{
              dataKey: "seriesB",
              label: "Line Index",
              color: colors.chart.quaternary,
            }}
          />
          <EditorialPieChart
            title="EditorialPieChart Wrapper"
            subtitle="Part-to-whole placeholder"
            data={PLACEHOLDER_RADIAL}
            designPreviewOnly
          />
          <EditorialDonutChart
            title="EditorialDonutChart Wrapper"
            subtitle="Ring breakdown placeholder"
            data={PLACEHOLDER_RADIAL}
            designPreviewOnly
          />
        </div>
      </section>

      {/* 5. Feedback States */}
      <section className="space-y-3">
        <OverlineLabel>6G. Feedback States</OverlineLabel>
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Card className="p-4">
            <p className="mb-2 font-mono text-[11px] uppercase text-text-secondary">
              Loading Skeleton
            </p>
            <LoadingSkeleton lines={4} />
          </Card>
          <EmptyState
            title="Empty State Pattern"
            description="Displayed when a filtered view or unconfigured chart has no records."
          />
          <div className="space-y-3">
            <ErrorState
              title="Error State Pattern"
              message="Actionable recovery guidance with interactive retry trigger."
              onRetry={() =>
                setRetryStatus(
                  `Retry handler executed at ${new Date().toLocaleTimeString()}`
                )
              }
            />
            {retryStatus && (
              <SuccessNotification
                title="Retry action verified"
                message={retryStatus}
                onDismiss={() => setRetryStatus(null)}
              />
            )}
            {dialogConfirmed && (
              <SuccessNotification
                title="Confirmation dialog tested"
                message="Accessible modal confirm handler executed cleanly."
                onDismiss={() => setDialogConfirmed(false)}
              />
            )}
          </div>
        </div>
      </section>

      <ConfirmationDialog
        open={dialogOpen}
        title="Confirm destructive test action?"
        description="This confirmation dialog demonstrates focus safety, Escape-key dismissal, and Editorial Industrial modal styling. No data is deleted."
        confirmLabel="Confirm Action"
        destructive
        onConfirm={() => {
          setDialogOpen(false);
          setDialogConfirmed(true);
        }}
        onCancel={() => setDialogOpen(false)}
      />
    </div>
  );
}
