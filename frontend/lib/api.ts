import type {
  DatasetPreviewResponse,
  DatasetValidationSummary,
  GroqConfigStatus,
  HealthResponse,
  SampleDatasetLoadResponse,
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
  const base = configured && configured.length > 0 ? configured : DEFAULT_API_BASE_URL;
  return base.replace(/\/+$/, "");
}

async function requestJson<T>(
  path: string,
  init?: RequestInit
): Promise<T> {
  const url = `${getApiBaseUrl()}${path}`;
  const response = await fetch(url, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
    cache: "no-store",
  });

  if (!response.ok) {
    let message = `Request failed with status ${response.status}`;
    try {
      const payload = (await response.json()) as {
        detail?: string;
        error?: { message?: string };
      };
      message = payload?.error?.message || payload?.detail || message;
    } catch {
      // Preserve fallback message if response body is not JSON
    }
    throw new ApiClientError(message, response.status, path);
  }

  return (await response.json()) as T;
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

  getSampleDatasetPreview(
    limit = 5,
    offset = 0
  ): Promise<DatasetPreviewResponse> {
    return requestJson<DatasetPreviewResponse>(
      `/api/datasets/sample/preview?limit=${limit}&offset=${offset}`
    );
  },

  loadSampleDataset(): Promise<SampleDatasetLoadResponse> {
    return requestJson<SampleDatasetLoadResponse>("/api/datasets/sample/load", {
      method: "POST",
    });
  },
};
