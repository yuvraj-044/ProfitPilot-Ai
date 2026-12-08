"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import Link from "next/link";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronRight } from "lucide-react";

import { motionTokens } from "@/lib/design-tokens";
import { cn } from "@/lib/utils";

export interface SidebarNavItemProps {
  label: string;
  icon: ReactNode;
  href?: string;
  active?: boolean;
  collapsed?: boolean;
  badgeText?: string;
  onClick?: () => void;
}

export function SidebarNavItem({
  label,
  icon,
  href,
  active = false,
  collapsed = false,
  badgeText,
  onClick,
}: SidebarNavItemProps) {
  const classes = cn(
    "group relative flex w-full items-center rounded-md text-left text-[13.5px] transition-colors duration-150",
    collapsed ? "justify-center px-2 py-2.5" : "justify-between px-3 py-2",
    active
      ? "border border-ink bg-surface-elevated font-semibold text-ink shadow-subtle"
      : "border border-transparent text-text-secondary hover:bg-surface-secondary/80 hover:text-ink"
  );

  const inner = (
    <>
      {active && !collapsed && (
        <span
          aria-hidden="true"
          className="absolute left-0 top-1.5 bottom-1.5 w-1 rounded-r bg-signal border-r border-ink/20"
        />
      )}
      <span className={cn("flex items-center gap-2.5 min-w-0", !collapsed && "pl-1")}>
        <span
          className={cn(
            "shrink-0 transition-colors",
            active ? "text-ink" : "text-text-secondary group-hover:text-ink"
          )}
        >
          {icon}
        </span>
        {!collapsed && <span className="truncate">{label}</span>}
      </span>
      {!collapsed && badgeText && (
        <span
          className={cn(
            "ml-2 shrink-0 rounded-sm px-1.5 py-0.5 font-mono text-[10px] font-medium",
            active
              ? "bg-signal text-text-signal"
              : "border border-border-subtle bg-surface-secondary text-text-muted"
          )}
        >
          {badgeText}
        </span>
      )}
    </>
  );

  if (href) {
    return (
      <Link
        href={href}
        onClick={onClick}
        title={collapsed ? label : undefined}
        aria-label={collapsed ? label : undefined}
        aria-current={active ? "page" : undefined}
        className={classes}
      >
        {inner}
      </Link>
    );
  }

  return (
    <button
      type="button"
      onClick={onClick}
      title={collapsed ? label : undefined}
      aria-label={collapsed ? label : undefined}
      aria-current={active ? "page" : undefined}
      className={classes}
    >
      {inner}
    </button>
  );
}

export interface TopNavItemProps {
  label: string;
  active?: boolean;
  onClick?: () => void;
}

export function TopNavItem({ label, active = false, onClick }: TopNavItemProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-current={active ? "page" : undefined}
      className={cn(
        "relative px-3 py-2 font-heading text-xs font-semibold transition-colors",
        active
          ? "text-ink after:absolute after:bottom-0 after:left-2 after:right-2 after:h-0.5 after:bg-ink"
          : "text-text-secondary hover:text-ink"
      )}
    >
      {label}
    </button>
  );
}

export interface BreadcrumbItem {
  label: string;
  onClick?: () => void;
}

export function Breadcrumbs({
  items,
  className,
}: {
  items: BreadcrumbItem[];
  className?: string;
}) {
  return (
    <nav aria-label="Breadcrumb" className={cn("flex items-center gap-1.5", className)}>
      <ol className="flex flex-wrap items-center gap-1.5 text-xs">
        {items.map((item, idx) => {
          const isLast = idx === items.length - 1;
          return (
            <li key={`${item.label}-${idx}`} className="flex items-center gap-1.5">
              {idx > 0 && (
                <ChevronRight
                  className="h-3.5 w-3.5 text-text-muted"
                  aria-hidden="true"
                />
              )}
              {isLast || !item.onClick ? (
                <span
                  aria-current={isLast ? "page" : undefined}
                  className={cn(
                    isLast
                      ? "font-heading font-semibold text-ink"
                      : "text-text-secondary"
                  )}
                >
                  {item.label}
                </span>
              ) : (
                <button
                  type="button"
                  onClick={item.onClick}
                  className="text-text-secondary underline-offset-4 hover:text-ink hover:underline"
                >
                  {item.label}
                </button>
              )}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}

export interface DropdownItem {
  id: string;
  label: string;
  description?: string;
  icon?: ReactNode;
  disabled?: boolean;
  onSelect: () => void;
}

export interface DropdownMenuProps {
  trigger: ReactNode;
  triggerLabel: string;
  items: DropdownItem[];
  align?: "left" | "right";
  className?: string;
}

export function DropdownMenu({
  trigger,
  triggerLabel,
  items,
  align = "right",
  className,
}: DropdownMenuProps) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const menuButtons = Array.from(
      menuRef.current?.querySelectorAll<HTMLButtonElement>(
        'button[role="menuitem"]:not(:disabled)'
      ) ?? []
    );
    menuButtons[0]?.focus();

    const handleOutside = (event: MouseEvent) => {
      if (
        containerRef.current &&
        !containerRef.current.contains(event.target as Node)
      ) {
        setOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        triggerRef.current?.focus();
        return;
      }
      if (menuButtons.length === 0) return;
      const currentIdx = menuButtons.indexOf(
        document.activeElement as HTMLButtonElement
      );
      if (event.key === "ArrowDown") {
        event.preventDefault();
        const next = menuButtons[(currentIdx + 1) % menuButtons.length];
        next?.focus();
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        const prev =
          menuButtons[(currentIdx - 1 + menuButtons.length) % menuButtons.length];
        prev?.focus();
      } else if (event.key === "Home") {
        event.preventDefault();
        menuButtons[0]?.focus();
      } else if (event.key === "End") {
        event.preventDefault();
        menuButtons[menuButtons.length - 1]?.focus();
      }
    };
    document.addEventListener("mousedown", handleOutside);
    window.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [open]);

  return (
    <div ref={containerRef} className={cn("relative inline-block", className)}>
      <button
        ref={triggerRef}
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={triggerLabel}
        onClick={() => setOpen((prev) => !prev)}
        className="inline-flex items-center rounded-md focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink"
      >
        {trigger}
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            ref={menuRef}
            role="menu"
            initial={{ opacity: 0, y: 4, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 4, scale: 0.98 }}
            transition={{
              duration: motionTokens.durations.fast,
              ease: motionTokens.ease,
            }}
            className={cn(
              "absolute z-dropdown mt-2 w-64 max-w-[calc(100vw-2rem)] rounded-md border border-ink bg-surface-elevated p-1.5 shadow-md",
              align === "right" ? "right-0" : "left-0"
            )}
          >
            {items.map((item) => (
              <button
                key={item.id}
                type="button"
                role="menuitem"
                disabled={item.disabled}
                onClick={() => {
                  item.onSelect();
                  setOpen(false);
                  triggerRef.current?.focus();
                }}
                className="flex w-full items-start gap-2.5 rounded-md px-2.5 py-2 text-left text-xs transition-colors hover:bg-surface-secondary disabled:cursor-not-allowed disabled:opacity-50"
              >
                {item.icon && (
                  <span className="mt-0.5 shrink-0 text-text-secondary">
                    {item.icon}
                  </span>
                )}
                <span className="min-w-0">
                  <span className="block font-heading font-semibold text-ink">
                    {item.label}
                  </span>
                  {item.description && (
                    <span className="mt-0.5 block text-[11px] text-text-secondary">
                      {item.description}
                    </span>
                  )}
                </span>
              </button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export interface TabOption {
  id: string;
  label: string;
  badge?: string;
}

export function Tabs({
  tabs,
  activeTab,
  onChange,
  className,
}: {
  tabs: TabOption[];
  activeTab: string;
  onChange: (id: string) => void;
  className?: string;
}) {
  return (
    <div
      role="tablist"
      aria-label="Section tabs"
      className={cn(
        "flex flex-wrap items-center gap-1 border-b border-border-subtle",
        className
      )}
    >
      {tabs.map((tab, idx) => {
        const selected = tab.id === activeTab;
        return (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={selected}
            tabIndex={selected ? 0 : -1}
            onClick={() => onChange(tab.id)}
            onKeyDown={(e) => {
              if (e.key === "ArrowRight") {
                e.preventDefault();
                const next = tabs[(idx + 1) % tabs.length];
                onChange(next.id);
              } else if (e.key === "ArrowLeft") {
                e.preventDefault();
                const prev = tabs[(idx - 1 + tabs.length) % tabs.length];
                onChange(prev.id);
              }
            }}
            className={cn(
              "relative inline-flex items-center gap-2 px-3.5 py-2.5 font-heading text-xs font-semibold transition-colors",
              selected
                ? "text-ink after:absolute after:bottom-0 after:left-0 after:right-0 after:h-[2.5px] after:bg-ink"
                : "text-text-secondary hover:text-ink"
            )}
          >
            <span>{tab.label}</span>
            {tab.badge && (
              <span className="rounded-sm bg-surface-secondary px-1.5 py-0.5 font-mono text-[10px] text-text-secondary">
                {tab.badge}
              </span>
            )}
          </button>
        );
      })}
    </div>
  );
}
