"use client";

import { useRef, useState, type ChangeEvent, type DragEvent } from "react";
import {
  CheckCircle2,
  Database,
  FileSpreadsheet,
  RefreshCw,
  Upload,
} from "lucide-react";

import {
  DataQualityIndicator,
  DatasetStatusIndicator,
} from "@/components/bi/BusinessIntelligence";
import {
  DataTable,
  MetricDisplay,
  Pagination,
  TableToolbar,
  type DataTableColumn,
} from "@/components/data-display/DataDisplay";
import {
  EmptyState,
  ErrorState,
  SuccessNotification,
} from "@/components/feedback/Feedback";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, InfoCard } from "@/components/ui/Card";
import {
  CardHeading,
  OverlineLabel,
  PageHeading,
  SectionHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { useSystemStatus } from "@/hooks/useSystemStatus";

type PreviewRow = Record<string, string | number | null>;

const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
const PREVIEW_PAGE_SIZE = 10;

export function DataManagementView() {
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
    loadPreviewPage,
  } = useSystemStatus();

  const [previewPage, setPreviewPage] = useState(1);
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedFile, setSelectedFile] = useState<{
    name: string;
    sizeBytes: number;
  } | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const totalPreviewPages = preview
    ? Math.max(1, Math.ceil(preview.total_rows / PREVIEW_PAGE_SIZE))
    : 1;

  const handlePreviewPageChange = (nextPage: number) => {
    setPreviewPage(nextPage);
    void loadPreviewPage(PREVIEW_PAGE_SIZE, (nextPage - 1) * PREVIEW_PAGE_SIZE);
  };

  const validateSelectedFile = (file: File | undefined) => {
    setFileError(null);
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setSelectedFile(null);
      setFileError("Only .csv files are accepted in this intake check.");
      return;
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setSelectedFile(null);
      setFileError("Selected file exceeds the 50 MB workspace limit.");
      return;
    }
    setSelectedFile({ name: file.name, sizeBytes: file.size });
  };

  const handleFileInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    validateSelectedFile(e.target.files?.[0]);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    validateSelectedFile(e.dataTransfer.files?.[0]);
  };

  const filteredPreviewRows = (preview?.records ?? []).filter((row) => {
    if (!searchTerm.trim()) return true;
    const q = searchTerm.toLowerCase();
    return Object.values(row).some((val) =>
      String(val ?? "")
        .toLowerCase()
        .includes(q)
    );
  });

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
      key: "city",
      header: "City",
      render: (r) =>
        r.city === null || r.city === "" ? (
          <Badge variant="warning">Missing</Badge>
        ) : (
          String(r.city)
        ),
    },
    {
      key: "marketing_campaign",
      header: "Campaign",
      render: (r) =>
        r.marketing_campaign === null || r.marketing_campaign === "" ? (
          <Badge variant="warning">Missing</Badge>
        ) : (
          String(r.marketing_campaign)
        ),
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
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Phase 1 Live Backend + Phase 4 Intake Prep</OverlineLabel>
            <Badge variant="informational">Synthetic Sample Data</Badge>
          </div>
          <PageHeading className="mt-1">Data Management</PageHeading>
          <SupportingText className="mt-1">
            Inspect the synthetic Indian retail demonstration dataset, verify
            missing values without zero-imputation, and preview bounded records.
          </SupportingText>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            variant="outline"
            size="sm"
            loading={loading}
            leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
            onClick={() => void refresh()}
          >
            Refresh Validation
          </Button>
          <Button
            variant="primary"
            size="sm"
            loading={registering}
            disabled={!backendReachable || !sampleSummary?.available}
            leftIcon={<Database className="h-3.5 w-3.5" />}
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
        <SuccessNotification
          title="Database registration"
          message={actionMessage}
        />
      )}

      {/* Sample Dataset Summary & Quality */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="p-5 lg:col-span-2 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
            <div>
              <OverlineLabel>Synthetic Demonstration Dataset</OverlineLabel>
              <CardHeading className="mt-0.5">
                {sampleSummary?.dataset_name ||
                  "ProfitPilot Retail Business Sample (INR)"}
              </CardHeading>
            </div>
            <DatasetStatusIndicator
              backendReachable={backendReachable}
              available={Boolean(sampleSummary?.available)}
              registeredInDb={Boolean(sampleSummary?.registered_in_db)}
              filename={sampleSummary?.original_filename}
              rowCount={sampleSummary?.row_count}
            />
          </div>

          {sampleSummary?.available ? (
            <>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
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
                  hint="Preserved as valid category"
                />
              </div>

              <div className="rounded-md border border-border-subtle bg-canvas p-3.5">
                <p className="font-mono text-[11px] font-semibold uppercase tracking-wider text-text-secondary">
                  Missing Values Reported (Never Coerced to Zero)
                </p>
                <div className="mt-2.5 flex flex-wrap gap-2">
                  {Object.entries(
                    sampleSummary.missing_values.columns_with_missing
                  ).map(([col, count]) => (
                    <Badge key={col} variant="warning">
                      {col}: {count} blank
                    </Badge>
                  ))}
                </div>
              </div>
            </>
          ) : (
            <EmptyState
              title="Sample dataset summary unavailable"
              description="Start the FastAPI backend to inspect sample_data/profitpilot_retail_business.csv."
            />
          )}
        </Card>

        <DataQualityIndicator summary={sampleSummary} />
      </div>

      {/* Safe CSV Upload Intake UI (Backend Upload Deferred to Phase 4) */}
      <Card className="p-5 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <OverlineLabel>Custom Dataset Intake (Phase 4 Backend Pending)</OverlineLabel>
            <CardHeading className="mt-0.5">Upload CSV File</CardHeading>
            <SupportingText className="mt-1">
              Validates `.csv` extension and 50 MB size limit locally. Multipart
              ingestion and schema mapping persist in Phase 4.
            </SupportingText>
          </div>
          <Badge variant="neutral">Read-Only Intake Preview</Badge>
        </div>

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          className={`flex flex-col items-center justify-center rounded-md border border-dashed px-6 py-8 text-center transition-colors ${
            isDragging
              ? "border-ink bg-signal/20"
              : "border-border-default bg-canvas"
          }`}
        >
          <FileSpreadsheet className="h-7 w-7 text-text-secondary" />
          <p className="mt-2.5 font-heading text-sm font-semibold text-ink">
            Select or drop a CSV file to inspect local eligibility
          </p>
          <p className="mt-1 text-xs text-text-secondary">
            Accepted format: `.csv` up to 50 MB. Files are never executed or
            transmitted in Phase 3.
          </p>
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,text/csv"
            onChange={handleFileInputChange}
            className="sr-only"
            aria-label="Choose CSV file"
          />
          <div className="mt-4 flex flex-wrap justify-center gap-2.5">
            <Button
              variant="outline"
              size="sm"
              leftIcon={<Upload className="h-3.5 w-3.5" />}
              onClick={() => fileInputRef.current?.click()}
            >
              Choose CSV File
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled
              title="Backend CSV ingestion endpoint connects in Phase 4"
            >
              Upload to Backend (Phase 4)
            </Button>
          </div>
        </div>

        {fileError && <ErrorState title="Invalid file" message={fileError} />}

        {selectedFile && (
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border-default bg-surface-secondary px-4 py-3 text-xs">
            <span className="inline-flex items-center gap-2 font-mono text-ink">
              <CheckCircle2 className="h-4 w-4 text-text-signal" />
              {selectedFile.name} (
              {(selectedFile.sizeBytes / 1024).toFixed(1)} KB)
            </span>
            <Badge variant="informational">
              Ready for Phase 4 Ingestion Endpoint
            </Badge>
          </div>
        )}
      </Card>

      {/* Bounded Sample CSV Preview */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <SectionHeading>Bounded Sample CSV Preview</SectionHeading>
            <SupportingText>
              Displays {PREVIEW_PAGE_SIZE} records per page from the synthetic
              demonstration file without loading the full CSV into a single response.
            </SupportingText>
          </div>
        </div>

        <TableToolbar
          searchValue={searchTerm}
          onSearchChange={setSearchTerm}
          searchPlaceholder="Filter current preview slice..."
          summaryText={
            preview
              ? `Showing ${filteredPreviewRows.length} of ${preview.returned_rows} slice rows (${preview.total_rows.toLocaleString()} total)`
              : "Awaiting backend preview"
          }
          actions={
            <Button
              variant="outline"
              size="sm"
              onClick={() =>
                void loadPreviewPage(
                  PREVIEW_PAGE_SIZE,
                  (previewPage - 1) * PREVIEW_PAGE_SIZE
                )
              }
            >
              Refresh Slice
            </Button>
          }
        />

        {preview && preview.records.length > 0 ? (
          <>
            <DataTable
              columns={previewColumns}
              rows={filteredPreviewRows}
              rowKey={(r, idx) => `${String(r.order_id ?? idx)}`}
            />
            <Pagination
              page={previewPage}
              totalPages={totalPreviewPages}
              onPageChange={handlePreviewPageChange}
            />
          </>
        ) : (
          <EmptyState
            title="Sample preview unavailable"
            description="Start the FastAPI backend to browse bounded pages of sample_data/profitpilot_retail_business.csv."
          />
        )}
      </section>

      <InfoCard
        eyebrow="Data Integrity Guarantee"
        title="Source CSV Remains Read-Only"
        description="ProfitPilot AI never modifies sample_data/profitpilot_retail_business.csv or silently fills missing cells with zero."
      />
    </div>
  );
}
