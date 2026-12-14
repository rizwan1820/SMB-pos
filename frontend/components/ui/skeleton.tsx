import type { ComponentProps } from "react"
import { cn } from "@/lib/utils"

export function Skeleton({ className, ...props }: ComponentProps<"div">) {
  return <div {...props} aria-hidden="true" data-slot="skeleton"
    className={cn("animate-pulse rounded-md bg-muted motion-reduce:animate-none", className)} />
}

export function LoadingState({ label = "Loading…", className }: { label?: string; className?: string }) {
  return <div role="status" aria-label={label} className={cn("space-y-3 py-4", className)}>
    <span className="sr-only">{label}</span>
    <Skeleton className="h-4 w-2/5" />
    <Skeleton className="h-4 w-full" />
    <Skeleton className="h-4 w-4/5" />
  </div>
}
