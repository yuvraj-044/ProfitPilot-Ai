"use client";

import { useState } from "react";
import {
  Activity,
  BarChart3,
  Bot,
  CheckSquare,
  Database,
  LayoutDashboard,
  Menu,
  Package,
  SlidersHorizontal,
  TrendingDown,
  Users,
  Briefcase,
  X,
} from "lucide-react";

interface NavModule {
  id: string;
  label: string;
  phase: string;
  active?: boolean;
  icon: React.ComponentType<{ className?: string }>;
}

const NAV_MODULES: NavModule[] = [
  {
    id: "foundation",
    label: "Workspace Foundation",
    phase: "Phase 1",
    active: true,
    icon: LayoutDashboard,
  },
  {
    id: "performance",
    label: "Performance KPIs",
    phase: "Phase 2",
    icon: BarChart3,
  },
  {
    id: "leakage",
    label: "Revenue Leakage",
    phase: "Phase 2",
    icon: TrendingDown,
  },
  {
    id: "customers",
    label: "Customer Intelligence",
    phase: "Phase 2",
    icon: Users,
  },
  {
    id: "inventory",
    label: "Inventory Intelligence",
    phase: "Phase 2",
    icon: Package,
  },
  {
    id: "workforce",
    label: "Workforce Intelligence",
    phase: "Phase 2",
    icon: Briefcase,
  },
  {
    id: "copilot",
    label: "AI Copilot (Groq)",
    phase: "Phase 3",
    icon: Bot,
  },
  {
    id: "actions",
    label: "Action Centre",
    phase: "Phase 4",
    icon: CheckSquare,
  },
  {
    id: "simulator",
    label: "Growth Simulator",
    phase: "Phase 5",
    icon: SlidersHorizontal,
  },
];

interface AppShellProps {
  children: React.ReactNode;
  backendReachable: boolean;
}

export function AppShell({ children, backendReachable }: AppShellProps) {
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const navContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <div className="mb-6 border-b border-border-subtle pb-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded border border-ink bg-signal text-text-signal">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <p className="font-display text-xl leading-tight text-ink">
                ProfitPilot AI
              </p>
              <p className="font-mono text-[11px] uppercase tracking-wider text-text-secondary">
                Phase 1 Foundation
              </p>
            </div>
          </div>
        </div>

        <p className="mb-2 px-2 font-mono text-[11px] font-medium uppercase tracking-wider text-text-muted">
          Modules
        </p>

        <nav aria-label="Primary modules" className="space-y-1">
          {NAV_MODULES.map((item) => {
            const Icon = item.icon;
            if (item.active) {
              return (
                <div
                  key={item.id}
                  className="flex items-center justify-between rounded border border-ink bg-surface-secondary px-3 py-2.5 text-sm font-medium text-ink"
                >
                  <span className="flex items-center gap-2.5">
                    <Icon className="h-4 w-4 text-ink" />
                    <span>{item.label}</span>
                  </span>
                  <span className="rounded bg-signal px-1.5 py-0.5 font-mono text-[10px] font-semibold text-text-signal">
                    ACTIVE
                  </span>
                </div>
              );
            }

            return (
              <button
                key={item.id}
                type="button"
                disabled
                aria-disabled="true"
                title={`${item.label} will be enabled in ${item.phase}`}
                className="flex w-full cursor-not-allowed items-center justify-between rounded px-3 py-2 text-left text-sm text-text-muted transition-colors hover:bg-surface-secondary/60"
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </span>
                <span className="rounded border border-border-subtle px-1.5 py-0.5 font-mono text-[10px]">
                  {item.phase}
                </span>
              </button>
            );
          })}
        </nav>
      </div>

      <div className="mt-6 rounded border border-border-subtle bg-surface-secondary p-3">
        <div className="flex items-center gap-2">
          <Database className="h-4 w-4 text-text-secondary" />
          <span className="font-mono text-xs font-medium text-ink">
            Single Workspace
          </span>
        </div>
        <p className="mt-1 text-xs text-text-secondary">
          Direct workspace access enabled. No authentication required.
        </p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-canvas text-ink">
      {/* Mobile Header */}
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-border-subtle bg-canvas/95 px-4 backdrop-blur lg:hidden">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded border border-ink bg-signal text-text-signal">
            <Activity className="h-4 w-4" />
          </div>
          <span className="font-display text-lg text-ink">ProfitPilot AI</span>
        </div>
        <button
          type="button"
          onClick={() => setMobileNavOpen((prev) => !prev)}
          aria-label={mobileNavOpen ? "Close navigation menu" : "Open navigation menu"}
          className="rounded border border-border-default bg-surface-secondary p-2 text-ink"
        >
          {mobileNavOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>
      </header>

      {/* Mobile Drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div
            className="fixed inset-0 bg-ink/30"
            onClick={() => setMobileNavOpen(false)}
          />
          <aside className="relative z-50 h-full w-72 border-r border-border-default bg-canvas">
            {navContent}
          </aside>
        </div>
      )}

      <div className="mx-auto flex max-w-[1440px]">
        {/* Desktop Sidebar */}
        <aside className="hidden min-h-screen w-72 shrink-0 border-r border-border-subtle bg-canvas lg:block">
          {navContent}
        </aside>

        {/* Main Content */}
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="hidden h-16 items-center justify-between border-b border-border-subtle px-8 lg:flex">
            <div>
              <p className="font-mono text-xs uppercase tracking-wider text-text-secondary">
                Business Growth &amp; Decision Intelligence
              </p>
            </div>
            <div className="flex items-center gap-3">
              <span
                className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 font-mono text-xs ${
                  backendReachable
                    ? "border-ink bg-signal/25 text-text-signal"
                    : "border-alert bg-alert/15 text-text-alert"
                }`}
              >
                <span
                  className={`h-2 w-2 rounded-full ${
                    backendReachable ? "bg-text-signal" : "bg-alert"
                  }`}
                />
                {backendReachable ? "API Connected" : "API Disconnected"}
              </span>
            </div>
          </header>

          <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}
