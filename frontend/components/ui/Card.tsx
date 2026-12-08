import type { ReactNode } from "react";

import { Badge, type BadgeVariant } from "@/components/ui/Badge";
import { CardHeading, OverlineLabel, SupportingText } from "@/components/ui/Typography";
import { cn } from "@/lib/utils";

interface BaseCardProps {
  children: ReactNode;
  className?: string;
}

export function Card({ children, className }: BaseCardProps) {
  return (
    <div
      className={cn(
        "rounded-md border border-border-default bg-surface-elevated shadow-subtle",
        className
      )}
    >
      {children}
    </div>
  );
}

export interface MetricCardProps {
  label: string;
  value: string;
  statusLabel?: string;
  statusVariant?: BadgeVariant;
  helperText?: string;
  icon?: ReactNode;
  accentTone?: "default" | "lime" | "coral" | "plum";
  className?: string;
}

const METRIC_TOP_BAR: Record<NonNullable<MetricCardProps["accentTone"]>, string> = {
  default: "border-t-2 border-t-ink",
  lime: "border-t-2 border-t-signal",
  coral: "border-t-2 border-t-alert",
  plum: "border-t-2 border-t-accent",
};

export function MetricCard({
  label,
  value,
  statusLabel,
  statusVariant = "neutral",
  helperText,
  icon,
  accentTone = "default",
  className,
}: MetricCardProps) {
  return (
    <Card className={cn("p-4 sm:p-5", METRIC_TOP_BAR[accentTone], className)}>
      <div className="flex items-start justify-between gap-3">
        <OverlineLabel>{label}</OverlineLabel>
        {icon && <span className="text-text-secondary">{icon}</span>}
      </div>
      <div className="mt-3 flex flex-wrap items-baseline justify-between gap-2">
        <p className="font-heading text-2xl font-semibold tracking-tight tabular-nums text-ink">
          {value}
        </p>
        {statusLabel && <Badge variant={statusVariant}>{statusLabel}</Badge>}
      </div>
      {helperText && (
        <SupportingText className="mt-2">{helperText}</SupportingText>
      )}
    </Card>
  );
}

export interface ChartCardProps {
  title: string;
  subtitle?: string;
  badge?: ReactNode;
  headerAction?: ReactNode;
  footer?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function ChartCard({
  title,
  subtitle,
  badge,
  headerAction,
  footer,
  children,
  className,
}: ChartCardProps) {
  return (
    <Card className={cn("flex flex-col overflow-hidden", className)}>
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border-subtle px-5 py-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <CardHeading>{title}</CardHeading>
            {badge}
          </div>
          {subtitle && (
            <SupportingText className="mt-0.5">{subtitle}</SupportingText>
          )}
        </div>
        {headerAction && <div className="shrink-0">{headerAction}</div>}
      </div>
      <div className="flex-1 p-4 sm:p-5">{children}</div>
      {footer && (
        <div className="border-t border-border-subtle bg-surface-secondary/50 px-5 py-2.5 text-xs text-text-secondary">
          {footer}
        </div>
      )}
    </Card>
  );
}

export interface InsightCardProps {
  title: string;
  summary: string;
  category: string;
  severity: "high" | "medium" | "low" | "info";
  sourceLabel?: string;
  action?: ReactNode;
  className?: string;
}

const INSIGHT_SEVERITY_MAP: Record<
  InsightCardProps["severity"],
  { variant: BadgeVariant; label: string; border: string }
> = {
  high: { variant: "critical", label: "High Severity", border: "border-l-4 border-l-alert" },
  medium: { variant: "warning", label: "Medium Severity", border: "border-l-4 border-l-[#D49B27]" },
  low: { variant: "success", label: "Opportunity", border: "border-l-4 border-l-[#7DA83B]" },
  info: { variant: "informational", label: "Observation", border: "border-l-4 border-l-accent" },
};

export function InsightCard({
  title,
  summary,
  category,
  severity,
  sourceLabel,
  action,
  className,
}: InsightCardProps) {
  const sev = INSIGHT_SEVERITY_MAP[severity];
  return (
    <Card className={cn("p-4 sm:p-5", sev.border, className)}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <OverlineLabel>{category}</OverlineLabel>
        <Badge variant={sev.variant}>{sev.label}</Badge>
      </div>
      <CardHeading className="mt-2.5">{title}</CardHeading>
      <SupportingText className="mt-1.5">{summary}</SupportingText>
      {(sourceLabel || action) && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-border-subtle pt-3">
          {sourceLabel ? (
            <span className="font-mono text-[11px] text-text-muted">
              {sourceLabel}
            </span>
          ) : (
            <span />
          )}
          {action}
        </div>
      )}
    </Card>
  );
}

export interface InfoCardProps {
  title: string;
  description: string;
  eyebrow?: string;
  icon?: ReactNode;
  meta?: ReactNode;
  className?: string;
}

export function InfoCard({
  title,
  description,
  eyebrow,
  icon,
  meta,
  className,
}: InfoCardProps) {
  return (
    <Card className={cn("bg-surface-secondary/60 p-4 sm:p-5", className)}>
      <div className="flex items-start justify-between gap-3">
        <div>
          {eyebrow && <OverlineLabel className="mb-1">{eyebrow}</OverlineLabel>}
          <CardHeading>{title}</CardHeading>
        </div>
        {icon && (
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-border-default bg-surface-elevated text-ink">
            {icon}
          </span>
        )}
      </div>
      <SupportingText className="mt-2">{description}</SupportingText>
      {meta && <div className="mt-3 pt-3 border-t border-border-subtle">{meta}</div>}
    </Card>
  );
}

export interface FeatureCardProps {
  title: string;
  description: string;
  phaseLabel: string;
  icon?: ReactNode;
  status?: "active" | "upcoming";
  onClick?: () => void;
  className?: string;
}

export function FeatureCard({
  title,
  description,
  phaseLabel,
  icon,
  status = "upcoming",
  onClick,
  className,
}: FeatureCardProps) {
  const inner = (
    <>
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-ink">
          {icon}
          <CardHeading className="text-[15px]">{title}</CardHeading>
        </div>
        <Badge variant={status === "active" ? "success" : "neutral"}>
          {phaseLabel}
        </Badge>
      </div>
      <SupportingText className="mt-2">{description}</SupportingText>
    </>
  );

  if (onClick) {
    return (
      <button
        type="button"
        onClick={onClick}
        className={cn(
          "w-full rounded-md border border-border-default bg-surface-elevated p-4 text-left shadow-subtle transition-colors duration-150 hover:border-ink hover:bg-surface-secondary/60",
          className
        )}
      >
        {inner}
      </button>
    );
  }

  return <Card className={cn("p-4", className)}>{inner}</Card>;
}
