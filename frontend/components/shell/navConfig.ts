import type { ComponentType } from "react";
import {
  BarChart3,
  Bot,
  CheckSquare,
  Database,
  IndianRupee,
  LayoutDashboard,
  Package,
  Settings,
  SlidersHorizontal,
  Sparkles,
  Users,
} from "lucide-react";

export type NavSectionGroup =
  | "Overview"
  | "Analytics & Operations"
  | "Intelligence & Planning"
  | "Workspace";

export interface NavItemConfig {
  id: string;
  href: string;
  label: string;
  shortLabel: string;
  group: NavSectionGroup;
  phaseBadge?: string;
  description: string;
  icon: ComponentType<{ className?: string }>;
}

export const NAV_GROUPS: NavSectionGroup[] = [
  "Overview",
  "Analytics & Operations",
  "Intelligence & Planning",
  "Workspace",
];

export const NAV_ITEMS: NavItemConfig[] = [
  {
    id: "overview",
    href: "/",
    label: "Executive Overview",
    shortLabel: "Overview",
    group: "Overview",
    description:
      "Business health summary, synthetic sample dataset status, and executive performance layout.",
    icon: LayoutDashboard,
  },
  {
    id: "data",
    href: "/data",
    label: "Data Management",
    shortLabel: "Data",
    group: "Overview",
    phaseBadge: "Live",
    description:
      "Sample retail dataset validation, schema quality diagnostics, bounded preview, and CSV upload intake.",
    icon: Database,
  },
  {
    id: "sales",
    href: "/sales",
    label: "Sales Analytics",
    shortLabel: "Sales",
    group: "Analytics & Operations",
    description:
      "Sales trends, product performance, categories, regions, channels, and customer segments.",
    icon: BarChart3,
  },
  {
    id: "finance",
    href: "/finance",
    label: "Profit & Finance",
    shortLabel: "Finance",
    group: "Analytics & Operations",
    description:
      "Revenue, COGS, gross profit, net profit, operating expenses, margins, and discount analysis.",
    icon: IndianRupee,
  },
  {
    id: "customers",
    href: "/customers",
    label: "Customer Intelligence",
    shortLabel: "Customers",
    group: "Analytics & Operations",
    description:
      "Customer segments, purchasing behaviour, top customers, retention, and churn risk readiness.",
    icon: Users,
  },
  {
    id: "inventory",
    href: "/inventory",
    label: "Inventory & Operations",
    shortLabel: "Operations",
    group: "Analytics & Operations",
    description:
      "Stock indicators, reorder levels, product operations, and employee sales target performance.",
    icon: Package,
  },
  {
    id: "predictions",
    href: "/predictions",
    label: "Predictive Intelligence",
    shortLabel: "Predictions",
    group: "Intelligence & Planning",
    phaseBadge: "ML",
    description:
      "Sales forecasting, customer inactivity risk, anomaly detection, demand prediction, and model registry.",
    icon: Sparkles,
  },
  {
    id: "assistant",
    href: "/assistant",
    label: "AI Business Assistant",
    shortLabel: "Assistant",
    group: "Intelligence & Planning",
    description:
      "Chat workspace prepared for future Groq-powered business intelligence agents.",
    icon: Bot,
  },
  {
    id: "simulator",
    href: "/simulator",
    label: "Growth Simulator",
    shortLabel: "Simulator",
    group: "Intelligence & Planning",
    description:
      "Interactive lever workspace prepared for what-if scenario modeling and comparison.",
    icon: SlidersHorizontal,
  },
  {
    id: "actions",
    href: "/actions",
    label: "Business Action Centre",
    shortLabel: "Actions",
    group: "Intelligence & Planning",
    description:
      "Initiative tracker prepared for recommendation workflows, owners, and KPI verification.",
    icon: CheckSquare,
  },
  {
    id: "settings",
    href: "/settings",
    label: "Settings",
    shortLabel: "Settings",
    group: "Workspace",
    description:
      "Live backend diagnostics, Groq configuration status, and workspace threshold preferences.",
    icon: Settings,
  },
];

export const MOBILE_PRIMARY_HREFS = ["/", "/sales", "/assistant", "/data"] as const;
