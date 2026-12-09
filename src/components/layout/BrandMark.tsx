import { cn } from "@/lib/utils";

export function BrandMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={cn("text-primary", className)} aria-hidden>
      <rect width="32" height="32" rx="8" fill="currentColor" />
      <path d="M9 22V16M14 22V11M19 22V14M24 22V9" stroke="white" strokeWidth="2.6" strokeLinecap="round" />
    </svg>
  );
}
