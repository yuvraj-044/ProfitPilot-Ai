"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  Bell,
  Building2,
  CheckCircle2,
  ChevronDown,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  RefreshCw,
  Server,
  ShieldCheck,
  X,
} from "lucide-react";

import { DatasetStatusIndicator } from "@/components/bi/BusinessIntelligence";
import {
  Breadcrumbs,
  DropdownMenu,
  SidebarNavItem,
} from "@/components/navigation/Navigation";
import {
  MOBILE_PRIMARY_IDS,
  NAV_GROUPS,
  NAV_ITEMS,
  type ModuleId,
} from "@/components/shell/navConfig";
import { Badge } from "@/components/ui/Badge";
import { IconButton } from "@/components/ui/Button";
import { BrandMark } from "@/components/ui/BrandMark";
import type { SystemStatusState } from "@/hooks/useSystemStatus";
import { motionTokens } from "@/lib/design-tokens";
import { cn } from "@/lib/utils";

interface WorkspaceShellProps {
  activeModule: ModuleId;
  onSelectModule: (id: ModuleId) => void;
  status: SystemStatusState;
  children: ReactNode;
}

export function WorkspaceShell({
  activeModule,
  onSelectModule,
  status,
  children,
}: WorkspaceShellProps) {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const drawerCloseRef = useRef<HTMLButtonElement>(null);

  const currentItem =
    NAV_ITEMS.find((item) => item.id === activeModule) ?? NAV_ITEMS[0];

  useEffect(() => {
    if (!mobileDrawerOpen) return;
    const timer = window.setTimeout(() => drawerCloseRef.current?.focus(), 20);
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setMobileDrawerOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.clearTimeout(timer);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [mobileDrawerOpen]);

  const handleSelect = (id: ModuleId) => {
    onSelectModule(id);
    setMobileDrawerOpen(false);
  };

  const renderNavGroups = (collapsed: boolean) => (
    <div className="space-y-5">
      {NAV_GROUPS.map((group) => {
        const items = NAV_ITEMS.filter((i) => i.group === group);
        return (
          <div key={group} className="space-y-1">
            {!collapsed && (
              <p className="px-3 pb-1 font-mono text-[10px] font-semibold uppercase tracking-[0.12em] text-text-muted">
                {group}
              </p>
            )}
            <div className="space-y-0.5">
              {items.map((item) => {
                const Icon = item.icon;
                return (
                  <SidebarNavItem
                    key={item.id}
                    label={item.label}
                    icon={<Icon className="h-4 w-4" />}
                    active={activeModule === item.id}
                    collapsed={collapsed}
                    badgeText={
                      item.id === "data-centre"
                        ? "Live"
                        : item.id === "dashboard"
                          ? "P2"
                          : undefined
                    }
                    onClick={() => handleSelect(item.id)}
                  />
                );
              })}
            </div>
          </div>
        );
      })}
    </div>
  );

  const notificationItems = [
    {
      id: "backend",
      label: status.backendReachable
        ? "FastAPI Backend Connected"
        : "FastAPI Backend Offline",
      description: status.health
        ? `Version ${status.health.application.version} • ${status.health.application.environment}`
        : "Start uvicorn on port 8000 to sync live status",
      icon: <Server className="h-3.5 w-3.5" />,
      onSelect: () => void status.refresh(),
    },
    {
      id: "dataset",
      label: status.sampleSummary?.available
        ? "Sample Retail CSV Verified"
        : "Sample CSV Pending",
      description: status.sampleSummary?.available
        ? `${status.sampleSummary.row_count.toLocaleString()} rows • ${status.sampleSummary.registered_in_db ? "Registered in SQLite" : "Not yet registered"}`
        : "Inspect status in Data Centre",
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
      onSelect: () => handleSelect("data-centre"),
    },
    {
      id: "groq",
      label: `Groq Config: ${status.health?.groq.status ?? "unknown"}`,
      description:
        status.health?.groq.message ||
        "Backend-only provider configuration check",
      icon: <ShieldCheck className="h-3.5 w-3.5" />,
      onSelect: () => handleSelect("settings"),
    },
  ];

  const workspaceItems = [
    {
      id: "workspace-info",
      label: "Local Retail Workspace",
      description: "Single-workspace MVP • No authentication required",
      icon: <Building2 className="h-3.5 w-3.5" />,
      onSelect: () => handleSelect("dashboard"),
    },
    {
      id: "refresh-api",
      label: "Refresh System Status",
      description: "Re-check FastAPI health and dataset registration",
      icon: <RefreshCw className="h-3.5 w-3.5" />,
      onSelect: () => void status.refresh(),
    },
    {
      id: "open-data-centre",
      label: "Open Data Centre",
      description: "Inspect sample CSV validation and preview rows",
      icon: <CheckCircle2 className="h-3.5 w-3.5" />,
      onSelect: () => handleSelect("data-centre"),
    },
  ];

  return (
    <div className="min-h-screen bg-canvas text-ink">
      {/* Skip to main content for keyboard users */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-toast focus:rounded-md focus:border focus:border-ink focus:bg-signal focus:px-3 focus:py-2 focus:text-xs focus:font-semibold focus:text-text-signal"
      >
        Skip to main content
      </a>

      {/* Mobile Header */}
      <header className="sticky top-0 z-topbar flex h-14 items-center justify-between border-b border-border-subtle bg-canvas px-4 lg:hidden">
        <BrandMark />
        <div className="flex items-center gap-2">
          <Badge variant={status.backendReachable ? "success" : "critical"} dot>
            {status.backendReachable ? "API Live" : "Offline"}
          </Badge>
          <IconButton
            aria-label={mobileDrawerOpen ? "Close navigation" : "Open navigation"}
            icon={
              mobileDrawerOpen ? (
                <X className="h-4 w-4" />
              ) : (
                <Menu className="h-4 w-4" />
              )
            }
            onClick={() => setMobileDrawerOpen((prev) => !prev)}
          />
        </div>
      </header>

      {/* Mobile Navigation Drawer */}
      <AnimatePresence>
        {mobileDrawerOpen && (
          <div className="fixed inset-0 z-drawer lg:hidden" role="dialog" aria-modal="true" aria-label="Workspace navigation">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: motionTokens.durations.fast }}
              className="fixed inset-0 bg-ink/40"
              onClick={() => setMobileDrawerOpen(false)}
            />
            <motion.aside
              initial={{ x: -280 }}
              animate={{ x: 0 }}
              exit={{ x: -280 }}
              transition={{
                duration: motionTokens.durations.normal,
                ease: motionTokens.ease,
              }}
              className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col justify-between overflow-y-auto border-r border-ink bg-canvas p-4 shadow-md"
            >
              <div>
                <div className="mb-5 flex items-center justify-between border-b border-border-subtle pb-4">
                  <BrandMark />
                  <IconButton
                    ref={drawerCloseRef}
                    aria-label="Close navigation menu"
                    variant="ghost"
                    size="sm"
                    icon={<X className="h-4 w-4" />}
                    onClick={() => setMobileDrawerOpen(false)}
                  />
                </div>
                {renderNavGroups(false)}
              </div>

              <div className="mt-6 rounded-md border border-border-default bg-surface-secondary p-3 text-xs text-text-secondary">
                <p className="font-heading font-semibold text-ink">
                  Single Workspace Mode
                </p>
                <p className="mt-1">
                  Direct workspace access enabled without login.
                </p>
              </div>
            </motion.aside>
          </div>
        )}
      </AnimatePresence>

      <div className="mx-auto flex max-w-workspace">
        {/* Desktop Collapsible Sidebar */}
        <motion.aside
          initial={false}
          animate={{ width: sidebarCollapsed ? 76 : 264 }}
          transition={{
            duration: motionTokens.durations.normal,
            ease: motionTokens.ease,
          }}
          aria-label="Sidebar navigation"
          className="hidden shrink-0 border-r border-border-subtle bg-canvas lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:justify-between lg:overflow-y-auto"
        >
          <div className="p-3.5">
            <div
              className={cn(
                "mb-5 flex items-center border-b border-border-subtle pb-4",
                sidebarCollapsed ? "justify-center" : "justify-between gap-2"
              )}
            >
              <BrandMark compact={sidebarCollapsed} />
              {!sidebarCollapsed && (
                <IconButton
                  aria-label="Collapse sidebar"
                  variant="ghost"
                  size="sm"
                  icon={<PanelLeftClose className="h-4 w-4" />}
                  onClick={() => setSidebarCollapsed(true)}
                />
              )}
            </div>

            {sidebarCollapsed && (
              <div className="mb-4 flex justify-center">
                <IconButton
                  aria-label="Expand sidebar"
                  variant="outline"
                  size="sm"
                  icon={<PanelLeftOpen className="h-4 w-4" />}
                  onClick={() => setSidebarCollapsed(false)}
                />
              </div>
            )}

            {renderNavGroups(sidebarCollapsed)}
          </div>

          <div className="border-t border-border-subtle p-3.5">
            {sidebarCollapsed ? (
              <div
                title="Local Workspace (No Auth)"
                className="flex justify-center"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-md border border-border-default bg-surface-secondary text-ink">
                  <Building2 className="h-4 w-4" />
                </span>
              </div>
            ) : (
              <div className="rounded-md border border-border-default bg-surface-secondary/75 p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-heading text-xs font-semibold text-ink">
                    Single Workspace
                  </span>
                  <Badge variant="neutral">MVP</Badge>
                </div>
                <p className="mt-1 text-[11px] leading-relaxed text-text-secondary">
                  Direct access workspace. Python calculates metrics; Groq stays
                  backend-only.
                </p>
              </div>
            )}
          </div>
        </motion.aside>

        {/* Right Main Column */}
        <div className="flex min-w-0 flex-1 flex-col pb-20 lg:pb-0">
          {/* Desktop / Tablet Topbar */}
          <header className="sticky top-14 z-sticky border-b border-border-subtle bg-canvas lg:top-0">
            <div className="flex min-h-[64px] flex-wrap items-center justify-between gap-3 px-4 py-2.5 sm:px-6 lg:px-8">
              <div className="min-w-0">
                <Breadcrumbs
                  items={[
                    {
                      label: "ProfitPilot AI",
                      onClick: () => handleSelect("dashboard"),
                    },
                    { label: currentItem.group },
                    { label: currentItem.label },
                  ]}
                />
                <p className="mt-0.5 hidden truncate text-xs text-text-secondary sm:block">
                  {currentItem.description}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2.5">
                <div className="hidden xl:block">
                  <DatasetStatusIndicator
                    backendReachable={status.backendReachable}
                    available={Boolean(status.sampleSummary?.available)}
                    registeredInDb={Boolean(status.sampleSummary?.registered_in_db)}
                    filename={status.sampleSummary?.original_filename}
                    rowCount={status.sampleSummary?.row_count}
                  />
                </div>

                {/* Notifications Dropdown */}
                <DropdownMenu
                  triggerLabel="System notifications"
                  items={notificationItems}
                  trigger={
                    <span className="relative inline-flex h-9 w-9 items-center justify-center rounded-md border border-border-default bg-surface-elevated text-ink transition-colors hover:border-ink hover:bg-surface-secondary">
                      <Bell className="h-4 w-4" />
                      <span
                        aria-hidden="true"
                        className={cn(
                          "absolute right-2 top-2 h-1.5 w-1.5 rounded-full",
                          status.backendReachable ? "bg-[#7DA83B]" : "bg-alert"
                        )}
                      />
                    </span>
                  }
                />

                {/* Workspace Identity Area (No Auth) */}
                <DropdownMenu
                  triggerLabel="Workspace identity menu"
                  items={workspaceItems}
                  trigger={
                    <span className="inline-flex h-9 items-center gap-2 rounded-md border border-border-default bg-surface-elevated px-3 text-xs font-medium text-ink transition-colors hover:border-ink hover:bg-surface-secondary">
                      <span className="flex h-5 w-5 items-center justify-center rounded bg-ink font-mono text-[10px] font-semibold text-signal">
                        PP
                      </span>
                      <span className="hidden sm:inline font-heading font-semibold">
                        Retail Workspace
                      </span>
                      <ChevronDown className="h-3.5 w-3.5 text-text-secondary" />
                    </span>
                  }
                />
              </div>
            </div>
          </header>

          {/* Main Content Area */}
          <main
            id="main-content"
            className="flex-1 px-4 py-5 sm:px-6 sm:py-6 lg:px-8 lg:py-8"
          >
            <AnimatePresence mode="wait">
              <motion.div
                key={activeModule}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -4 }}
                transition={{
                  duration: motionTokens.durations.fast,
                  ease: motionTokens.ease,
                }}
              >
                {children}
              </motion.div>
            </AnimatePresence>
          </main>
        </div>
      </div>

      {/* Mobile Bottom Tab Bar */}
      <nav
        aria-label="Mobile quick navigation"
        className="fixed bottom-0 left-0 right-0 z-topbar flex items-center justify-between border-t border-border-default bg-canvas px-1.5 py-1.5 lg:hidden"
      >
        {MOBILE_PRIMARY_IDS.map((id) => {
          const item = NAV_ITEMS.find((n) => n.id === id);
          if (!item) return null;
          const Icon = item.icon;
          const active = activeModule === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => handleSelect(id)}
              aria-current={active ? "page" : undefined}
              className={cn(
                "flex min-w-0 flex-1 flex-col items-center gap-0.5 rounded-md px-1 py-1 text-[11px] font-medium transition-colors",
                active
                  ? "bg-signal/35 font-semibold text-text-signal"
                  : "text-text-secondary hover:text-ink"
              )}
            >
              <Icon className="h-4 w-4" />
              <span className="truncate">{item.shortLabel}</span>
            </button>
          );
        })}
        <button
          type="button"
          onClick={() => setMobileDrawerOpen(true)}
          className="flex min-w-0 flex-1 flex-col items-center gap-0.5 rounded-md px-1 py-1 text-[11px] font-medium text-text-secondary hover:text-ink"
        >
          <Menu className="h-4 w-4" />
          <span className="truncate">Modules</span>
        </button>
      </nav>
    </div>
  );
}
