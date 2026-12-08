import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

export type BadgeVariant =
  | "success"
  | "warning"
  | "critical"
  | "informational"
  | "neutral";

interface BadgeProps {
  variant?: BadgeVariant;
  children: ReactNode;
  dot?: boolean;
  className?: string;
}

const BADGE_CLASSES: Record<BadgeVariant, string> = {
  success:
    "border-[var(--status-success-border)] bg-[var(--status-success-bg)] text-text-signal",
  warning:
    "border-[var(--status-warning-border)] bg-[var(--status-warning-bg)] text-text-warning",
  critical:
    "border-[var(--status-critical-border)] bg-[var(--status-critical-bg)] text-text-alert",
  informational:
    "border-[var(--status-info-border)] bg-[var(--status-info-bg)] text-text-plum",
  neutral:
    "border-border-default bg-surface-secondary text-text-secondary",
};

const DOT_CLASSES: Record<BadgeVariant, string> = {
  success: "bg-text-signal",
  warning: "bg-[#b87b00]",
  critical: "bg-alert",
  informational: "bg-accent",
  neutral: "bg-text-muted",
};

export function Badge({
  variant = "neutral",
  children,
  dot = false,
  className,
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-sm border px-2 py-0.5 font-mono text-[11px] font-medium tracking-wide",
        BADGE_CLASSES[variant],
        className
      )}
    >
      {dot && (
        <span
          aria-hidden="true"
          className={cn("h-1.5 w-1.5 rounded-full", DOT_CLASSES[variant])}
        />
      )}
      {children}
    </span>
  );
}
