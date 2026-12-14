import type { ComponentProps } from "react"
import { CircleAlert, CircleCheck, Info } from "lucide-react"
import { cn } from "@/lib/utils"

export function Feedback({ variant = "error", className, children, ...props }:
  ComponentProps<"div"> & { variant?: "error" | "success" | "info" }) {
  const Icon = variant === "error" ? CircleAlert : variant === "success" ? CircleCheck : Info
  return <div {...props} role={variant === "error" ? "alert" : "status"}
    className={cn("flex items-start gap-2 rounded-lg border p-3 text-sm leading-relaxed",
      variant === "error" ? "border-destructive/30 bg-destructive/5 text-destructive" :
      variant === "success" ? "border-primary/25 bg-secondary text-secondary-foreground" : "border-border bg-muted/50 text-foreground", className)}>
    <Icon className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
    <div className="min-w-0">{children}</div>
  </div>
}
