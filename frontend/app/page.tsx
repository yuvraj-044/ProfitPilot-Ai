"use client";

import { useState } from "react";

import { WorkspaceShell } from "@/components/shell/WorkspaceShell";
import type { ModuleId } from "@/components/shell/navConfig";
import { DashboardPreview } from "@/features/dashboard-preview/DashboardPreview";
import { ModulePreviewPanel } from "@/features/dashboard-preview/ModulePreviewPanel";
import { useSystemStatus } from "@/hooks/useSystemStatus";

export default function HomePage() {
  const [activeModule, setActiveModule] = useState<ModuleId>("dashboard");
  const status = useSystemStatus();

  return (
    <WorkspaceShell
      activeModule={activeModule}
      onSelectModule={setActiveModule}
      status={status}
    >
      {activeModule === "dashboard" ? (
        <DashboardPreview
          status={status}
          onNavigateModule={setActiveModule}
        />
      ) : (
        <ModulePreviewPanel
          moduleId={activeModule}
          status={status}
          onBackToDashboard={() => setActiveModule("dashboard")}
        />
      )}
    </WorkspaceShell>
  );
}
