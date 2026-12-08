"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { apiClient, ApiClientError } from "@/lib/api";
import type {
  Dataset,
  DatasetPreview,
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
  activeDataset: Dataset | null;
  sampleSummary: DatasetValidationSummary | null;
  preview: DatasetPreview | null;
  refresh: () => Promise<void>;
  registerSampleDataset: () => Promise<SampleDatasetLoadResponse | null>;
  loadPreviewPage: (limit?: number, offset?: number) => Promise<void>;
}

const SystemStatusContext = createContext<SystemStatusState | null>(null);

export function SystemStatusProvider({ children }: { children: ReactNode }) {
  const [loading, setLoading] = useState<boolean>(true);
  const [registering, setRegistering] = useState<boolean>(false);
  const [backendReachable, setBackendReachable] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [activeDataset, setActiveDataset] = useState<Dataset | null>(null);
  const [sampleSummary, setSampleSummary] =
    useState<DatasetValidationSummary | null>(null);
  const [preview, setPreview] = useState<DatasetPreview | null>(null);

  const loadPreviewPage = useCallback(async (limit = 10, offset = 0) => {
    try {
      const previewRes = await apiClient.getSampleDatasetPreview(limit, offset);
      setPreview(previewRes);
    } catch {
      setPreview(null);
    }
  }, []);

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

      try {
        const activeRes = await apiClient.getActiveDataset();
        setActiveDataset(activeRes);
      } catch {
        setActiveDataset(null);
      }

      if (summaryRes.available) {
        await loadPreviewPage(10, 0);
      } else {
        setPreview(null);
      }
    } catch (err) {
      setBackendReachable(false);
      setHealth(null);
      setActiveDataset(null);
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
  }, [loadPreviewPage]);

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
      try {
        const activeRes = await apiClient.getActiveDataset();
        setActiveDataset(activeRes);
      } catch {
        setActiveDataset(null);
      }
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

  return (
    <SystemStatusContext.Provider
      value={{
        loading,
        registering,
        backendReachable,
        error,
        actionMessage,
        health,
        activeDataset,
        sampleSummary,
        preview,
        refresh,
        registerSampleDataset,
        loadPreviewPage,
      }}
    >
      {children}
    </SystemStatusContext.Provider>
  );
}

export function useSystemStatus(): SystemStatusState {
  const ctx = useContext(SystemStatusContext);
  if (!ctx) {
    throw new Error("useSystemStatus must be used within a SystemStatusProvider");
  }
  return ctx;
}
