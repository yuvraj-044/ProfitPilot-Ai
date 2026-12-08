import type {
  Dataset,
  DatasetActivationResponse,
  DatasetDeleteResponse,
  DatasetPreview,
  DatasetProfile,
  DatasetUploadResponse,
  DatasetValidationReport,
  DatasetValidationSummary,
  GroqConfigStatus,
  HealthResponse,
  PaginatedDatasetResponse,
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
};
