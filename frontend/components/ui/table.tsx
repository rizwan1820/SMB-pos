import type { ComponentProps } from "react"
import { cn } from "@/lib/utils"
import { LoadingState } from "./skeleton"

export function Table({ className, ...props }: ComponentProps<"table">) {
  return <table {...props} data-slot="table" className={cn("ui-table w-full text-left text-sm", className)} />
}

export function TableCell({ numeric, className, ...props }: ComponentProps<"td"> & { numeric?: boolean }) {
  return <td {...props} className={cn("px-4 py-3", numeric && "text-right tabular-nums", className)} />
}

export function TableEmpty({ columns, children }: { columns: number; children: React.ReactNode }) {
  return <tr><td colSpan={columns} className="px-4 py-10 text-center text-muted-foreground">{children}</td></tr>
}

export function TableLoading({ columns, label }: { columns: number; label: string }) {
  return <tr><td colSpan={columns} className="px-4"><LoadingState label={label} /></td></tr>
}
