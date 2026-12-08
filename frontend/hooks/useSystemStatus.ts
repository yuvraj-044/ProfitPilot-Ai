"use client";

import { useCallback, useEffect, useState } from "react";

import { apiClient, ApiClientError } from "@/lib/api";
import type {
  DatasetPreviewResponse,
  DatasetValidationSummary,
  HealthResponse,
  SampleDatasetLoadResponse,
} from "@/types/api";

export interface SystemStatusState {
  loading: boolean;
  registering: boolean;
  backendReachable: boolean;
  error: string | null;
  actionMessage: string | null;
  health: HealthResponse | null;
  sampleSummary: DatasetValidationSummary | null;
  preview: DatasetPreviewResponse | null;
  refresh: () => Promise<void>;
  registerSampleDataset: () => Promise<SampleDatasetLoadResponse | null>;
}

export function useSystemStatus(): SystemStatusState {
  const [loading, setLoading] = useState<boolean>(true);
  const [registering, setRegistering] = useState<boolean>(false);
  const [backendReachable, setBackendReachable] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [sampleSummary, setSampleSummary] =
    useState<DatasetValidationSummary | null>(null);
  const [preview, setPreview] = useState<DatasetPreviewResponse | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthRes, summaryRes] = await Promise.all([
        apiClient.checkHealth(),
        apiClient.getSampleDatasetSummary(),
      ]);
      setHealth(healthRes);
      setSampleSummary(summaryRes);
      setBackendReachable(true);

      if (summaryRes.available) {
        try {
          const previewRes = await apiClient.getSampleDatasetPreview(5, 0);
          setPreview(previewRes);
        } catch {
          setPreview(null);
        }
      } else {
        setPreview(null);
      }
    } catch (err) {
      setBackendReachable(false);
      setHealth(null);
      setSampleSummary(null);
      setPreview(null);
      if (err instanceof ApiClientError) {
        setError(`${err.message} (${err.path})`);
      } else {
        setError(
          `Backend unreachable at ${apiClient.getBaseUrl()}. Start FastAPI to verify connectivity.`
        );
      }
    } finally {
      setLoading(false);
    }
  }, []);

  const registerSampleDataset = useCallback(async () => {
    setRegistering(true);
    setActionMessage(null);
    setError(null);
    try {
      const res = await apiClient.loadSampleDataset();
      setActionMessage(res.message);
      setSampleSummary(res.validation_summary);
      const updatedHealth = await apiClient.checkHealth();
      setHealth(updatedHealth);
      return res;
    } catch (err) {
      if (err instanceof ApiClientError) {
        setError(err.message);
      } else {
        setError("Failed to register sample dataset with backend.");
      }
      return null;
    } finally {
      setRegistering(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return {
    loading,
    registering,
    backendReachable,
    error,
    actionMessage,
    health,
    sampleSummary,
    preview,
    refresh,
    registerSampleDataset,
  };
}
