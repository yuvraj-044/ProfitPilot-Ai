"use client";

import Link from "next/link";
import { AlertCircle, Database, Info, RotateCcw } from "lucide-react";

import { EmptyState } from "@/components/feedback/Feedback";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import type { InsightCardProps } from "@/components/ui/Card";
import type { BusinessInsightItem } from "@/types/api";

export function mapInsightSeverity(
  severity: BusinessInsightItem["severity"]
): InsightCardProps["severity"] {
  switch (severity) {
    case "critical":
      return "high";
    case "warning":
      return "medium";
    case "positive":
      return "low";
    default:
      return "info";
  }
}

export function AnalyticsNoDatasetState({
  title = "No Active Dataset Selected",
  description = "Activate a validated CSV dataset in Data Management to run deterministic ProfitPilot AI business analytics.",
}: {
  title?: string;
  description?: string;
}) {
  return (
    <EmptyState
      title={title}
      description={description}
      icon={<Database className="h-5 w-5" />}
      action={
        <Link href="/data">
          <Button variant="primary" size="md">
            Go to Data Management
          </Button>
        </Link>
      }
    />
  );
}

export function AnalyticsEmptyFilterState({
  onReset,
}: {
  onReset: () => void;
}) {
  return (
    <EmptyState
      title="No records match the current filters"
      description="Try widening the date window or clearing one or more active dimension filters."
      action={
        <Button
          variant="secondary"
          size="sm"
          onClick={onReset}
          leftIcon={<RotateCcw className="h-3.5 w-3.5" />}
        >
          Reset Filters
        </Button>
      }
    />
  );
}

export function AnalyticsNoticesBanner({
  methodology,
  warnings,
}: {
  methodology?: string | null;
  warnings?: string[];
}) {
  const uniqueWarnings = Array.from(new Set(warnings ?? [])).filter(Boolean);
  if (!methodology && uniqueWarnings.length === 0) {
    return null;
  }

  return (
    <Card className="border-border-subtle bg-surface-secondary/50 p-4 space-y-2.5">
      {methodology && (
        <div className="flex items-start gap-2.5 text-xs text-text-secondary">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-ink" />
          <p>{methodology}</p>
        </div>
      )}
      {uniqueWarnings.length > 0 && (
        <div className="space-y-1.5 border-t border-border-subtle pt-2">
          {uniqueWarnings.map((warning) => (
            <div
              key={warning}
              className="flex items-start gap-2 text-xs text-ink"
            >
              <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#B87D14]" />
              <span>{warning}</span>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
