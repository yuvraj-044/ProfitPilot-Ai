import { cn } from "@/lib/utils";

interface BrandMarkProps {
  compact?: boolean;
  className?: string;
}

/**
 * Restrained geometric brand mark for ProfitPilot AI.
 * Represents structured financial columns and a directional growth vector.
 */
export function BrandMark({ compact = false, className }: BrandMarkProps) {
  return (
    <div className={cn("inline-flex items-center gap-2.5", className)}>
      <span
        aria-hidden="true"
        className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md border border-ink bg-ink text-canvas shadow-subtle"
      >
        <svg
          width="20"
          height="20"
          viewBox="0 0 20 20"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <rect x="2.5" y="10.5" width="3.5" height="6.5" rx="0.75" fill="#F4F0E8" />
          <rect x="8.25" y="7" width="3.5" height="10" rx="0.75" fill="#F4F0E8" />
          <rect x="14" y="3" width="3.5" height="14" rx="0.75" fill="#C6F36B" />
          <path
            d="M3 8.5L9.5 4.5L15.75 2.5"
            stroke="#C6F36B"
            strokeWidth="1.4"
            strokeLinecap="round"
          />
        </svg>
      </span>
      {!compact && (
        <div className="min-w-0">
          <p className="font-heading text-[15px] font-bold tracking-tight text-ink leading-none">
            ProfitPilot{" "}
            <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-text-secondary">
              AI
            </span>
          </p>
          <p className="mt-1 font-mono text-[10px] uppercase tracking-[0.12em] text-text-muted leading-none">
            Decision Intelligence
          </p>
        </div>
      )}
    </div>
  );
}
