"use client"

import { ArrowUp, ArrowDown, ArrowUpDown } from "lucide-react"
import type { ReactNode } from "react"
import type { SortOrder } from "@/lib/pagination"

export function SortableHeading({
  children,
  active,
  order,
  onSort,
  numeric = false,
}: {
  children: ReactNode
  active: boolean
  order: SortOrder
  onSort: () => void
  numeric?: boolean
}) {
  const Icon = active
    ? order === "asc" ? ArrowUp : ArrowDown
    : ArrowUpDown

  return (
    <th
      scope="col"
      aria-sort={active ? order === "asc" ? "ascending" : "descending" : "none"}
      className={`px-4 py-3 font-medium ${numeric ? "text-right" : ""}`}
    >
      <button
        type="button"
        onClick={onSort}
        className="inline-flex cursor-pointer items-center gap-1 rounded-sm hover:text-primary focus-visible:outline-2 focus-visible:outline-ring"
      >
        {children}
        <Icon className="size-3.5" aria-hidden="true" />
      </button>
    </th>
  )
}
