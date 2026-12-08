import type { ComponentType } from "react";
import {
  BarChart3,
  Bot,
  Briefcase,
  CheckSquare,
  ClipboardList,
  Database,
  FileText,
  LayoutDashboard,
  Package,
  Settings,
  SlidersHorizontal,
  Users,
} from "lucide-react";

export type NavSectionGroup =
  | "Overview"
  | "Intelligence"
  | "Decision & Action"
  | "Workspace";

export type ModuleId =
  | "dashboard"
  | "brief"
  | "data-centre"
  | "revenue"
  | "customers"
  | "inventory"
  | "workforce"
  | "copilot"
  | "actions"
  | "simulator"
  | "reports"
  | "settings";

export interface NavItemConfig {
  id: ModuleId;
  label: string;
  shortLabel: string;
  group: NavSectionGroup;
  phase: string;
  description: string;
  icon: ComponentType<{ className?: string }>;
}

export const NAV_GROUPS: NavSectionGroup[] = [
  "Overview",
  "Intelligence",
  "Decision & Action",
  "Workspace",
];

export const NAV_ITEMS: NavItemConfig[] = [
  {
    id: "dashboard",
    label: "Main Dashboard",
    shortLabel: "Dashboard",
    group: "Overview",
    phase: "Preview",
    description:
      "Executive overview shell with metric slots, chart layouts, and design system showcase.",
    icon: LayoutDashboard,
  },
  {
    id: "brief",
    label: "Business Brief",
    shortLabel: "Brief",
    group: "Overview",
    phase: "Phase 5",
    description:
      "Curated executive narrative combining deterministic KPI changes with Groq-synthesized commentary.",
    icon: FileText,
  },
  {
    id: "data-centre",
    label: "Data Centre",
    shortLabel: "Data",
    group: "Overview",
    phase: "Phase 1 Live",
    description:
      "Live sample dataset verification, schema quality indicators, bounded CSV preview, and SQLite registration.",
    icon: Database,
  },
  {
    id: "revenue",
    label: "Revenue Intelligence",
    shortLabel: "Revenue",
    group: "Intelligence",
    phase: "Phase 5",
    description:
      "Margin analysis, discount leakage detection, pricing variance, and channel contribution.",
    icon: BarChart3,
  },
  {
    id: "customers",
    label: "Customer Intelligence",
    shortLabel: "Customers",
    group: "Intelligence",
    phase: "Phase 5",
    description:
      "RFM segmentation, cohort retention, lifetime value, and predictive churn risk scoring.",
    icon: Users,
  },
  {
    id: "inventory",
    label: "Inventory Intelligence",
    shortLabel: "Inventory",
    group: "Intelligence",
    phase: "Phase 5",
    description:
      "Stock turnover, days on hand, reorder alerts, ABC Pareto classification, and GMROI.",
    icon: Package,
  },
  {
    id: "workforce",
    label: "Workforce Intelligence",
    shortLabel: "Workforce",
    group: "Intelligence",
    phase: "Phase 5",
    description:
      "Employee productivity, target attainment, and labor hours per order efficiency.",
    icon: Briefcase,
  },
  {
    id: "copilot",
    label: "AI Copilot",
    shortLabel: "Copilot",
    group: "Decision & Action",
    phase: "Phase 6",
    description:
      "Groq-powered orchestrator and 6 specialist agents grounded in Python calculation tools.",
    icon: Bot,
  },
  {
    id: "actions",
    label: "Business Action Centre",
    shortLabel: "Actions",
    group: "Decision & Action",
    phase: "Phase 7",
    description:
      "Trackable initiatives linked directly to insights with owner assignment and impact verification.",
    icon: CheckSquare,
  },
  {
    id: "simulator",
    label: "Growth Simulator",
    shortLabel: "Simulator",
    group: "Decision & Action",
    phase: "Phase 8",
    description:
      "Interactive lever modeling across price, volume, discounts, churn, and operating costs.",
    icon: SlidersHorizontal,
  },
  {
    id: "reports",
    label: "Reports",
    shortLabel: "Reports",
    group: "Workspace",
    phase: "Phase 8",
    description:
      "Exportable executive summaries, calculation audit trails, and periodic board briefings.",
    icon: ClipboardList,
  },
  {
    id: "settings",
    label: "Settings",
    shortLabel: "Settings",
    group: "Workspace",
    phase: "Phase 4+",
    description:
      "Workspace thresholds, currency display preferences, and backend provider diagnostics.",
    icon: Settings,
  },
];

export const MOBILE_PRIMARY_IDS: ModuleId[] = [
  "dashboard",
  "data-centre",
  "revenue",
  "copilot",
];
