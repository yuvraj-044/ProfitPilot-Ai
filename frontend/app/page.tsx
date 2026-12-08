"use client";

import { AppShell } from "@/components/AppShell";
import { DatasetStatusPanel } from "@/features/foundation/DatasetStatusPanel";
import { useSystemStatus } from "@/hooks/useSystemStatus";

export default function HomePage() {
  const status = useSystemStatus();

  return (
    <AppShell backendReachable={status.backendReachable}>
      <div className="space-y-6">
        {/* Business Intelligence Welcome Header */}
        <section className="rounded border border-border-default bg-surface-secondary p-6">
          <p className="font-mono text-xs uppercase tracking-wider text-text-secondary">
            Editorial Industrial Intelligence
          </p>
          <h1 className="mt-1 font-display text-4xl text-ink">
            Welcome to ProfitPilot AI
          </h1>
          <p className="mt-2 max-w-3xl text-sm leading-relaxed text-text-secondary sm:text-base">
            This workspace is the Phase 1 foundation for deterministic Python
            business analytics, SQLite metadata persistence, and Groq-backed AI
            decision intelligence. Verify backend connectivity and sample dataset
            readiness below before analytical modules are enabled in Phase 2.
          </p>
        </section>

        {/* Live API Connectivity & Sample Dataset Status */}
        <DatasetStatusPanel status={status} />

        {/* Future Module Placeholders */}
        <section className="rounded border border-border-subtle bg-surface-secondary/60 p-5">
          <h2 className="font-mono text-xs font-medium uppercase tracking-wider text-text-secondary">
            Upcoming Platform Modules
          </h2>
          <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {[
              {
                name: "KPI & Leakage Engine",
                detail: "Deterministic Pandas margin, discount, and revenue analytics.",
              },
              {
                name: "Customer & Inventory ML",
                detail: "Scikit-learn segmentation, churn risk, and stock diagnostics.",
              },
              {
                name: "Groq AI Copilot",
                detail: "Tool-calling intelligence grounded in Python calculations.",
              },
              {
                name: "Action Centre & Simulator",
                detail: "Initiative tracking and parameter-driven what-if modeling.",
              },
            ].map((mod) => (
              <div
                key={mod.name}
                className="rounded border border-border-subtle bg-canvas p-3.5"
              >
                <p className="text-sm font-semibold text-ink">{mod.name}</p>
                <p className="mt-1 text-xs text-text-secondary">{mod.detail}</p>
              </div>
            ))}
          </div>
        </section>
      </div>
    </AppShell>
  );
}
