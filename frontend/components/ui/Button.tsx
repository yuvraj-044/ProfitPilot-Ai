"use client";

import { forwardRef, type ReactNode } from "react";
import { motion, type HTMLMotionProps } from "framer-motion";
import { Loader2 } from "lucide-react";

import { motionTokens } from "@/lib/design-tokens";
import { cn } from "@/lib/utils";

export type ButtonVariant =
  | "primary"
  | "secondary"
  | "outline"
  | "ghost"
  | "danger";

export type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps extends Omit<HTMLMotionProps<"button">, "children"> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  children?: ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "border border-ink bg-signal text-text-signal hover:brightness-95 active:brightness-90 shadow-subtle",
  secondary:
    "border border-ink bg-ink text-canvas hover:opacity-90 active:opacity-85 shadow-subtle",
  outline:
    "border border-border-strong bg-surface-elevated text-ink hover:bg-surface-secondary active:bg-surface-tertiary",
  ghost:
    "border border-transparent bg-transparent text-ink hover:bg-surface-secondary active:bg-surface-tertiary",
  danger:
    "border border-ink bg-alert text-ink hover:brightness-95 active:brightness-90 shadow-subtle",
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-xs gap-1.5",
  md: "h-10 px-4 text-sm gap-2",
  lg: "h-11 px-5 text-sm gap-2",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  function Button(
    {
      variant = "primary",
      size = "md",
      loading = false,
      disabled,
      leftIcon,
      rightIcon,
      children,
      className,
      type = "button",
      ...props
    },
    ref
  ) {
    const isDisabled = Boolean(disabled || loading);

    return (
      <motion.button
        ref={ref}
        type={type}
        disabled={isDisabled}
        aria-busy={loading || undefined}
        whileTap={isDisabled ? undefined : { scale: 0.985 }}
        transition={{ duration: motionTokens.durations.instant }}
        className={cn(
          "inline-flex items-center justify-center rounded-md font-heading font-semibold transition-colors duration-150 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink disabled:cursor-not-allowed disabled:opacity-45",
          VARIANT_CLASSES[variant],
          SIZE_CLASSES[size],
          className
        )}
        {...props}
      >
        {loading ? (
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
        ) : (
          leftIcon
        )}
        <span>{children}</span>
        {!loading && rightIcon}
      </motion.button>
    );
  }
);

export interface IconButtonProps extends Omit<HTMLMotionProps<"button">, "children"> {
  "aria-label": string;
  variant?: "outline" | "ghost" | "secondary";
  size?: "sm" | "md";
  loading?: boolean;
  icon: ReactNode;
}

const ICON_VARIANT_CLASSES: Record<"outline" | "ghost" | "secondary", string> = {
  outline:
    "border border-border-default bg-surface-elevated text-ink hover:border-ink hover:bg-surface-secondary",
  ghost:
    "border border-transparent bg-transparent text-text-secondary hover:bg-surface-secondary hover:text-ink",
  secondary:
    "border border-ink bg-ink text-canvas hover:opacity-90",
};

export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(
  function IconButton(
    {
      variant = "outline",
      size = "md",
      loading = false,
      disabled,
      icon,
      className,
      type = "button",
      ...props
    },
    ref
  ) {
    const isDisabled = Boolean(disabled || loading);

    return (
      <motion.button
        ref={ref}
        type={type}
        disabled={isDisabled}
        aria-busy={loading || undefined}
        whileTap={isDisabled ? undefined : { scale: 0.96 }}
        transition={{ duration: motionTokens.durations.instant }}
        className={cn(
          "inline-flex shrink-0 items-center justify-center rounded-md transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-45",
          size === "sm" ? "h-8 w-8" : "h-9 w-9",
          ICON_VARIANT_CLASSES[variant],
          className
        )}
        {...props}
      >
        {loading ? (
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
        ) : (
          icon
        )}
      </motion.button>
    );
  }
);
