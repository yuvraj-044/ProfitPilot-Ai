"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import { useSystemStatus } from "@/hooks/useSystemStatus";
import { apiClient, ApiClientError } from "@/lib/api";
import type {
  AnalyticsFilterState,
  FilterOptionsResponse,
} from "@/types/api";

export const EMPTY_ANALYTICS_FILTERS: AnalyticsFilterState = {
  start_date: null,
  end_date: null,
  region: null,
  city: null,
  category: null,
  product: null,
  sales_channel: null,
  customer_segment: null,
  payment_method: null,
  marketing_campaign: null,
};

interface AnalyticsFilterContextValue {
  filters: AnalyticsFilterState;
  options: FilterOptionsResponse | null;
  optionsLoading: boolean;
  optionsError: string | null;
  noActiveDataset: boolean;
  activeFilterCount: number;
  setFilter: <K extends keyof AnalyticsFilterState>(
    key: K,
    value: AnalyticsFilterState[K]
  ) => void;
  setFilters: (next: Partial<AnalyticsFilterState>) => void;
  resetFilters: () => void;
  refreshFilterOptions: () => Promise<void>;
}

const AnalyticsFilterContext = createContext<AnalyticsFilterContextValue | null>(
  null
);

export function AnalyticsFilterProvider({ children }: { children: ReactNode }) {
  const { activeDataset } = useSystemStatus();
  const [filters, setFiltersState] = useState<AnalyticsFilterState>(
    EMPTY_ANALYTICS_FILTERS
  );
  const [options, setOptions] = useState<FilterOptionsResponse | null>(null);
  const [optionsLoading, setOptionsLoading] = useState(true);
  const [optionsError, setOptionsError] = useState<string | null>(null);
  const [noActiveDataset, setNoActiveDataset] = useState(false);

  const activeDatasetId = activeDataset?.id ?? null;

  const refreshFilterOptions = useCallback(async () => {
    setOptionsLoading(true);
    setOptionsError(null);
    setNoActiveDataset(false);
    try {
      const res = await apiClient.getAnalyticsFilterOptions();
      setOptions(res);
    } catch (err) {
      if (err instanceof ApiClientError && err.status === 404) {
        setNoActiveDataset(true);
        setOptions(null);
      } else {
        setOptionsError(
          err instanceof Error ? err.message : "Failed to load filter options."
        );
      }
    } finally {
      setOptionsLoading(false);
    }
  }, []);

  useEffect(() => {
    // Reset filters whenever the active dataset changes so stale values never trigger 422s
    setFiltersState(EMPTY_ANALYTICS_FILTERS);
    void refreshFilterOptions();
  }, [activeDatasetId, refreshFilterOptions]);

  const setFilter = useCallback(
    <K extends keyof AnalyticsFilterState>(
      key: K,
      value: AnalyticsFilterState[K]
    ) => {
      setFiltersState((prev) => ({
        ...prev,
        [key]: value && String(value).trim() !== "" ? value : null,
      }));
    },
    []
  );

  const setFilters = useCallback((next: Partial<AnalyticsFilterState>) => {
    setFiltersState((prev) => ({ ...prev, ...next }));
  }, []);

  const resetFilters = useCallback(() => {
    setFiltersState(EMPTY_ANALYTICS_FILTERS);
  }, []);

  const activeFilterCount = useMemo(
    () =>
      Object.values(filters).filter(
        (v) => v !== null && v !== undefined && String(v).trim() !== ""
      ).length,
    [filters]
  );

  const value = useMemo<AnalyticsFilterContextValue>(
    () => ({
      filters,
      options,
      optionsLoading,
      optionsError,
      noActiveDataset,
      activeFilterCount,
      setFilter,
      setFilters,
      resetFilters,
      refreshFilterOptions,
    }),
    [
      filters,
      options,
      optionsLoading,
      optionsError,
      noActiveDataset,
      activeFilterCount,
      setFilter,
      setFilters,
      resetFilters,
      refreshFilterOptions,
    ]
  );

  return (
    <AnalyticsFilterContext.Provider value={value}>
      {children}
    </AnalyticsFilterContext.Provider>
  );
}

export function useAnalyticsFilters(): AnalyticsFilterContextValue {
  const ctx = useContext(AnalyticsFilterContext);
  if (!ctx) {
    throw new Error(
      "useAnalyticsFilters must be used inside AnalyticsFilterProvider"
    );
  }
  return ctx;
}
