"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Cpu,
  Play,
  RefreshCw,
  ShieldAlert,
  TrendingUp,
  Users,
} from "lucide-react";

import {
  AnalyticsNoDatasetState,
  AnalyticsNoticesBanner,
} from "@/components/bi/AnalyticsStates";
import {
  EditorialBarChart,
  EditorialLineChart,
} from "@/components/charts/EditorialCharts";
import {
  DataTable,
  type DataTableColumn,
} from "@/components/data-display/DataDisplay";
import {
  EmptyState,
  ErrorState,
  LoadingSkeleton,
} from "@/components/feedback/Feedback";
import { Tabs } from "@/components/navigation/Navigation";
import { Badge, type BadgeVariant } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, MetricCard } from "@/components/ui/Card";
import { SearchInput, Select } from "@/components/ui/Input";
import {
  OverlineLabel,
  PageHeading,
  SectionHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { useSystemStatus } from "@/hooks/useSystemStatus";
import { apiClient, ApiClientError } from "@/lib/api";
import { colors } from "@/lib/design-tokens";
import { formatCompactInr, formatInr, formatNumber } from "@/lib/utils";
import type {
  AnomalyDetectionResponse,
  AnomalyGranularity,
  AnomalyObservationItem,
  CustomerInactivityRiskResponse,
  CustomerRiskItem,
  DemandForecastItem,
  DemandForecastResponse,
  DemandSkippedSkuItem,
  ForecastGranularity,
  MLStatusResponse,
  RegisteredModelInfo,
  SalesForecastResponse,
} from "@/types/api";

type PredictiveTab = "forecast" | "inactivity" | "anomalies" | "demand" | "models";

function riskBadgeVariant(category: CustomerRiskItem["risk_category"]): BadgeVariant {
  switch (category) {
    case "Long Inactive":
      return "critical";
    case "Inactivity Risk":
      return "warning";
    case "Watchlist":
      return "informational";
    default:
      return "success";
  }
}

function modelStatusVariant(status: RegisteredModelInfo["status"]): BadgeVariant {
  switch (status) {
    case "ready":
      return "success";
    case "baseline_selected":
      return "informational";
    case "failed":
      return "critical";
    case "training":
      return "warning";
    default:
      return "neutral";
  }
}

export function PredictiveIntelligenceView() {
  const { activeDataset } = useSystemStatus();
  const [activeTab, setActiveTab] = useState<PredictiveTab>("forecast");

  // Shared ML Status & Registry
  const [mlStatus, setMlStatus] = useState<MLStatusResponse | null>(null);
  const [modelsList, setModelsList] = useState<RegisteredModelInfo[]>([]);
  const [selectedModel, setSelectedModel] = useState<RegisteredModelInfo | null>(null);
  const [statusLoading, setStatusLoading] = useState(true);
  const [globalError, setGlobalError] = useState<string | null>(null);

  // Sales Forecast State
  const [forecastGranularity, setForecastGranularity] = useState<ForecastGranularity>("daily");
  const [forecastHorizon, setForecastHorizon] = useState(14);
  const [forecastData, setForecastData] = useState<SalesForecastResponse | null>(null);
  const [forecastUntrained, setForecastUntrained] = useState(false);
  const [forecastLoading, setForecastLoading] = useState(false);
  const [forecastTraining, setForecastTraining] = useState(false);
  const [forecastError, setForecastError] = useState<string | null>(null);

  // Customer Inactivity State
  const [riskData, setRiskData] = useState<CustomerInactivityRiskResponse | null>(null);
  const [riskLoading, setRiskLoading] = useState(false);
  const [riskError, setRiskError] = useState<string | null>(null);
  const [riskSearch, setRiskSearch] = useState("");
  const [riskCategoryFilter, setRiskCategoryFilter] = useState("");
  const [riskSegmentFilter, setRiskSegmentFilter] = useState("");

  // Anomaly Detection State
  const [anomGranularity, setAnomGranularity] = useState<AnomalyGranularity>("transaction");
  const [anomContamination, setAnomContamination] = useState(0.03);
  const [anomData, setAnomData] = useState<AnomalyDetectionResponse | null>(null);
  const [anomLoading, setAnomLoading] = useState(false);
  const [anomDetecting, setAnomDetecting] = useState(false);
  const [anomError, setAnomError] = useState<string | null>(null);

  // Product Demand State
  const [demandHorizon, setDemandHorizon] = useState(4);
  const [demandProductFilter, setDemandProductFilter] = useState("");
  const [demandData, setDemandData] = useState<DemandForecastResponse | null>(null);
  const [demandLoading, setDemandLoading] = useState(false);
  const [demandTraining, setDemandTraining] = useState(false);
  const [demandError, setDemandError] = useState<string | null>(null);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const tabParam = new URLSearchParams(window.location.search).get("tab");
      if (
        tabParam === "forecast" ||
        tabParam === "inactivity" ||
        tabParam === "anomalies" ||
        tabParam === "demand" ||
        tabParam === "models"
      ) {
        setActiveTab(tabParam);
      }
    }
  }, []);

  const refreshStatusAndModels = useCallback(async () => {
    setStatusLoading(true);
    setGlobalError(null);
    try {
      const [statusRes, modelsRes] = await Promise.all([
        apiClient.getMlStatus(),
        apiClient.listMlModels({ activeDatasetOnly: false, limit: 50 }),
      ]);
      setMlStatus(statusRes);
      setModelsList(modelsRes.items);
      setSelectedModel((prev) =>
        prev && modelsRes.items.some((m) => m.model_id === prev.model_id)
          ? prev
          : modelsRes.items[0] ?? null
      );
    } catch (err) {
      setGlobalError(err instanceof Error ? err.message : "Failed to load ML workspace status.");
    } finally {
      setStatusLoading(false);
    }
  }, []);

  const loadForecast = useCallback(async () => {
    setForecastLoading(true);
    setForecastError(null);
    setForecastUntrained(false);
    try {
      const sum = await apiClient.getForecastSummary();
      if (!sum.trained) {
        setForecastUntrained(true);
        setForecastData(null);
        return;
      }
      const trainedGran =
        (sum.model?.parameters?.granularity as ForecastGranularity | undefined) ?? "daily";
      if (trainedGran !== forecastGranularity) {
        setForecastUntrained(true);
        setForecastData(null);
        return;
      }
      const res = await apiClient.getSalesForecast(forecastHorizon, forecastGranularity);
      setForecastData(res);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 404) {
        setForecastUntrained(true);
        setForecastData(null);
      } else {
        setForecastError(err instanceof Error ? err.message : "Failed to load sales forecast.");
      }
    } finally {
      setForecastLoading(false);
    }
  }, [forecastGranularity, forecastHorizon]);

  const handleTrainForecast = async () => {
    setForecastTraining(true);
    setForecastError(null);
    try {
      await apiClient.trainSalesForecast(forecastGranularity);
      await Promise.all([loadForecast(), refreshStatusAndModels()]);
    } catch (err) {
      setForecastError(
        err instanceof Error ? err.message : "Sales forecast training failed."
      );
      await refreshStatusAndModels();
    } finally {
      setForecastTraining(false);
    }
  };

  const loadCustomerRisk = useCallback(async () => {
    setRiskLoading(true);
    setRiskError(null);
    try {
      const res = await apiClient.getCustomerInactivityRisk({
        risk_category: riskCategoryFilter || undefined,
        segment: riskSegmentFilter || undefined,
        search: riskSearch || undefined,
        limit: 150,
      });
      setRiskData(res);
    } catch (err) {
      if (!(err instanceof ApiClientError && err.status === 404)) {
        setRiskError(
          err instanceof Error ? err.message : "Failed to load customer inactivity risk."
        );
      }
    } finally {
      setRiskLoading(false);
    }
  }, [riskCategoryFilter, riskSearch, riskSegmentFilter]);

  const loadAnomalies = useCallback(async () => {
    setAnomLoading(true);
    setAnomError(null);
    try {
      const res = await apiClient.getAnomalies(50);
      setAnomData(res);
    } catch (err) {
      if (!(err instanceof ApiClientError && err.status === 404)) {
        setAnomError(err instanceof Error ? err.message : "Failed to load anomaly detection.");
      }
    } finally {
      setAnomLoading(false);
    }
  }, []);

  const handleDetectAnomalies = async () => {
    setAnomDetecting(true);
    setAnomError(null);
    try {
      const res = await apiClient.detectAnomalies({
        granularity: anomGranularity,
        contamination: anomContamination,
        limit: 50,
      });
      setAnomData(res);
      await refreshStatusAndModels();
    } catch (err) {
      setAnomError(err instanceof Error ? err.message : "Anomaly detection run failed.");
      await refreshStatusAndModels();
    } finally {
      setAnomDetecting(false);
    }
  };

  const loadDemand = useCallback(async () => {
    setDemandLoading(true);
    setDemandError(null);
    try {
      const res = await apiClient.getDemandForecast(
        demandHorizon,
        demandProductFilter || undefined
      );
      setDemandData(res);
    } catch (err) {
      if (!(err instanceof ApiClientError && err.status === 404)) {
        setDemandError(err instanceof Error ? err.message : "Failed to load product demand.");
      }
    } finally {
      setDemandLoading(false);
    }
  }, [demandHorizon, demandProductFilter]);

  const handleTrainDemand = async () => {
    setDemandTraining(true);
    setDemandError(null);
    try {
      await apiClient.trainDemandForecast();
      await Promise.all([loadDemand(), refreshStatusAndModels()]);
    } catch (err) {
      setDemandError(err instanceof Error ? err.message : "Demand training failed.");
      await refreshStatusAndModels();
    } finally {
      setDemandTraining(false);
    }
  };

  useEffect(() => {
    setRiskSearch("");
    setRiskCategoryFilter("");
    setRiskSegmentFilter("");
    setDemandProductFilter("");
    void refreshStatusAndModels();
  }, [activeDataset?.id, refreshStatusAndModels]);

  useEffect(() => {
    if (!mlStatus?.active_dataset_available) return;
    if (activeTab === "forecast") {
      void loadForecast();
    } else if (activeTab === "inactivity") {
      void loadCustomerRisk();
    } else if (activeTab === "anomalies") {
      void loadAnomalies();
    } else if (activeTab === "demand") {
      void loadDemand();
    }
  }, [
    activeTab,
    mlStatus?.active_dataset_available,
    loadForecast,
    loadCustomerRisk,
    loadAnomalies,
    loadDemand,
  ]);

  const combinedForecastSeries = useMemo(() => {
    if (!forecastData) return [];
    const histRows = forecastData.historical.map((h) => ({
      date: h.date,
      historical_revenue: h.revenue,
    }));
    const predRows = forecastData.forecast.map((f) => ({
      date: f.date,
      predicted_revenue: f.predicted_revenue,
      lower_bound: f.lower_bound,
      upper_bound: f.upper_bound,
    }));
    return [...histRows, ...predRows];
  }, [forecastData]);

  const customerRiskColumns: DataTableColumn<CustomerRiskItem>[] = [
    {
      key: "customer",
      header: "Customer",
      render: (r) => (
        <div>
          <p className="font-mono text-xs font-semibold text-ink">{r.customer_id}</p>
          <p className="text-[11px] text-text-muted">
            {r.customer_segment ?? "Unspecified"}
            {r.region ? ` • ${r.region}` : ""}
          </p>
        </div>
      ),
    },
    {
      key: "category",
      header: "Inactivity Tier",
      render: (r) => <Badge variant={riskBadgeVariant(r.risk_category)}>{r.risk_category}</Badge>,
    },
    {
      key: "days",
      header: "Days Inactive",
      align: "right",
      numeric: true,
      render: (r) => `${r.days_since_last_purchase}d`,
    },
    {
      key: "last_date",
      header: "Last Purchase",
      render: (r) => r.last_purchase_date,
    },
    {
      key: "orders",
      header: "Orders",
      align: "right",
      numeric: true,
      render: (r) => formatNumber(r.order_count),
    },
    {
      key: "revenue",
      header: "Total Revenue",
      align: "right",
      numeric: true,
      render: (r) => formatInr(r.total_revenue),
    },
    {
      key: "score",
      header: "Risk Score",
      align: "right",
      numeric: true,
      render: (r) => `${r.risk_score.toFixed(1)} / 100`,
    },
    {
      key: "reason",
      header: "Rule Explanation",
      render: (r) => <span className="text-xs text-text-secondary">{r.reason}</span>,
    },
  ];

  const anomalyColumns: DataTableColumn<AnomalyObservationItem>[] = [
    {
      key: "ref",
      header: "Reference",
      render: (r) => (
        <div>
          <p className="font-mono text-xs font-semibold text-ink">{r.reference ?? r.anomaly_id}</p>
          <p className="text-[11px] text-text-muted">{r.date ?? "—"}</p>
        </div>
      ),
    },
    {
      key: "score",
      header: "Anomaly Score",
      align: "right",
      numeric: true,
      render: (r) => (
        <Badge variant={r.anomaly_score >= 0.08 ? "critical" : "warning"}>
          {r.anomaly_score.toFixed(4)}
        </Badge>
      ),
    },
    {
      key: "metrics",
      header: "Observed Metrics",
      render: (r) => (
        <div className="font-mono text-[11px] text-ink space-y-0.5">
          {Object.entries(r.metrics).map(([k, v]) => (
            <div key={k}>
              {k}: <span className="font-semibold">{v.toLocaleString("en-IN")}</span>
            </div>
          ))}
        </div>
      ),
    },
    {
      key: "explanation",
      header: "Why Flagged (Investigation Note)",
      render: (r) => <span className="text-xs text-text-secondary">{r.explanation}</span>,
    },
  ];

  const demandColumns: DataTableColumn<DemandForecastItem>[] = [
    {
      key: "product",
      header: "Product",
      render: (r) => (
        <div>
          <p className="font-medium text-ink">{r.product_name}</p>
          <p className="font-mono text-[11px] text-text-muted">
            {r.product_id}
            {r.category ? ` • ${r.category}` : ""}
          </p>
        </div>
      ),
    },
    {
      key: "model",
      header: "Selected Model",
      render: (r) => <Badge variant="neutral">{r.selected_model_type}</Badge>,
    },
    {
      key: "pred",
      header: "Predicted Units",
      align: "right",
      numeric: true,
      render: (r) => <span className="font-semibold text-ink">{r.predicted_total_units.toFixed(1)}</span>,
    },
    {
      key: "base",
      header: "Baseline Units",
      align: "right",
      numeric: true,
      render: (r) => r.baseline_total_units.toFixed(1),
    },
    {
      key: "rmse",
      header: "Holdout RMSE",
      align: "right",
      numeric: true,
      render: (r) => r.evaluation_metrics.rmse.toFixed(2),
    },
    {
      key: "mae",
      header: "Holdout MAE",
      align: "right",
      numeric: true,
      render: (r) => r.evaluation_metrics.mae.toFixed(2),
    },
    {
      key: "weeks",
      header: "Active Weeks",
      align: "right",
      numeric: true,
      render: (r) => `${r.active_weeks}w`,
    },
  ];

  const skippedSkuColumns: DataTableColumn<DemandSkippedSkuItem>[] = [
    { key: "pid", header: "Product ID", render: (r) => <span className="font-mono text-xs">{r.product_id}</span> },
    { key: "pname", header: "Product Name", render: (r) => r.product_name },
    { key: "weeks", header: "Active / Total Weeks", render: (r) => `${r.active_weeks} / ${r.total_timeline_weeks}` },
    { key: "reason", header: "Sufficiency Reason", render: (r) => <span className="text-xs text-text-secondary">{r.reason}</span> },
  ];

  const registryColumns: DataTableColumn<RegisteredModelInfo>[] = [
    {
      key: "name",
      header: "Model",
      render: (r) => (
        <div>
          <p className="font-medium text-ink">{r.model_name}</p>
          <p className="font-mono text-[11px] text-text-muted">{r.model_id}</p>
        </div>
      ),
    },
    { key: "type", header: "Algorithm / Type", render: (r) => r.model_type },
    { key: "version", header: "Ver.", render: (r) => r.model_version },
    {
      key: "status",
      header: "Status",
      render: (r) => <Badge variant={modelStatusVariant(r.status)}>{r.status}</Badge>,
    },
    {
      key: "ds",
      header: "Dataset ID",
      align: "right",
      numeric: true,
      render: (r) => `#${r.dataset_id}`,
    },
    {
      key: "samples",
      header: "Train / Test",
      align: "right",
      numeric: true,
      render: (r) => `${r.training_sample_count} / ${r.test_sample_count}`,
    },
    {
      key: "trained",
      header: "Completed (UTC)",
      render: (r) => (r.training_completed_at ? r.training_completed_at.slice(0, 19).replace("T", " ") : "—"),
    },
    {
      key: "inspect",
      header: "Inspect",
      align: "right",
      render: (r) => (
        <Button size="sm" variant="ghost" onClick={() => setSelectedModel(r)}>
          Details
        </Button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <section className="rounded-md border border-border-default bg-surface-elevated p-5 shadow-subtle sm:p-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <OverlineLabel>Intelligence &amp; Planning</OverlineLabel>
              <Badge variant={mlStatus?.active_dataset_available ? "success" : "neutral"}>
                {mlStatus?.active_dataset_available
                  ? `Active: ${mlStatus.dataset_name}`
                  : "No Active Dataset"}
              </Badge>
            </div>
            <PageHeading className="mt-1">Predictive Intelligence</PageHeading>
            <SupportingText className="mt-1 max-w-2xl">
              Explainable Scikit-learn forecasting, chronological holdout evaluation,
              rule-based customer inactivity scoring, Isolation Forest anomaly checks,
              and controlled model registry persistence.
            </SupportingText>
          </div>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void refreshStatusAndModels()}
            leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Refresh ML Status
          </Button>
        </div>
      </section>

      {globalError && (
        <ErrorState
          title="ML Workspace Error"
          message={globalError}
          onRetry={() => void refreshStatusAndModels()}
        />
      )}

      {statusLoading && !mlStatus ? (
        <Card className="p-5">
          <LoadingSkeleton lines={4} />
        </Card>
      ) : !mlStatus?.active_dataset_available ? (
        <AnalyticsNoDatasetState description="Select and activate a validated CSV dataset in Data Management before training or running ML models." />
      ) : (
        <>
          <Tabs
            activeTab={activeTab}
            onChange={(id) => setActiveTab(id as PredictiveTab)}
            tabs={[
              { id: "forecast", label: "Sales Forecasting" },
              { id: "inactivity", label: "Customer Inactivity Risk" },
              { id: "anomalies", label: "Anomaly Detection" },
              { id: "demand", label: "Product Demand" },
              { id: "models", label: "Model Registry", badge: String(modelsList.length) },
            ]}
          />

          {/* 1. SALES FORECASTING TAB */}
          {activeTab === "forecast" && (
            <div className="space-y-5">
              <Card className="p-4 flex flex-wrap items-end justify-between gap-4">
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <Select
                    label="Forecast Granularity"
                    value={forecastGranularity}
                    onChange={(e) => {
                      const next = e.target.value as ForecastGranularity;
                      setForecastGranularity(next);
                      setForecastHorizon(next === "weekly" ? 8 : 14);
                    }}
                    options={[
                      { value: "daily", label: "Daily Revenue" },
                      { value: "weekly", label: "Weekly Revenue" },
                    ]}
                  />
                  <Select
                    label="Forecast Horizon"
                    value={String(forecastHorizon)}
                    onChange={(e) => setForecastHorizon(Number(e.target.value))}
                    options={
                      forecastGranularity === "weekly"
                        ? [
                            { value: "4", label: "4 Weeks" },
                            { value: "8", label: "8 Weeks" },
                            { value: "12", label: "12 Weeks" },
                          ]
                        : [
                            { value: "7", label: "7 Days" },
                            { value: "14", label: "14 Days" },
                            { value: "30", label: "30 Days" },
                          ]
                    }
                  />
                </div>
                <Button
                  variant="primary"
                  size="md"
                  loading={forecastTraining}
                  disabled={forecastTraining}
                  onClick={() => void handleTrainForecast()}
                  leftIcon={<Play className="h-4 w-4" />}
                >
                  {forecastUntrained ? "Train Forecast Model" : "Retrain Forecast Model"}
                </Button>
              </Card>

              {forecastError && (
                <ErrorState
                  title="Sales Forecasting Error"
                  message={forecastError}
                  onRetry={() => void loadForecast()}
                />
              )}

              {forecastLoading ? (
                <Card className="p-5">
                  <LoadingSkeleton lines={5} />
                </Card>
              ) : forecastUntrained ? (
                <EmptyState
                  title={`No trained ${forecastGranularity} sales forecast model yet`}
                  description={`Train a chronological ${forecastGranularity} forecast model against the active dataset. RandomForestRegressor is promoted only if it outperforms moving-average and persistence baselines on a holdout split.`}
                  icon={<TrendingUp className="h-5 w-5" />}
                  action={
                    <Button
                      variant="primary"
                      loading={forecastTraining}
                      onClick={() => void handleTrainForecast()}
                      leftIcon={<Play className="h-4 w-4" />}
                    >
                      Train {forecastGranularity === "daily" ? "Daily" : "Weekly"} Forecast
                    </Button>
                  }
                />
              ) : forecastData ? (
                <>
                  <AnalyticsNoticesBanner
                    methodology={forecastData.methodology}
                    warnings={forecastData.warnings}
                  />

                  <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
                    <MetricCard
                      label="Selected Model"
                      value={forecastData.model_type}
                      statusLabel={`v${forecastData.model_version}`}
                      statusVariant={
                        forecastData.baseline_comparison?.outperformed_baseline
                          ? "success"
                          : "informational"
                      }
                      helperText={`Training span: ${forecastData.training_period.start} to ${forecastData.training_period.end}`}
                      icon={<Cpu className="h-4 w-4" />}
                    />
                    <MetricCard
                      label="Holdout RMSE / MAE"
                      value={formatCompactInr(forecastData.evaluation_metrics.rmse)}
                      helperText={`MAE: ${formatInr(forecastData.evaluation_metrics.mae)}`}
                      icon={<Activity className="h-4 w-4" />}
                      accentTone="lime"
                    />
                    <MetricCard
                      label="Holdout R² / MAPE"
                      value={
                        forecastData.evaluation_metrics.r2 !== null
                          ? forecastData.evaluation_metrics.r2.toFixed(3)
                          : "Omitted"
                      }
                      helperText={
                        forecastData.evaluation_metrics.mape_pct !== null
                          ? `MAPE: ${forecastData.evaluation_metrics.mape_pct.toFixed(2)}%`
                          : forecastData.evaluation_metrics.mape_note ?? "MAPE omitted"
                      }
                      accentTone="plum"
                    />
                    <MetricCard
                      label={`Next ${forecastData.horizon} ${forecastData.granularity === "daily" ? "Days" : "Weeks"} Projected`}
                      value={formatCompactInr(
                        forecastData.forecast.reduce((s, p) => s + p.predicted_revenue, 0)
                      )}
                      helperText="Sum of predicted future period revenue"
                      icon={<TrendingUp className="h-4 w-4" />}
                      accentTone="coral"
                    />
                  </section>

                  {forecastData.baseline_comparison && (
                    <Card className="p-4 space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div>
                          <OverlineLabel>Chronological Holdout Benchmark</OverlineLabel>
                          <SectionHeading className="mt-0.5">
                            Baseline vs. Candidate Model Comparison
                          </SectionHeading>
                        </div>
                        <Badge
                          variant={
                            forecastData.baseline_comparison.outperformed_baseline
                              ? "success"
                              : "informational"
                          }
                        >
                          {forecastData.baseline_comparison.outperformed_baseline
                            ? "ML Outperformed Baselines"
                            : "Baseline Retained (Lower Holdout RMSE)"}
                        </Badge>
                      </div>
                      <DataTable
                        columns={[
                          {
                            key: "name",
                            header: "Model",
                            render: (row) => (
                              <div className="flex items-center gap-2">
                                <span className="font-medium text-ink">{row.label}</span>
                                {row.selected && <Badge variant="success">Selected</Badge>}
                              </div>
                            ),
                          },
                          {
                            key: "rmse",
                            header: "Holdout RMSE",
                            align: "right",
                            numeric: true,
                            render: (row) => formatInr(row.metrics.rmse),
                          },
                          {
                            key: "mae",
                            header: "Holdout MAE",
                            align: "right",
                            numeric: true,
                            render: (row) => formatInr(row.metrics.mae),
                          },
                          {
                            key: "r2",
                            header: "R²",
                            align: "right",
                            numeric: true,
                            render: (row) =>
                              row.metrics.r2 !== null ? row.metrics.r2.toFixed(3) : "Omitted",
                          },
                        ]}
                        rows={[
                          {
                            id: "prev",
                            label: "Previous-Period Persistence Baseline",
                            metrics: forecastData.baseline_comparison.previous_period_baseline,
                            selected:
                              forecastData.model_type === "Previous-Period Persistence Baseline",
                          },
                          {
                            id: "ma",
                            label:
                              forecastData.granularity === "weekly"
                                ? "Historical 4-Week Moving Average"
                                : "Historical 7-Day Moving Average",
                            metrics: forecastData.baseline_comparison.moving_average_baseline,
                            selected: forecastData.model_type.includes("Moving Average"),
                          },
                          {
                            id: "rf",
                            label: "RandomForestRegressor (Candidate ML)",
                            metrics: forecastData.baseline_comparison.random_forest_candidate,
                            selected: forecastData.model_type === "RandomForestRegressor",
                          },
                        ]}
                        rowKey={(row) => row.id}
                      />
                    </Card>
                  )}

                  <EditorialLineChart
                    title="Historical Revenue vs. Forecast Trajectory"
                    subtitle="Out-of-sample recursive forecast with empirical holdout uncertainty bounds"
                    data={combinedForecastSeries}
                    xKey="date"
                    unitLabel="₹"
                    height={300}
                    series={[
                      {
                        dataKey: "historical_revenue",
                        label: "Historical Revenue (INR)",
                        color: colors.chart.primary,
                      },
                      {
                        dataKey: "predicted_revenue",
                        label: "Predicted Revenue (INR)",
                        color: colors.chart.tertiary,
                      },
                      {
                        dataKey: "upper_bound",
                        label: "Upper Bound (INR)",
                        color: colors.chart.secondary,
                        dashed: true,
                      },
                      {
                        dataKey: "lower_bound",
                        label: "Lower Bound (INR)",
                        color: colors.chart.quaternary,
                        dashed: true,
                      },
                    ]}
                    footer={forecastData.limitations}
                  />

                  <DataTable
                    columns={[
                      { key: "step", header: "Step", align: "right", numeric: true, render: (r) => `+${r.step}` },
                      { key: "date", header: "Forecast Date", render: (r) => r.date },
                      { key: "pred", header: "Predicted Revenue", align: "right", numeric: true, render: (r) => <span className="font-semibold text-ink">{formatInr(r.predicted_revenue)}</span> },
                      { key: "low", header: "Lower Bound", align: "right", numeric: true, render: (r) => formatInr(r.lower_bound) },
                      { key: "high", header: "Upper Bound", align: "right", numeric: true, render: (r) => formatInr(r.upper_bound) },
                    ]}
                    rows={forecastData.forecast}
                    rowKey={(r) => r.date}
                  />
                </>
              ) : null}
            </div>
          )}

          {/* 2. CUSTOMER INACTIVITY RISK TAB */}
          {activeTab === "inactivity" && (
            <div className="space-y-5">
              {riskError && (
                <ErrorState
                  title="Customer Inactivity Risk Error"
                  message={riskError}
                  onRetry={() => void loadCustomerRisk()}
                />
              )}

              {riskLoading && !riskData ? (
                <Card className="p-5">
                  <LoadingSkeleton lines={4} />
                </Card>
              ) : riskData ? (
                <>
                  <AnalyticsNoticesBanner
                    methodology={`${riskData.methodology} Thresholds (${riskData.thresholds.source}): Watchlist >= ${riskData.thresholds.watchlist_days}d, Inactivity Risk >= ${riskData.thresholds.inactivity_risk_days}d, Long Inactive >= ${riskData.thresholds.long_inactive_days}d.`}
                    warnings={riskData.warnings}
                  />

                  <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
                    <MetricCard
                      label="Recently Active"
                      value={formatNumber(riskData.summary.recently_active_count)}
                      statusLabel={`< ${riskData.thresholds.watchlist_days}d`}
                      statusVariant="success"
                      helperText={`Out of ${riskData.summary.total_customers} customers (Ref: ${riskData.reference_date ?? "—"})`}
                      icon={<Users className="h-4 w-4" />}
                      accentTone="lime"
                    />
                    <MetricCard
                      label="Watchlist"
                      value={formatNumber(riskData.summary.watchlist_count)}
                      statusLabel={`>= ${riskData.thresholds.watchlist_days}d`}
                      statusVariant="informational"
                      helperText="Rule-based inactivity indicator"
                      accentTone="plum"
                    />
                    <MetricCard
                      label="Inactivity Risk"
                      value={formatNumber(riskData.summary.inactivity_risk_count)}
                      statusLabel={`>= ${riskData.thresholds.inactivity_risk_days}d`}
                      statusVariant="warning"
                      helperText="No purchase above 75th percentile gap"
                      accentTone="coral"
                    />
                    <MetricCard
                      label="Long Inactive"
                      value={formatNumber(riskData.summary.long_inactive_count)}
                      statusLabel={`>= ${riskData.thresholds.long_inactive_days}d`}
                      statusVariant="critical"
                      helperText="Rule-based long-inactive indicator (not verified churn)"
                    />
                  </section>

                  <Card className="p-4 grid grid-cols-1 gap-3 md:grid-cols-3">
                    <SearchInput
                      label="Search Customer / Segment / Region"
                      placeholder="e.g., CUST_001 or Loyal"
                      value={riskSearch}
                      onChange={(e) => setRiskSearch(e.target.value)}
                      onClear={() => setRiskSearch("")}
                    />
                    <Select
                      label="Filter by Risk Tier"
                      value={riskCategoryFilter}
                      onChange={(e) => setRiskCategoryFilter(e.target.value)}
                      options={[
                        { value: "", label: "All Risk Tiers" },
                        { value: "Long Inactive", label: "Long Inactive" },
                        { value: "Inactivity Risk", label: "Inactivity Risk" },
                        { value: "Watchlist", label: "Watchlist" },
                        { value: "Recently Active", label: "Recently Active" },
                      ]}
                    />
                    <Select
                      label="Filter by Segment"
                      value={riskSegmentFilter}
                      onChange={(e) => setRiskSegmentFilter(e.target.value)}
                      options={[
                        { value: "", label: "All Segments" },
                        ...(riskData.available_segments ?? []).map((seg) => ({
                          value: seg,
                          label: seg,
                        })),
                      ]}
                    />
                  </Card>

                  <DataTable
                    columns={customerRiskColumns}
                    rows={riskData.customers}
                    rowKey={(r) => r.customer_id}
                    emptyMessage="No customers matched the selected risk filters."
                  />
                </>
              ) : null}
            </div>
          )}

          {/* 3. ANOMALY DETECTION TAB */}
          {activeTab === "anomalies" && (
            <div className="space-y-5">
              <Card className="p-4 flex flex-wrap items-end justify-between gap-4">
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <Select
                    label="Detection Level"
                    value={anomGranularity}
                    onChange={(e) => setAnomGranularity(e.target.value as AnomalyGranularity)}
                    options={[
                      { value: "transaction", label: "Transaction Level" },
                      { value: "daily", label: "Daily Aggregate Level" },
                    ]}
                  />
                  <Select
                    label="Expected Outlier Proportion"
                    value={String(anomContamination)}
                    onChange={(e) => setAnomContamination(Number(e.target.value))}
                    options={[
                      { value: "0.02", label: "2% (Strictest)" },
                      { value: "0.03", label: "3% (Default)" },
                      { value: "0.05", label: "5% (Broader)" },
                    ]}
                  />
                </div>
                <Button
                  variant="primary"
                  size="md"
                  loading={anomDetecting}
                  disabled={anomDetecting}
                  onClick={() => void handleDetectAnomalies()}
                  leftIcon={<ShieldAlert className="h-4 w-4" />}
                >
                  Run Isolation Forest Detection
                </Button>
              </Card>

              {anomError && (
                <ErrorState
                  title="Anomaly Detection Error"
                  message={anomError}
                  onRetry={() => void loadAnomalies()}
                />
              )}

              {anomLoading ? (
                <Card className="p-5">
                  <LoadingSkeleton lines={4} />
                </Card>
              ) : !anomData?.trained ? (
                <EmptyState
                  title="No Isolation Forest detection run persisted yet"
                  description="Run unsupervised Isolation Forest detection on validated numeric metrics to identify unusual transactions or days requiring review."
                  icon={<ShieldAlert className="h-5 w-5" />}
                  action={
                    <Button
                      variant="primary"
                      loading={anomDetecting}
                      onClick={() => void handleDetectAnomalies()}
                      leftIcon={<Play className="h-4 w-4" />}
                    >
                      Detect Unusual Observations
                    </Button>
                  }
                />
              ) : (
                <>
                  <AnalyticsNoticesBanner
                    methodology={anomData.methodology}
                    warnings={anomData.warnings}
                  />

                  <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                    <MetricCard
                      label="Observations Evaluated"
                      value={formatNumber(anomData.total_evaluated)}
                      statusLabel={`Saved: ${anomData.granularity ?? "transaction"} (${((anomData.contamination ?? 0.03) * 100).toFixed(0)}%)`}
                      statusVariant="informational"
                      helperText={`${anomData.excluded_missing_feature_rows} incomplete row(s) excluded`}
                    />
                    <MetricCard
                      label="Flagged Unusual Records"
                      value={formatNumber(anomData.total_flagged)}
                      statusLabel={`${((anomData.total_flagged / Math.max(1, anomData.total_evaluated)) * 100).toFixed(1)}% flagged`}
                      statusVariant="warning"
                      helperText="Requires human investigation (not confirmed errors/fraud)"
                      icon={<AlertTriangle className="h-4 w-4" />}
                      accentTone="coral"
                    />
                    <MetricCard
                      label="Supervised Accuracy"
                      value="Not Applicable"
                      helperText="Unsupervised Isolation Forest — ground-truth labels absent"
                      accentTone="plum"
                    />
                  </section>

                  <DataTable
                    columns={anomalyColumns}
                    rows={anomData.anomalies}
                    rowKey={(r) => r.anomaly_id}
                    emptyMessage="No unusual observations flagged."
                  />
                </>
              )}
            </div>
          )}

          {/* 4. PRODUCT DEMAND TAB */}
          {activeTab === "demand" && (
            <div className="space-y-5">
              <Card className="p-4 flex flex-wrap items-end justify-between gap-4">
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <Select
                    label="Weekly Horizon"
                    value={String(demandHorizon)}
                    onChange={(e) => setDemandHorizon(Number(e.target.value))}
                    options={[
                      { value: "2", label: "2 Weeks" },
                      { value: "4", label: "4 Weeks" },
                      { value: "6", label: "6 Weeks" },
                      { value: "8", label: "8 Weeks" },
                    ]}
                  />
                  <Select
                    label="Filter SKU"
                    value={demandProductFilter}
                    onChange={(e) => setDemandProductFilter(e.target.value)}
                    options={[
                      { value: "", label: "All Eligible SKUs" },
                      ...(demandData?.items ?? []).map((item) => ({
                        value: item.product_id,
                        label: `${item.product_name} (${item.product_id})`,
                      })),
                    ]}
                  />
                </div>
                <Button
                  variant="primary"
                  size="md"
                  loading={demandTraining}
                  disabled={demandTraining}
                  onClick={() => void handleTrainDemand()}
                  leftIcon={<BarChart3 className="h-4 w-4" />}
                >
                  {demandData?.trained ? "Retrain SKU Demand Models" : "Train SKU Demand Models"}
                </Button>
              </Card>

              {demandError && (
                <ErrorState
                  title="Product Demand Error"
                  message={demandError}
                  onRetry={() => void loadDemand()}
                />
              )}

              {demandLoading ? (
                <Card className="p-5">
                  <LoadingSkeleton lines={4} />
                </Card>
              ) : !demandData?.trained ? (
                <EmptyState
                  title="No weekly SKU demand forecast models trained yet"
                  description="Train per-SKU weekly demand predictors using historical order quantities (never stock snapshots). SKUs without >=12 active weeks are skipped cleanly."
                  icon={<BarChart3 className="h-5 w-5" />}
                  action={
                    <Button
                      variant="primary"
                      loading={demandTraining}
                      onClick={() => void handleTrainDemand()}
                      leftIcon={<Play className="h-4 w-4" />}
                    >
                      Train Demand Models
                    </Button>
                  }
                />
              ) : (
                <>
                  <AnalyticsNoticesBanner
                    methodology={demandData.methodology}
                    warnings={demandData.warnings}
                  />

                  <EditorialBarChart
                    title={`Predicted vs. Baseline Demand (Next ${demandData.horizon_weeks} Weeks)`}
                    subtitle="Predicted total units compared against 4-week historical moving average baseline"
                    data={demandData.items.slice(0, 12).map((item) => ({
                      product: item.product_name,
                      predicted_units: item.predicted_total_units,
                      baseline_units: item.baseline_total_units,
                    }))}
                    xKey="product"
                    unitLabel=" units"
                    series={[
                      {
                        dataKey: "predicted_units",
                        label: "Predicted Units",
                        color: colors.chart.primary,
                      },
                      {
                        dataKey: "baseline_units",
                        label: "4-Week Baseline Units",
                        color: colors.chart.secondary,
                      },
                    ]}
                  />

                  <SectionHeading>Eligible SKUs ({demandData.items.length})</SectionHeading>
                  <DataTable
                    columns={demandColumns}
                    rows={demandData.items}
                    rowKey={(r) => r.product_id}
                    emptyMessage="No SKU predictions matched the filter."
                  />

                  {demandData.skipped_skus.length > 0 && (
                    <div className="space-y-3">
                      <SectionHeading>
                        Skipped SKUs — Insufficient History ({demandData.skipped_skus.length})
                      </SectionHeading>
                      <DataTable
                        columns={skippedSkuColumns}
                        rows={demandData.skipped_skus}
                        rowKey={(r) => r.product_id}
                      />
                    </div>
                  )}
                </>
              )}
            </div>
          )}

          {/* 5. MODEL REGISTRY & EVALUATION TAB */}
          {activeTab === "models" && (
            <div className="space-y-5">
              <DataTable
                columns={registryColumns}
                rows={modelsList}
                rowKey={(r) => r.model_id}
                emptyMessage="No ML models have been trained yet."
              />

              {selectedModel && (
                <Card className="p-5 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border-subtle pb-3">
                    <div>
                      <OverlineLabel>Model Evaluation Inspector</OverlineLabel>
                      <SectionHeading className="mt-0.5">
                        {selectedModel.model_name} — {selectedModel.model_type}
                      </SectionHeading>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge variant={modelStatusVariant(selectedModel.status)}>
                        {selectedModel.status}
                      </Badge>
                      <Badge variant={selectedModel.artifact_available ? "success" : "neutral"}>
                        {selectedModel.artifact_available ? (
                          <span className="inline-flex items-center gap-1">
                            <CheckCircle2 className="h-3 w-3" /> Artifact Ready
                          </span>
                        ) : (
                          "No Artifact"
                        )}
                      </Badge>
                    </div>
                  </div>

                  {selectedModel.failure_reason && (
                    <ErrorState
                      title="Training Failure Recorded"
                      message={selectedModel.failure_reason}
                    />
                  )}

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-3 text-xs">
                    <div>
                      <p className="font-mono uppercase text-text-muted">Dataset &amp; Window</p>
                      <p className="mt-1 font-medium text-ink">
                        Dataset #{selectedModel.dataset_id} ({selectedModel.training_period_start ?? "—"} to{" "}
                        {selectedModel.training_period_end ?? "—"})
                      </p>
                    </div>
                    <div>
                      <p className="font-mono uppercase text-text-muted">Samples (Train / Test)</p>
                      <p className="mt-1 font-medium text-ink">
                        {selectedModel.training_sample_count} train / {selectedModel.test_sample_count} test
                      </p>
                    </div>
                    <div>
                      <p className="font-mono uppercase text-text-muted">Features Used</p>
                      <p className="mt-1 font-mono text-ink">
                        {selectedModel.features.length > 0
                          ? selectedModel.features.join(", ")
                          : "—"}
                      </p>
                    </div>
                  </div>

                  {selectedModel.limitations && (
                    <SupportingText>
                      <strong>Limitations:</strong> {selectedModel.limitations}
                    </SupportingText>
                  )}

                  <div className="rounded-md border border-border-subtle bg-surface-secondary/50 p-3">
                    <p className="font-mono text-[11px] font-semibold uppercase text-text-secondary">
                      Evaluation &amp; Split Payload
                    </p>
                    <pre className="mt-2 overflow-x-auto font-mono text-xs text-ink">
                      {JSON.stringify(selectedModel.metrics, null, 2)}
                    </pre>
                  </div>
                </Card>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}
