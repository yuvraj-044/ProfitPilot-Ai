"use client";

import {
  forwardRef,
  useId,
  type InputHTMLAttributes,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
} from "react";
import { Calendar, Check, ChevronDown, Search, X } from "lucide-react";

import { cn } from "@/lib/utils";

interface FieldWrapperProps {
  id: string;
  label?: string;
  helperText?: string;
  error?: string;
  required?: boolean;
  children: React.ReactNode;
  className?: string;
}

function FieldWrapper({
  id,
  label,
  helperText,
  error,
  required,
  children,
  className,
}: FieldWrapperProps) {
  return (
    <div className={cn("space-y-1.5", className)}>
      {label && (
        <label
          htmlFor={id}
          className="block font-heading text-xs font-semibold text-ink"
        >
          {label}
          {required && <span className="ml-1 text-alert">*</span>}
        </label>
      )}
      {children}
      {error ? (
        <p role="alert" className="text-xs font-medium text-text-alert">
          {error}
        </p>
      ) : helperText ? (
        <p className="text-xs text-text-muted">{helperText}</p>
      ) : null}
    </div>
  );
}

const INPUT_BASE =
  "w-full rounded-md border bg-surface-elevated px-3 text-sm text-ink placeholder:text-text-muted transition-colors duration-150 focus:border-ink focus:bg-surface-elevated focus:outline-none disabled:cursor-not-allowed disabled:bg-surface-tertiary disabled:opacity-60";

export interface TextInputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  helperText?: string;
  error?: string;
}

export const TextInput = forwardRef<HTMLInputElement, TextInputProps>(
  function TextInput(
    { id, label, helperText, error, required, className, ...props },
    ref
  ) {
    const autoId = useId();
    const fieldId = id || autoId;

    return (
      <FieldWrapper
        id={fieldId}
        label={label}
        helperText={helperText}
        error={error}
        required={required}
      >
        <input
          ref={ref}
          id={fieldId}
          aria-invalid={Boolean(error) || undefined}
          required={required}
          className={cn(
            INPUT_BASE,
            "h-10",
            error ? "border-alert" : "border-border-default",
            className
          )}
          {...props}
        />
      </FieldWrapper>
    );
  }
);

export interface SearchInputProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, "type"> {
  label?: string;
  onClear?: () => void;
}

export const SearchInput = forwardRef<HTMLInputElement, SearchInputProps>(
  function SearchInput({ id, label, value, onClear, className, ...props }, ref) {
    const autoId = useId();
    const fieldId = id || autoId;
    const hasValue = typeof value === "string" && value.length > 0;

    return (
      <FieldWrapper id={fieldId} label={label}>
        <div className="relative">
          <Search
            className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-muted"
            aria-hidden="true"
          />
          <input
            ref={ref}
            id={fieldId}
            type="search"
            value={value}
            className={cn(
              INPUT_BASE,
              "h-10 border-border-default pl-9 pr-9",
              className
            )}
            {...props}
          />
          {hasValue && onClear && (
            <button
              type="button"
              onClick={onClear}
              aria-label="Clear search"
              className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-text-muted hover:text-ink"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </FieldWrapper>
    );
  }
);

export interface SelectOption {
  value: string;
  label: string;
}

export interface SelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  helperText?: string;
  error?: string;
  options: SelectOption[];
}

export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  function Select(
    { id, label, helperText, error, required, options, className, ...props },
    ref
  ) {
    const autoId = useId();
    const fieldId = id || autoId;

    return (
      <FieldWrapper
        id={fieldId}
        label={label}
        helperText={helperText}
        error={error}
        required={required}
      >
        <div className="relative">
          <select
            ref={ref}
            id={fieldId}
            aria-invalid={Boolean(error) || undefined}
            required={required}
            className={cn(
              INPUT_BASE,
              "h-10 appearance-none pr-9",
              error ? "border-alert" : "border-border-default",
              className
            )}
            {...props}
          >
            {options.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
          <ChevronDown
            className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-text-secondary"
            aria-hidden="true"
          />
        </div>
      </FieldWrapper>
    );
  }
);

export interface DateRangeControlProps {
  label?: string;
  startDate: string;
  endDate: string;
  onStartDateChange: (value: string) => void;
  onEndDateChange: (value: string) => void;
  disabled?: boolean;
  className?: string;
}

export function DateRangeControl({
  label = "Date Range",
  startDate,
  endDate,
  onStartDateChange,
  onEndDateChange,
  disabled = false,
  className,
}: DateRangeControlProps) {
  const startId = useId();
  const endId = useId();

  return (
    <fieldset className={cn("space-y-1.5", className)} disabled={disabled}>
      <legend className="font-heading text-xs font-semibold text-ink">
        {label}
      </legend>
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <div className="relative flex-1">
          <Calendar
            className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-text-muted"
            aria-hidden="true"
          />
          <label htmlFor={startId} className="sr-only">
            Start date
          </label>
          <input
            id={startId}
            type="date"
            value={startDate}
            onChange={(e) => onStartDateChange(e.target.value)}
            className={cn(
              INPUT_BASE,
              "h-9 border-border-default pl-8 font-mono text-xs tabular-nums"
            )}
          />
        </div>
        <span className="hidden font-mono text-xs text-text-muted sm:inline">
          →
        </span>
        <div className="relative flex-1">
          <Calendar
            className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-text-muted"
            aria-hidden="true"
          />
          <label htmlFor={endId} className="sr-only">
            End date
          </label>
          <input
            id={endId}
            type="date"
            value={endDate}
            onChange={(e) => onEndDateChange(e.target.value)}
            className={cn(
              INPUT_BASE,
              "h-9 border-border-default pl-8 font-mono text-xs tabular-nums"
            )}
          />
        </div>
      </div>
    </fieldset>
  );
}

export interface CheckboxProps
  extends Omit<InputHTMLAttributes<HTMLInputElement>, "type"> {
  label: string;
  description?: string;
}

export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(
  function Checkbox({ id, label, description, checked, className, ...props }, ref) {
    const autoId = useId();
    const fieldId = id || autoId;

    return (
      <label
        htmlFor={fieldId}
        className={cn(
          "inline-flex cursor-pointer items-start gap-2.5 select-none",
          props.disabled && "cursor-not-allowed opacity-50",
          className
        )}
      >
        <span className="relative mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center">
          <input
            ref={ref}
            id={fieldId}
            type="checkbox"
            checked={checked}
            className="peer sr-only"
            {...props}
          />
          <span className="flex h-4 w-4 items-center justify-center rounded-sm border border-border-strong bg-surface-elevated transition-colors peer-checked:border-ink peer-checked:bg-ink peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-ink">
            {checked && <Check className="h-3 w-3 text-signal" strokeWidth={3} />}
          </span>
        </span>
        <span className="text-sm leading-tight text-ink">
          <span className="font-medium">{label}</span>
          {description && (
            <span className="mt-0.5 block text-xs text-text-secondary">
              {description}
            </span>
          )}
        </span>
      </label>
    );
  }
);

export interface TextareaProps
  extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  helperText?: string;
  error?: string;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(
  function Textarea(
    { id, label, helperText, error, required, className, rows = 3, ...props },
    ref
  ) {
    const autoId = useId();
    const fieldId = id || autoId;

    return (
      <FieldWrapper
        id={fieldId}
        label={label}
        helperText={helperText}
        error={error}
        required={required}
      >
        <textarea
          ref={ref}
          id={fieldId}
          rows={rows}
          aria-invalid={Boolean(error) || undefined}
          required={required}
          className={cn(
            INPUT_BASE,
            "py-2.5",
            error ? "border-alert" : "border-border-default",
            className
          )}
          {...props}
        />
      </FieldWrapper>
    );
  }
);
