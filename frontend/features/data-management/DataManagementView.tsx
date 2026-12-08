"use client";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ChangeEvent,
  type DragEvent,
} from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Database,
  FileSpreadsheet,
  Power,
  RefreshCw,
  ShieldCheck,
  Trash2,
  Upload,
} from "lucide-react";

import { DatasetStatusIndicator } from "@/components/bi/BusinessIntelligence";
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
import { Tabs } from "@/components/navigation/Navigation";
import { Badge, type BadgeVariant } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Checkbox, TextInput } from "@/components/ui/Input";
import {
  CardHeading,
  OverlineLabel,
  PageHeading,
  SectionHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { useSystemStatus } from "@/hooks/useSystemStatus";
import { apiClient, ApiClientError } from "@/lib/api";
import type {
  ColumnProfile,
  Dataset,
  DatasetPreview,
  DatasetProfile,
  DatasetValidationReport,
} from "@/types/api";

type PreviewRow = Record<string, string | number | null>;

const MAX_UPLOAD_BYTES = 25 * 1024 * 1024;
const PREVIEW_PAGE_SIZE = 10;
const DATASET_LIST_PAGE_SIZE = 10;

function validationBadgeVariant(status: string): BadgeVariant {
  if (status === "passed") return "success";
  if (status === "passed_with_warnings") return "warning";
  if (status === "failed") return "critical";
  return "neutral";
}

export function DataManagementView() {
  const {
    loading: systemLoading,
    registering,
    backendReachable,
    error: systemError,
    activeDataset,
    sampleSummary,
    refresh: refreshSystemStatus,
    registerSampleDataset,
  } = useSystemStatus();

  // Registered datasets list
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [listPage, setListPage] = useState(1);
  const [listTotalPages, setListTotalPages] = useState(1);
  const [listTotal, setListTotal] = useState(0);
  const [listLoading, setListLoading] = useState(false);

  // Selected dataset detail inspection (preview, profile, validation)
  const [selectedDatasetId, setSelectedDatasetId] = useState<number | null>(null);
  const [inspectTab, setInspectTab] = useState<"preview" | "profile" | "quality">(
    "preview"
  );
  const [previewData, setPreviewData] = useState<DatasetPreview | null>(null);
  const [previewPage, setPreviewPage] = useState(1);
  const [previewSearch, setPreviewSearch] = useState("");
  const [profileData, setProfileData] = useState<DatasetProfile | null>(null);
  const [validationReport, setValidationReport] =
    useState<DatasetValidationReport | null>(null);
  const [inspectLoading, setInspectLoading] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);

  // Upload state
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [customDatasetName, setCustomDatasetName] = useState("");
  const [activateOnUpload, setActivateOnUpload] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Feedback & confirmation dialogs
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const [feedbackSuccess, setFeedbackSuccess] = useState<string | null>(null);
  const [confirmActivateTarget, setConfirmActivateTarget] =
    useState<Dataset | null>(null);
  const [confirmDeleteTarget, setConfirmDeleteTarget] =
    useState<Dataset | null>(null);
  const [mutating, setMutating] = useState(false);

  const loadDatasetList = useCallback(
    async (page = 1, preferredSelectId?: number) => {
      setListLoading(true);
      try {
        const res = await apiClient.listDatasets(page, DATASET_LIST_PAGE_SIZE);
        setDatasets(res.items);
        setListPage(res.page);
        setListTotalPages(res.total_pages);
        setListTotal(res.total);

        if (preferredSelectId) {
          setSelectedDatasetId(preferredSelectId);
        } else if (res.items.length > 0) {
          setSelectedDatasetId((prev) => {
            if (prev && res.items.some((item) => item.id === prev)) return prev;
            const activeItem = res.items.find((item) => item.is_active);
            return activeItem ? activeItem.id : res.items[0].id;
          });
        } else {
          setSelectedDatasetId(null);
        }
      } catch (err) {
        if (err instanceof ApiClientError) {
          setFeedbackError(err.message);
        }
      } finally {
        setListLoading(false);
      }
    },
    []
  );

  const loadSelectedDetails = useCallback(
    async (datasetId: number, page = 1) => {
      setInspectLoading(true);
      setPreviewData(null);
      setProfileData(null);
      setValidationReport(null);
      try {
        const [prevRes, profRes, valRes] = await Promise.allSettled([
          apiClient.getDatasetPreview(datasetId, page, PREVIEW_PAGE_SIZE),
          apiClient.getDatasetProfile(datasetId),
          apiClient.validateDataset(datasetId),
        ]);

        if (prevRes.status === "fulfilled") {
          setPreviewData(prevRes.value);
          setPreviewPage(prevRes.value.page);
        }
        if (profRes.status === "fulfilled") {
          setProfileData(profRes.value);
        }
        if (valRes.status === "fulfilled") {
          setValidationReport(valRes.value);
        }

        const firstFailure = [prevRes, profRes, valRes].find(
          (r) => r.status === "rejected"
        );
        if (firstFailure && firstFailure.status === "rejected") {
          const reason = firstFailure.reason;
          setFeedbackError(
            reason instanceof ApiClientError
              ? reason.message
              : "Failed to inspect selected dataset."
          );
        }
      } finally {
        setInspectLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (backendReachable) {
      void loadDatasetList(1);
    }
  }, [backendReachable, loadDatasetList]);

  useEffect(() => {
    if (selectedDatasetId !== null && backendReachable) {
      void loadSelectedDetails(selectedDatasetId, 1);
    } else {
      setPreviewData(null);
      setProfileData(null);
      setValidationReport(null);
    }
  }, [selectedDatasetId, backendReachable, loadSelectedDetails]);

  const validateClientFile = (file: File | undefined) => {
    setFeedbackError(null);
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setSelectedFile(null);
      setFeedbackError("Only .csv files are accepted.");
      return;
    }
    if (file.size === 0) {
      setSelectedFile(null);
      setFeedbackError("Selected CSV file is empty.");
      return;
    }
    if (file.size > MAX_UPLOAD_BYTES) {
      setSelectedFile(null);
      setFeedbackError("Selected file exceeds the 25 MB workspace upload limit.");
      return;
    }
    setSelectedFile(file);
    if (!customDatasetName.trim()) {
      setCustomDatasetName(file.name.replace(/\.csv$/i, ""));
    }
  };

  const handleFileInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    validateClientFile(e.target.files?.[0]);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    validateClientFile(e.dataTransfer.files?.[0]);
  };

  const handleUploadSubmit = async () => {
    if (!selectedFile) return;
    setUploading(true);
    setUploadProgress(0);
    setFeedbackError(null);
    setFeedbackSuccess(null);

    try {
      const res = await apiClient.uploadDataset(
        selectedFile,
        {
          datasetName: customDatasetName,
          activate: activateOnUpload,
        },
        (pct) => setUploadProgress(pct)
      );
      setFeedbackSuccess(res.message);
      setSelectedFile(null);
      setCustomDatasetName("");
      if (fileInputRef.current) fileInputRef.current.value = "";
      await refreshSystemStatus();
      await loadDatasetList(1, res.dataset_id);
      setValidationReport(res.validation_report);
    } catch (err) {
      setFeedbackError(
        err instanceof ApiClientError ? err.message : "Failed to upload CSV file."
      );
    } finally {
      setUploading(false);
      setUploadProgress(null);
    }
  };

  const handleLoadSampleDataset = async () => {
    setFeedbackError(null);
    setFeedbackSuccess(null);
    const res = await registerSampleDataset();
    if (res) {
      setFeedbackSuccess(res.message);
      await loadDatasetList(1, res.dataset.id);
    }
  };

  const handleConfirmActivate = async () => {
    if (!confirmActivateTarget) return;
    setMutating(true);
    setFeedbackError(null);
    setFeedbackSuccess(null);
    try {
      const res = await apiClient.activateDataset(confirmActivateTarget.id);
      setConfirmActivateTarget(null);
      setFeedbackSuccess(res.message);
      await refreshSystemStatus();
      await loadDatasetList(listPage, res.active_dataset.id);
    } catch (err) {
      setConfirmActivateTarget(null);
      setFeedbackError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to activate dataset."
      );
    } finally {
      setMutating(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!confirmDeleteTarget) return;
    const deletedId = confirmDeleteTarget.id;
    setMutating(true);
    setFeedbackError(null);
    setFeedbackSuccess(null);
    try {
      const res = await apiClient.deleteDataset(deletedId);
      setConfirmDeleteTarget(null);
      setFeedbackSuccess(res.message);
      if (selectedDatasetId === deletedId) {
        setSelectedDatasetId(null);
      }
      await refreshSystemStatus();
      await loadDatasetList(1);
    } catch (err) {
      setConfirmDeleteTarget(null);
      setFeedbackError(
        err instanceof ApiClientError ? err.message : "Failed to delete dataset."
      );
    } finally {
      setMutating(false);
    }
  };

  const handlePreviewPageChange = async (nextPage: number) => {
    if (selectedDatasetId === null) return;
    setPreviewLoading(true);
    try {
      const prev = await apiClient.getDatasetPreview(
        selectedDatasetId,
        nextPage,
        PREVIEW_PAGE_SIZE
      );
      setPreviewData(prev);
      setPreviewPage(prev.page);
    } catch (err) {
      setFeedbackError(
        err instanceof ApiClientError
          ? err.message
          : "Failed to load preview page."
      );
    } finally {
      setPreviewLoading(false);
    }
  };

  const selectedDataset =
    datasets.find((d) => d.id === selectedDatasetId) ?? null;

  const filteredPreviewRows = (previewData?.records ?? []).filter((row) => {
    if (!previewSearch.trim()) return true;
    const q = previewSearch.toLowerCase();
    return Object.values(row).some((val) =>
      String(val ?? "")
        .toLowerCase()
        .includes(q)
    );
  });

  const datasetColumns: DataTableColumn<Dataset>[] = [
    {
      key: "name",
      header: "Dataset Name",
      render: (row) => (
        <button
          type="button"
          onClick={() => setSelectedDatasetId(row.id)}
          className="text-left font-heading font-semibold text-ink underline-offset-4 hover:underline"
        >
          {row.dataset_name}
          {row.is_sample_dataset && (
            <span className="ml-2 font-mono text-[10px] font-normal text-text-plum">
              (Synthetic Sample)
            </span>
          )}
        </button>
      ),
    },
    {
      key: "rows",
      header: "Records",
      numeric: true,
      render: (row) =>
        `${row.row_count.toLocaleString()} × ${row.column_count}`,
    },
    {
      key: "uploaded",
      header: "Upload Date",
      numeric: true,
      render: (row) =>
        new Date(row.upload_timestamp).toLocaleDateString(undefined, {
          year: "numeric",
          month: "short",
          day: "numeric",
        }),
    },
    {
      key: "validation",
      header: "Validation",
      render: (row) => (
        <Badge variant={validationBadgeVariant(row.validation_status)} dot>
          {row.validation_status.replaceAll("_", " ")}
        </Badge>
      ),
    },
    {
      key: "active",
      header: "Active",
      render: (row) =>
        row.is_active ? (
          <Badge variant="success" dot>
            Active
          </Badge>
        ) : (
          <span className="font-mono text-xs text-text-muted">Inactive</span>
        ),
    },
    {
      key: "actions",
      header: "Actions",
      align: "right",
      render: (row) => (
        <div className="inline-flex flex-wrap items-center justify-end gap-1.5">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setSelectedDatasetId(row.id)}
          >
            Inspect
          </Button>
          {!row.is_active && (
            <Button
              variant="primary"
              size="sm"
              disabled={row.validation_status === "failed"}
              title={
                row.validation_status === "failed"
                  ? "Cannot activate a dataset that failed validation"
                  : undefined
              }
              leftIcon={<Power className="h-3 w-3" />}
              onClick={() => setConfirmActivateTarget(row)}
            >
              Activate
            </Button>
          )}
          <Button
            variant="danger"
            size="sm"
            aria-label={`Delete ${row.dataset_name}`}
            leftIcon={<Trash2 className="h-3 w-3" />}
            onClick={() => setConfirmDeleteTarget(row)}
          >
            Delete
          </Button>
        </div>
      ),
    },
  ];

  const previewColumns: DataTableColumn<PreviewRow>[] = (
    previewData?.columns ?? []
  ).map((col) => ({
    key: col,
    header: col,
    render: (row) => {
      const val = row[col];
      if (val === null || val === undefined || val === "") {
        return <Badge variant="warning">Missing</Badge>;
      }
      return String(val);
    },
  }));

  const profileColumns: DataTableColumn<ColumnProfile>[] = [
    {
      key: "column_name",
      header: "Column",
      numeric: true,
      render: (c) => c.column_name,
    },
    {
      key: "inferred_type",
      header: "Inferred Type",
      render: (c) => <Badge variant="neutral">{c.inferred_type}</Badge>,
    },
    {
      key: "non_null",
      header: "Non-Null",
      align: "right",
      numeric: true,
      render: (c) => c.non_null_count.toLocaleString(),
    },
    {
      key: "missing",
      header: "Missing",
      align: "right",
      numeric: true,
      render: (c) =>
        c.missing_count > 0 ? (
          <Badge variant="warning">
            {c.missing_count} ({c.missing_pct}%)
          </Badge>
        ) : (
          "0 (0%)"
        ),
    },
    {
      key: "unique",
      header: "Unique",
      align: "right",
      numeric: true,
      render: (c) => c.unique_count.toLocaleString(),
    },
    {
      key: "samples",
      header: "Sample Values",
      render: (c) => (
        <span className="font-mono text-xs text-text-secondary">
          {c.sample_values.join(", ") || "—"}
        </span>
      ),
    },
  ];

  interface RetailIntegrityDetails {
    schema_matched: boolean;
    marketing_campaign_none_count: number;
    total_revenue_inr: number;
    total_gross_profit_inr: number;
    total_net_profit_inr: number;
    formula_mismatches: Record<string, number>;
    data_limitations: string[];
  }

  const rawRetailIntegrity = validationReport?.detailed_results?.retail_integrity;
  const retailIntegrity =
    rawRetailIntegrity &&
    typeof rawRetailIntegrity === "object" &&
    "schema_matched" in rawRetailIntegrity
      ? (rawRetailIntegrity as RetailIntegrityDetails)
      : null;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Phase 4 Dataset Management</OverlineLabel>
            <Badge variant={activeDataset ? "success" : "warning"} dot>
              {activeDataset
                ? `Active: ${activeDataset.dataset_name}`
                : "No Active Dataset"}
            </Badge>
          </div>
          <PageHeading className="mt-1">Data Management</PageHeading>
          <SupportingText className="mt-1">
            Upload CSV files, inspect column profiles and quality reports, switch
            the active dataset, and load the bundled synthetic sample dataset.
          </SupportingText>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            variant="outline"
            size="sm"
            loading={systemLoading || listLoading}
            leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
            onClick={() => {
              void refreshSystemStatus();
              void loadDatasetList(listPage);
            }}
          >
            Refresh
          </Button>
          <Button
            variant="primary"
            size="sm"
            loading={registering}
            disabled={!backendReachable || !sampleSummary?.available}
            leftIcon={<Database className="h-3.5 w-3.5" />}
            onClick={() => void handleLoadSampleDataset()}
          >
            {sampleSummary?.registered_in_db
              ? "Sample Dataset Loaded"
              : "Load Sample Dataset"}
          </Button>
        </div>
      </div>

      {(feedbackError || systemError) && (
        <ErrorState
          title="Dataset operation error"
          message={feedbackError || systemError || ""}
          onRetry={() => {
            setFeedbackError(null);
            void refreshSystemStatus();
            void loadDatasetList(listPage);
          }}
        />
      )}

      {feedbackSuccess && (
        <SuccessNotification
          title="Dataset action completed"
          message={feedbackSuccess}
          onDismiss={() => setFeedbackSuccess(null)}
        />
      )}

      {/* Upload + Active Dataset Summary */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <Card className="p-5 lg:col-span-7 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
            <div>
              <OverlineLabel>Secure CSV Ingestion</OverlineLabel>
              <CardHeading className="mt-0.5">Upload CSV File</CardHeading>
            </div>
            <Badge variant="neutral">CSV Only • Max 25 MB</Badge>
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setIsDragging(true);
            }}
            onDragLeave={() => setIsDragging(false)}
            onDrop={handleDrop}
            className={`flex flex-col items-center justify-center rounded-md border border-dashed px-5 py-6 text-center transition-colors ${
              isDragging
                ? "border-ink bg-signal/20"
                : "border-border-default bg-canvas"
            }`}
          >
            <FileSpreadsheet className="h-7 w-7 text-text-secondary" />
            <p className="mt-2 font-heading text-sm font-semibold text-ink">
              Drag &amp; drop a CSV file here, or select from your computer
            </p>
            <p className="mt-1 text-xs text-text-secondary">
              Server validates file structure, generates a UUID filename, and runs
              automated quality profiling without modifying original values.
            </p>
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              onChange={handleFileInputChange}
              className="sr-only"
              aria-label="Choose CSV file"
            />
            <div className="mt-3">
              <Button
                variant="outline"
                size="sm"
                leftIcon={<Upload className="h-3.5 w-3.5" />}
                onClick={() => fileInputRef.current?.click()}
              >
                Choose CSV File
              </Button>
            </div>
          </div>

          {selectedFile && (
            <div className="space-y-3 rounded-md border border-border-default bg-surface-secondary/50 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="inline-flex items-center gap-2 font-mono text-ink">
                  <CheckCircle2 className="h-4 w-4 text-text-signal" />
                  {selectedFile.name} (
                  {(selectedFile.size / 1024).toFixed(1)} KB)
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => {
                    setSelectedFile(null);
                    setCustomDatasetName("");
                    if (fileInputRef.current) fileInputRef.current.value = "";
                  }}
                >
                  Clear
                </Button>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <TextInput
                  label="Dataset Display Name"
                  value={customDatasetName}
                  onChange={(e) => setCustomDatasetName(e.target.value)}
                  placeholder="Optional friendly name"
                />
                <div className="flex items-end pb-2">
                  <Checkbox
                    label="Set as active dataset after upload"
                    checked={activateOnUpload}
                    onChange={(e) => setActivateOnUpload(e.target.checked)}
                  />
                </div>
              </div>

              {uploading && uploadProgress !== null && (
                <ProgressIndicator
                  label="Uploading CSV"
                  value={uploadProgress}
                  tone="lime"
                />
              )}

              <div className="flex justify-end">
                <Button
                  variant="primary"
                  size="sm"
                  loading={uploading}
                  disabled={!backendReachable}
                  leftIcon={<Upload className="h-3.5 w-3.5" />}
                  onClick={() => void handleUploadSubmit()}
                >
                  Upload &amp; Validate CSV
                </Button>
              </div>
            </div>
          )}
        </Card>

        <Card className="p-5 lg:col-span-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
            <div>
              <OverlineLabel>Active Workspace Dataset</OverlineLabel>
              <CardHeading className="mt-0.5">
                {activeDataset ? activeDataset.dataset_name : "None Selected"}
              </CardHeading>
            </div>
            <DatasetStatusIndicator
              backendReachable={backendReachable}
              available={Boolean(activeDataset) || Boolean(sampleSummary?.available)}
              registeredInDb={
                Boolean(activeDataset) || Boolean(sampleSummary?.registered_in_db)
              }
              filename={
                activeDataset?.original_filename ??
                sampleSummary?.original_filename
              }
              rowCount={activeDataset?.row_count ?? sampleSummary?.row_count}
            />
          </div>

          {activeDataset ? (
            <div className="grid grid-cols-2 gap-3">
              <MetricDisplay
                label="Rows × Cols"
                value={`${activeDataset.row_count.toLocaleString()} × ${activeDataset.column_count}`}
              />
              <MetricDisplay
                label="Validation"
                value={activeDataset.validation_status.replaceAll("_", " ")}
              />
              <MetricDisplay
                label="Schema"
                value={
                  activeDataset.is_sample_dataset
                    ? "Sample Retail"
                    : activeDataset.dataset_type
                }
              />
              <MetricDisplay
                label="File Size"
                value={(activeDataset.file_size / 1024).toFixed(1)}
                unit="KB"
              />
            </div>
          ) : (
            <EmptyState
              title="No active dataset selected"
              description="Upload a CSV or click 'Load Sample Dataset' to set an active dataset."
            />
          )}
        </Card>
      </div>

      {/* Dataset List */}
      <section className="space-y-3">
        <div>
          <SectionHeading>Registered Datasets ({listTotal})</SectionHeading>
          <SupportingText>
            Select any dataset below to inspect paginated preview rows, column
            profiles, and quality validation reports.
          </SupportingText>
        </div>

        {listLoading ? (
          <Card className="p-5">
            <LoadingSkeleton lines={4} />
          </Card>
        ) : datasets.length === 0 ? (
          <EmptyState
            title="No datasets registered yet"
            description="Upload a CSV file above or click 'Load Sample Dataset' to begin."
          />
        ) : (
          <>
            <DataTable
              columns={datasetColumns}
              rows={datasets}
              rowKey={(d) => String(d.id)}
            />
            {listTotalPages > 1 && (
              <Pagination
                page={listPage}
                totalPages={listTotalPages}
                onPageChange={(nextPage) => void loadDatasetList(nextPage)}
              />
            )}
          </>
        )}
      </section>

      {/* Selected Dataset Inspector */}
      {selectedDataset && (
        <section className="space-y-4 rounded-md border border-ink bg-surface-elevated p-5">
          <div className="flex flex-col gap-3 border-b border-border-subtle pb-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <OverlineLabel>Dataset Inspector</OverlineLabel>
                {selectedDataset.is_sample_dataset && (
                  <Badge variant="informational">
                    Synthetic Demonstration Data
                  </Badge>
                )}
                {selectedDataset.is_active && (
                  <Badge variant="success" dot>
                    Active
                  </Badge>
                )}
              </div>
              <SectionHeading className="mt-1">
                {selectedDataset.dataset_name}
              </SectionHeading>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                loading={inspectLoading}
                onClick={() =>
                  void loadSelectedDetails(selectedDataset.id, previewPage)
                }
              >
                Re-run Validation
              </Button>
              {!selectedDataset.is_active && (
                <Button
                  variant="primary"
                  size="sm"
                  disabled={selectedDataset.validation_status === "failed"}
                  title={
                    selectedDataset.validation_status === "failed"
                      ? "Cannot activate a dataset that failed validation"
                      : undefined
                  }
                  onClick={() => setConfirmActivateTarget(selectedDataset)}
                >
                  Activate Dataset
                </Button>
              )}
            </div>
          </div>

          <Tabs
            activeTab={inspectTab}
            onChange={(id) =>
              setInspectTab(id as "preview" | "profile" | "quality")
            }
            tabs={[
              {
                id: "preview",
                label: "Dataset Preview",
                badge: previewData
                  ? `${previewData.total_rows.toLocaleString()} rows`
                  : undefined,
              },
              {
                id: "profile",
                label: "Column Profile",
                badge: profileData
                  ? `${profileData.column_count} cols`
                  : undefined,
              },
              {
                id: "quality",
                label: "Quality & Validation",
                badge: validationReport
                  ? validationReport.validation_status.replaceAll("_", " ")
                  : undefined,
              },
            ]}
          />

          {inspectLoading ? (
            <LoadingSkeleton lines={5} />
          ) : inspectTab === "preview" ? (
            <div className="space-y-3">
              <TableToolbar
                searchValue={previewSearch}
                onSearchChange={setPreviewSearch}
                searchPlaceholder="Filter current preview page..."
                summaryText={
                  previewData
                    ? `Page ${previewData.page} of ${previewData.total_pages} (${previewData.total_rows.toLocaleString()} total rows)`
                    : undefined
                }
              />

              {previewLoading ? (
                <LoadingSkeleton lines={4} />
              ) : previewData && previewData.records.length > 0 ? (
                <>
                  <DataTable
                    columns={previewColumns}
                    rows={filteredPreviewRows}
                    rowKey={(_r, idx) => `row-${previewData.offset + idx}`}
                  />
                  <Pagination
                    page={previewData.page}
                    totalPages={previewData.total_pages}
                    onPageChange={(nextPage) =>
                      void handlePreviewPageChange(nextPage)
                    }
                  />
                </>
              ) : (
                <EmptyState
                  title="No preview records available"
                  description="This dataset contains no previewable data rows."
                />
              )}
            </div>
          ) : inspectTab === "profile" && profileData ? (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <MetricDisplay
                  label="Completeness"
                  value={`${profileData.quality_summary.completeness_pct}%`}
                />
                <MetricDisplay
                  label="Missing Cells"
                  value={String(
                    profileData.missing_value_summary.total_missing_cells
                  )}
                />
                <MetricDisplay
                  label="Duplicate Rows"
                  value={String(profileData.duplicate_row_count)}
                />
                <MetricDisplay
                  label="Empty Rows / Cols"
                  value={`${profileData.quality_summary.empty_row_count} / ${profileData.quality_summary.empty_column_count}`}
                />
              </div>

              <DataTable
                columns={profileColumns}
                rows={profileData.columns}
                rowKey={(c) => c.column_name}
              />
            </div>
          ) : inspectTab === "quality" && validationReport ? (
            <div className="space-y-4">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <MetricDisplay
                  label="Validation Status"
                  value={validationReport.validation_status.replaceAll("_", " ")}
                />
                <MetricDisplay
                  label="Checks Passed"
                  value={`${validationReport.checks_passed} / ${validationReport.total_checks}`}
                />
                <MetricDisplay
                  label="Errors"
                  value={String(validationReport.errors.length)}
                />
                <MetricDisplay
                  label="Warnings"
                  value={String(validationReport.warnings.length)}
                />
              </div>

              {retailIntegrity?.schema_matched && (
                <div className="rounded-md border border-border-default bg-canvas p-4 space-y-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <OverlineLabel>
                      Retail Schema Integrity Checks (Calculated)
                    </OverlineLabel>
                    <Badge variant="success">
                      Campaign &quot;None&quot; Preserved (
                      {retailIntegrity.marketing_campaign_none_count} rows)
                    </Badge>
                  </div>
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                    <MetricDisplay
                      label="Revenue Checksum"
                      value={`₹${retailIntegrity.total_revenue_inr.toLocaleString("en-IN")}`}
                    />
                    <MetricDisplay
                      label="Gross Profit"
                      value={`₹${retailIntegrity.total_gross_profit_inr.toLocaleString("en-IN")}`}
                    />
                    <MetricDisplay
                      label="Net Profit"
                      value={`₹${retailIntegrity.total_net_profit_inr.toLocaleString("en-IN")}`}
                    />
                    <MetricDisplay
                      label="Formula Mismatches"
                      value={String(
                        Object.values(
                          retailIntegrity.formula_mismatches
                        ).reduce((acc, n) => acc + n, 0)
                      )}
                    />
                  </div>
                  {retailIntegrity.data_limitations.length > 0 && (
                    <ul className="list-disc space-y-1 pl-5 text-xs text-text-secondary">
                      {retailIntegrity.data_limitations.map((note) => (
                        <li key={note}>{note}</li>
                      ))}
                    </ul>
                  )}
                </div>
              )}

              {validationReport.errors.length > 0 && (
                <div className="space-y-2">
                  <OverlineLabel>Validation Errors</OverlineLabel>
                  {validationReport.errors.map((err, i) => (
                    <div
                      key={`${err.code}-${i}`}
                      className="flex items-start gap-2 rounded-md border border-alert bg-[var(--status-critical-bg)] px-3.5 py-2.5 text-xs text-text-alert"
                    >
                      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                      <span>
                        <strong>{err.code}:</strong> {err.message}
                      </span>
                    </div>
                  ))}
                </div>
              )}

              {validationReport.warnings.length > 0 ? (
                <div className="space-y-2">
                  <OverlineLabel>Validation Warnings</OverlineLabel>
                  {validationReport.warnings.map((w, i) => (
                    <div
                      key={`${w.code}-${w.column ?? i}-${i}`}
                      className="rounded-md border border-[var(--status-warning-border)] bg-[var(--status-warning-bg)] px-3.5 py-2.5 text-xs text-text-warning"
                    >
                      <strong>{w.code}:</strong> {w.message}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="flex items-center gap-2 rounded-md border border-[var(--status-success-border)] bg-[var(--status-success-bg)] px-4 py-3 text-xs text-text-signal">
                  <ShieldCheck className="h-4 w-4" />
                  No validation warnings or missing-value anomalies detected.
                </div>
              )}
            </div>
          ) : null}
        </section>
      )}

      {/* Activation Confirmation Dialog */}
      <ConfirmationDialog
        open={confirmActivateTarget !== null}
        title="Switch Active Dataset?"
        description={
          confirmActivateTarget
            ? `Activate "${confirmActivateTarget.dataset_name}" (${confirmActivateTarget.row_count.toLocaleString()} rows)? Any previously active dataset will be deactivated.`
            : ""
        }
        confirmLabel="Activate Dataset"
        loading={mutating}
        onConfirm={() => void handleConfirmActivate()}
        onCancel={() => setConfirmActivateTarget(null)}
      />

      {/* Deletion Confirmation Dialog */}
      <ConfirmationDialog
        open={confirmDeleteTarget !== null}
        title="Delete Dataset?"
        description={
          confirmDeleteTarget
            ? confirmDeleteTarget.is_sample_dataset
              ? `Remove the database registration for "${confirmDeleteTarget.dataset_name}"? The bundled sample CSV file on disk will remain preserved.`
              : `Permanently delete "${confirmDeleteTarget.dataset_name}" and remove its stored CSV file from the backend?`
            : ""
        }
        confirmLabel="Delete Dataset"
        destructive
        loading={mutating}
        onConfirm={() => void handleConfirmDelete()}
        onCancel={() => setConfirmDeleteTarget(null)}
      />
    </div>
  );
}
