"use client";

import { useState } from "react";
import { RefreshCw, Server, ShieldCheck } from "lucide-react";

import { ErrorState } from "@/components/feedback/Feedback";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card, InfoCard } from "@/components/ui/Card";
import { Select, TextInput } from "@/components/ui/Input";
import {
  CardHeading,
  OverlineLabel,
  PageHeading,
  SupportingText,
} from "@/components/ui/Typography";
import { useSystemStatus } from "@/hooks/useSystemStatus";
import { apiClient } from "@/lib/api";

export function SettingsView() {
  const { health, loading, backendReachable, error, refresh } = useSystemStatus();
  const [churnWindowDays, setChurnWindowDays] = useState("90");
  const [discountThresholdPct, setDiscountThresholdPct] = useState("15");
  const [currency, setCurrency] = useState("INR");

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <OverlineLabel>Workspace</OverlineLabel>
            <Badge variant="neutral">Single Workspace • No Auth</Badge>
          </div>
          <PageHeading className="mt-1">Settings &amp; Diagnostics</PageHeading>
          <SupportingText className="mt-1">
            Inspect live backend connectivity, non-secret Groq provider status,
            and upcoming workspace calculation threshold controls.
          </SupportingText>
        </div>

        <Button
          variant="outline"
          size="sm"
          loading={loading}
          leftIcon={<RefreshCw className="h-3.5 w-3.5" />}
          onClick={() => void refresh()}
        >
          Refresh Diagnostics
        </Button>
      </div>

      {error && (
        <ErrorState
          title="Diagnostics check failed"
          message={error}
          onRetry={() => void refresh()}
        />
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Live Backend Diagnostics */}
        <Card className="p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-border-subtle pb-3">
            <div className="flex items-center gap-2">
              <Server className="h-4 w-4 text-ink" />
              <CardHeading>Backend &amp; Provider Diagnostics</CardHeading>
            </div>
            <Badge variant={backendReachable ? "success" : "critical"} dot>
              {backendReachable ? "Connected" : "Offline"}
            </Badge>
          </div>

          <dl className="space-y-2.5 text-xs">
            <div className="flex justify-between gap-4">
              <dt className="text-text-secondary">API Base URL</dt>
              <dd className="font-mono text-ink">{apiClient.getBaseUrl()}</dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-text-secondary">SQLite Database</dt>
              <dd className="font-mono text-ink">
                {health?.database.detail || "Unavailable"}
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-text-secondary">Groq Provider Status</dt>
              <dd className="font-mono text-ink">
                {health?.groq.status || "Unknown"}
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-text-secondary">Configured Groq Model</dt>
              <dd className="font-mono text-ink">
                {health?.groq.model || "Not configured"}
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-text-secondary">Groq API Key Exposure</dt>
              <dd className="font-mono text-text-signal">
                Backend-only (never exposed)
              </dd>
            </div>
          </dl>
        </Card>

        {/* Workspace Preferences (Phase 4+ persistence) */}
        <Card className="p-5 space-y-4">
          <div className="flex items-center justify-between border-b border-border-subtle pb-3">
            <CardHeading>Workspace Analytical Thresholds</CardHeading>
            <Badge variant="neutral">Server-Managed Defaults</Badge>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <TextInput
              label="Churn Window (Days)"
              type="number"
              min={30}
              max={180}
              value={churnWindowDays}
              onChange={(e) => setChurnWindowDays(e.target.value)}
              helperText="Default: 90 days"
            />
            <TextInput
              label="Discount Leakage Threshold (%)"
              type="number"
              min={5}
              max={50}
              value={discountThresholdPct}
              onChange={(e) => setDiscountThresholdPct(e.target.value)}
              helperText="Default: 15%"
            />
          </div>

          <Select
            label="Primary Currency Display"
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            options={[
              { value: "INR", label: "INR (₹) — Sample Dataset Currency" },
            ]}
          />

          <div className="flex justify-end border-t border-border-subtle pt-3">
            <Button
              variant="secondary"
              size="sm"
              disabled
              title="Thresholds are passed dynamically per Analytics and ML request"
            >
              Configured via Analytics &amp; ML Views
            </Button>
          </div>
        </Card>
      </div>

      <InfoCard
        eyebrow="Security & Access Model"
        title="No Login / No Frontend Secrets"
        description="ProfitPilot AI MVP operates as a single-workspace environment without user accounts or login screens. GROQ_API_KEY remains strictly isolated on the FastAPI backend."
        icon={<ShieldCheck className="h-4 w-4" />}
      />
    </div>
  );
}
