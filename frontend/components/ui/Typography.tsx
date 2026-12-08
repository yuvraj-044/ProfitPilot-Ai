import type { ReactNode } from "react";
import { cn } from "@/lib/utils";

interface TextProps {
  children: ReactNode;
  className?: string;
}

export function DisplayHeading({ children, className }: TextProps) {
  return (
    <h1
      className={cn(
        "font-display text-3xl sm:text-4xl lg:text-[2.75rem] leading-[1.08] tracking-[-0.02em] text-ink",
        className
      )}
    >
      {children}
    </h1>
  );
}

export function PageHeading({ children, className }: TextProps) {
  return (
    <h1
      className={cn(
        "font-heading text-2xl sm:text-[1.75rem] font-semibold leading-[1.2] tracking-[-0.02em] text-ink",
        className
      )}
    >
      {children}
    </h1>
  );
}

export function SectionHeading({ children, className }: TextProps) {
  return (
    <h2
      className={cn(
        "font-heading text-lg sm:text-xl font-semibold leading-[1.3] tracking-[-0.015em] text-ink",
        className
      )}
    >
      {children}
    </h2>
  );
}

export function CardHeading({ children, className }: TextProps) {
  return (
    <h3
      className={cn(
        "font-heading text-base font-semibold leading-[1.35] tracking-[-0.01em] text-ink",
        className
      )}
    >
      {children}
    </h3>
  );
}

export function BodyText({ children, className }: TextProps) {
  return (
    <p className={cn("text-[15px] leading-[1.6] text-ink", className)}>
      {children}
    </p>
  );
}

export function SupportingText({ children, className }: TextProps) {
  return (
    <p className={cn("text-[13px] leading-[1.5] text-text-secondary", className)}>
      {children}
    </p>
  );
}

export function OverlineLabel({ children, className }: TextProps) {
  return (
    <span
      className={cn(
        "inline-block font-mono text-[11px] font-semibold uppercase tracking-[0.1em] text-text-secondary",
        className
      )}
    >
      {children}
    </span>
  );
}

export function DataValue({ children, className }: TextProps) {
  return (
    <span
      className={cn(
        "font-heading text-2xl sm:text-[1.75rem] font-semibold leading-[1.1] tracking-[-0.02em] tabular-nums text-ink",
        className
      )}
    >
      {children}
    </span>
  );
}
