import type {
  AIChatRequest,
  AIChatResponse,
  AIStatusResponse,
  AnalyticsFilterState,
  AnomalyDetectionResponse,
  AnomalyGranularity,
  ConversationDeleteResponse,
  ConversationDetailResponse,
  ConversationListResponse,
  CustomerInactivityRiskResponse,
  CustomersSegmentsResponse,
  CustomersSummaryResponse,
  CustomersTopResponse,
  Dataset,
  DatasetActivationResponse,
  DatasetDeleteResponse,
  DatasetPreview,
  DatasetProfile,
  DatasetUploadResponse,
  DatasetValidationReport,
  DatasetValidationSummary,
  DemandForecastResponse,
  DemandTrainResponse,
  FilterOptionsResponse,
  FinanceDiscountsResponse,
  FinanceExpensesResponse,
  FinanceSummaryResponse,
  FinanceTrendsResponse,
  ForecastEvaluationResponse,
  ForecastGranularity,
  ForecastSummaryResponse,
  ForecastTrainResponse,
  GroqConfigStatus,
  HealthResponse,
  InsightsResponse,
  InventoryReorderAlertsResponse,
  InventorySummaryResponse,
  MLStatusResponse,
  ModelDetailResponse,
  ModelListResponse,
  OperationsSummaryResponse,
  OverviewAnalyticsResponse,
  PaginatedDatasetResponse,
  ProductSortBy,
  SalesCategoriesResponse,
  SalesChannelsResponse,
  SalesForecastResponse,
  SalesPaymentsResponse,
  SalesProductsResponse,
  SalesRegionsResponse,
  SalesSummaryResponse,
  SalesTrendsResponse,
  SampleDatasetLoadResponse,
  TrendGranularity,
} from "@/types/api";

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

export class ApiClientError extends Error {
  status: number;
  path: string;

  constructor(message: string, status: number, path: string) {
    super(message);
    this.name = "ApiClientError";
    this.status = status;
    this.path = path;
  }
}

export function getApiBaseUrl(): string {
  const configured = process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
  const base =
    configured && configured.length > 0 ? configured : DEFAULT_API_BASE_URL;
  return base.replace(/\/+$/, "");
}

function extractErrorMessage(payload: unknown, fallback: string): string {
  if (!payload || typeof payload !== "object") return fallback;
  const obj = payload as { detail?: unknown; error?: { message?: string } };
  if (obj.error?.message) return obj.error.message;
  if (typeof obj.detail === "string") return obj.detail;
  return fallback;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${getApiBaseUrl()}${path}`;
  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers: {
        Accept: "application/json",
        ...(init?.body && !(init.body instanceof FormData)
          ? { "Content-Type": "application/json" }
          : {}),
        ...init?.headers,
      },
      cache: "no-store",
    });
  } catch {
    throw new ApiClientError(
      `Network error reaching backend at ${getApiBaseUrl()}`,
      0,
      path
    );
  }

  let parsed: unknown = null;
  const text = await response.text();
  if (text) {
    try {
      parsed = JSON.parse(text);
    } catch {
      if (!response.ok) {
        throw new ApiClientError(
          `Request failed with status ${response.status}`,
          response.status,
          path
        );
      }
      throw new ApiClientError("Invalid JSON response from server.", 502, path);
    }
  }

  if (!response.ok) {
    const message = extractErrorMessage(
      parsed,
      `Request failed with status ${response.status}`
    );
    throw new ApiClientError(message, response.status, path);
  }

  return parsed as T;
}

export const apiClient = {
  getBaseUrl: getApiBaseUrl,

  checkHealth(): Promise<HealthResponse> {
    return requestJson<HealthResponse>("/api/health");
  },

  checkGroqStatus(): Promise<GroqConfigStatus> {
    return requestJson<GroqConfigStatus>("/api/health/groq");
  },

  getSampleDatasetSummary(): Promise<DatasetValidationSummary> {
    return requestJson<DatasetValidationSummary>("/api/datasets/sample");
  },

  getSampleDatasetPreview(limit = 10, offset = 0): Promise<DatasetPreview> {
    return requestJson<DatasetPreview>(
      `/api/datasets/sample/preview?limit=${limit}&offset=${offset}`
    );
  },

  loadSampleDataset(): Promise<SampleDatasetLoadResponse> {
    return requestJson<SampleDatasetLoadResponse>("/api/datasets/sample/load", {
      method: "POST",
    });
  },

  listDatasets(page = 1, pageSize = 20): Promise<PaginatedDatasetResponse> {
    return requestJson<PaginatedDatasetResponse>(
      `/api/datasets?page=${page}&page_size=${pageSize}`
    );
  },

  getActiveDataset(): Promise<Dataset> {
    return requestJson<Dataset>("/api/datasets/active");
  },

  getDataset(datasetId: number): Promise<Dataset> {
    return requestJson<Dataset>(`/api/datasets/${datasetId}`);
  },

  getDatasetPreview(
    datasetId: number,
    page = 1,
    pageSize = 10
  ): Promise<DatasetPreview> {
    return requestJson<DatasetPreview>(
      `/api/datasets/${datasetId}/preview?page=${page}&page_size=${pageSize}`
    );
  },

  getDatasetProfile(datasetId: number): Promise<DatasetProfile> {
    return requestJson<DatasetProfile>(`/api/datasets/${datasetId}/profile`);
  },

  validateDataset(datasetId: number): Promise<DatasetValidationReport> {
    return requestJson<DatasetValidationReport>(
      `/api/datasets/${datasetId}/validate`,
      { method: "POST" }
    );
  },

  activateDataset(datasetId: number): Promise<DatasetActivationResponse> {
    return requestJson<DatasetActivationResponse>(
      `/api/datasets/${datasetId}/activate`,
      { method: "POST" }
    );
  },

  deleteDataset(datasetId: number): Promise<DatasetDeleteResponse> {
    return requestJson<DatasetDeleteResponse>(`/api/datasets/${datasetId}`, {
      method: "DELETE",
    });
  },

  uploadDataset(
    file: File,
    options?: { datasetName?: string; activate?: boolean },
    onProgress?: (percent: number) => void
  ): Promise<DatasetUploadResponse> {
    const path = "/api/datasets/upload";
    const url = `${getApiBaseUrl()}${path}`;
    const formData = new FormData();
    formData.append("file", file);
    if (options?.datasetName?.trim()) {
      formData.append("dataset_name", options.datasetName.trim());
    }
    if (options?.activate) {
      formData.append("activate", "true");
    }

    return new Promise((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", url, true);
      xhr.setRequestHeader("Accept", "application/json");

      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable && onProgress) {
          onProgress(Math.round((event.loaded / event.total) * 100));
        }
      };

      xhr.onerror = () => {
        reject(
          new ApiClientError(
            `Network error uploading dataset to ${getApiBaseUrl()}`,
            0,
            path
          )
        );
      };

      xhr.onload = () => {
        let parsed: unknown = null;
        if (xhr.responseText) {
          try {
            parsed = JSON.parse(xhr.responseText);
          } catch {
            reject(
              new ApiClientError(
                "Invalid JSON response from upload endpoint.",
                xhr.status || 502,
                path
              )
            );
            return;
          }
        }

        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(parsed as DatasetUploadResponse);
        } else {
          reject(
            new ApiClientError(
              extractErrorMessage(
                parsed,
                `Upload failed with status ${xhr.status}`
              ),
              xhr.status,
              path
            )
          );
        }
      };

      xhr.send(formData);
    });
  },

  // ===========================================================================
  // Phase 5: Business Analytics API
  // ===========================================================================

  getAnalyticsFilterOptions(): Promise<FilterOptionsResponse> {
    return requestJson<FilterOptionsResponse>("/api/analytics/filters");
  },

  getAnalyticsOverview(
    filters?: Partial<AnalyticsFilterState>,
    granularity: TrendGranularity = "monthly"
  ): Promise<OverviewAnalyticsResponse> {
    return requestJson<OverviewAnalyticsResponse>(
      withQuery("/api/analytics/overview", { ...filters, granularity })
    );
  },

  getSalesSummary(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<SalesSummaryResponse> {
    return requestJson<SalesSummaryResponse>(
      withQuery("/api/analytics/sales/summary", filters)
    );
  },

  getSalesTrends(
    filters?: Partial<AnalyticsFilterState>,
    granularity: TrendGranularity = "monthly"
  ): Promise<SalesTrendsResponse> {
    return requestJson<SalesTrendsResponse>(
      withQuery("/api/analytics/sales/trends", { ...filters, granularity })
    );
  },

  getSalesProducts(
    filters?: Partial<AnalyticsFilterState>,
    options?: { sortBy?: ProductSortBy; limit?: number }
  ): Promise<SalesProductsResponse> {
    return requestJson<SalesProductsResponse>(
      withQuery("/api/analytics/sales/products", {
        ...filters,
        sort_by: options?.sortBy ?? "revenue",
        limit: options?.limit,
      })
    );
  },

  getSalesCategories(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<SalesCategoriesResponse> {
    return requestJson<SalesCategoriesResponse>(
      withQuery("/api/analytics/sales/categories", filters)
    );
  },

  getSalesRegions(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<SalesRegionsResponse> {
    return requestJson<SalesRegionsResponse>(
      withQuery("/api/analytics/sales/regions", filters)
    );
  },

  getSalesChannels(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<SalesChannelsResponse> {
    return requestJson<SalesChannelsResponse>(
      withQuery("/api/analytics/sales/channels", filters)
    );
  },

  getSalesPayments(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<SalesPaymentsResponse> {
    return requestJson<SalesPaymentsResponse>(
      withQuery("/api/analytics/sales/payments", filters)
    );
  },

  getFinanceSummary(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<FinanceSummaryResponse> {
    return requestJson<FinanceSummaryResponse>(
      withQuery("/api/analytics/finance/summary", filters)
    );
  },

  getFinanceTrends(
    filters?: Partial<AnalyticsFilterState>,
    granularity: TrendGranularity = "monthly"
  ): Promise<FinanceTrendsResponse> {
    return requestJson<FinanceTrendsResponse>(
      withQuery("/api/analytics/finance/trends", { ...filters, granularity })
    );
  },

  getFinanceExpenses(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<FinanceExpensesResponse> {
    return requestJson<FinanceExpensesResponse>(
      withQuery("/api/analytics/finance/expenses", filters)
    );
  },

  getFinanceDiscounts(
    filters?: Partial<AnalyticsFilterState>,
    thresholdPct = 15
  ): Promise<FinanceDiscountsResponse> {
    return requestJson<FinanceDiscountsResponse>(
      withQuery("/api/analytics/finance/discounts", {
        ...filters,
        threshold_pct: thresholdPct,
      })
    );
  },

  getCustomersSummary(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<CustomersSummaryResponse> {
    return requestJson<CustomersSummaryResponse>(
      withQuery("/api/analytics/customers/summary", filters)
    );
  },

  getCustomersSegments(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<CustomersSegmentsResponse> {
    return requestJson<CustomersSegmentsResponse>(
      withQuery("/api/analytics/customers/segments", filters)
    );
  },

  getCustomersTop(
    filters?: Partial<AnalyticsFilterState>,
    limit = 20
  ): Promise<CustomersTopResponse> {
    return requestJson<CustomersTopResponse>(
      withQuery("/api/analytics/customers/top", { ...filters, limit })
    );
  },

  getInventorySummary(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<InventorySummaryResponse> {
    return requestJson<InventorySummaryResponse>(
      withQuery("/api/analytics/inventory/summary", filters)
    );
  },

  getInventoryReorderAlerts(
    filters?: Partial<AnalyticsFilterState>,
    includeNearReorder = true
  ): Promise<InventoryReorderAlertsResponse> {
    return requestJson<InventoryReorderAlertsResponse>(
      withQuery("/api/analytics/inventory/reorder-alerts", {
        ...filters,
        include_near_reorder: includeNearReorder,
      })
    );
  },

  getOperationsSummary(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<OperationsSummaryResponse> {
    return requestJson<OperationsSummaryResponse>(
      withQuery("/api/analytics/operations/summary", filters)
    );
  },

  getAnalyticsInsights(
    filters?: Partial<AnalyticsFilterState>
  ): Promise<InsightsResponse> {
    return requestJson<InsightsResponse>(
      withQuery("/api/analytics/insights", filters)
    );
  },

  // ===========================================================================
  // Phase 6: Machine Learning & Predictive Intelligence API
  // ===========================================================================

  getMlStatus(): Promise<MLStatusResponse> {
    return requestJson<MLStatusResponse>("/api/ml/status");
  },

  getForecastSummary(): Promise<ForecastSummaryResponse> {
    return requestJson<ForecastSummaryResponse>("/api/ml/forecast/summary");
  },

  trainSalesForecast(
    granularity: ForecastGranularity = "daily"
  ): Promise<ForecastTrainResponse> {
    return requestJson<ForecastTrainResponse>("/api/ml/forecast/train", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ granularity }),
    });
  },

  getSalesForecast(
    horizon = 14,
    granularity?: ForecastGranularity
  ): Promise<SalesForecastResponse> {
    return requestJson<SalesForecastResponse>(
      withQuery("/api/ml/forecast", { horizon, granularity })
    );
  },

  getForecastEvaluation(): Promise<ForecastEvaluationResponse> {
    return requestJson<ForecastEvaluationResponse>("/api/ml/forecast/evaluation");
  },

  getCustomerInactivityRisk(params?: {
    reference_date?: string;
    watchlist_days?: number;
    inactivity_risk_days?: number;
    long_inactive_days?: number;
    segment?: string;
    risk_category?: string;
    search?: string;
    limit?: number;
  }): Promise<CustomerInactivityRiskResponse> {
    return requestJson<CustomerInactivityRiskResponse>(
      withQuery("/api/ml/customers/inactivity-risk", params)
    );
  },

  getAnomalies(limit = 50): Promise<AnomalyDetectionResponse> {
    return requestJson<AnomalyDetectionResponse>(
      withQuery("/api/ml/anomalies", { limit })
    );
  },

  detectAnomalies(options?: {
    granularity?: AnomalyGranularity;
    contamination?: number;
    limit?: number;
  }): Promise<AnomalyDetectionResponse> {
    return requestJson<AnomalyDetectionResponse>("/api/ml/anomalies/detect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        granularity: options?.granularity ?? "transaction",
        contamination: options?.contamination ?? 0.03,
        limit: options?.limit ?? 50,
      }),
    });
  },

  trainDemandForecast(): Promise<DemandTrainResponse> {
    return requestJson<DemandTrainResponse>("/api/ml/demand/train", {
      method: "POST",
    });
  },

  getDemandForecast(
    horizonWeeks = 4,
    productId?: string
  ): Promise<DemandForecastResponse> {
    return requestJson<DemandForecastResponse>(
      withQuery("/api/ml/demand/forecast", {
        horizon_weeks: horizonWeeks,
        product_id: productId,
      })
    );
  },

  listMlModels(options?: {
    activeDatasetOnly?: boolean;
    modelName?: string;
    limit?: number;
  }): Promise<ModelListResponse> {
    return requestJson<ModelListResponse>(
      withQuery("/api/ml/models", {
        active_dataset_only: options?.activeDatasetOnly,
        model_name: options?.modelName,
        limit: options?.limit,
      })
    );
  },

  getMlModelDetail(modelId: string): Promise<ModelDetailResponse> {
    return requestJson<ModelDetailResponse>(`/api/ml/models/${modelId}`);
  },

  // ===========================================================================
  // Phase 7: Groq-Powered Multi-Agent AI Assistant API
  // ===========================================================================

  getAiStatus(): Promise<AIStatusResponse> {
    return requestJson<AIStatusResponse>("/api/ai/status");
  },

  sendAiChat(payload: AIChatRequest): Promise<AIChatResponse> {
    return requestJson<AIChatResponse>("/api/ai/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  },

  listConversations(limit = 50): Promise<ConversationListResponse> {
    return requestJson<ConversationListResponse>(
      withQuery("/api/ai/conversations", { limit })
    );
  },

  getConversation(conversationId: string): Promise<ConversationDetailResponse> {
    return requestJson<ConversationDetailResponse>(
      `/api/ai/conversations/${conversationId}`
    );
  },

  deleteConversation(
    conversationId: string
  ): Promise<ConversationDeleteResponse> {
    return requestJson<ConversationDeleteResponse>(
      `/api/ai/conversations/${conversationId}`,
      { method: "DELETE" }
    );
  },
};

function withQuery(
  path: string,
  params?: Record<string, string | number | boolean | null | undefined>
): string {
  if (!params) return path;
  const search = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) {
    if (val !== undefined && val !== null && String(val).trim() !== "") {
      search.set(key, String(val));
    }
  }
  const qs = search.toString();
  return qs ? `${path}?${qs}` : path;
}
