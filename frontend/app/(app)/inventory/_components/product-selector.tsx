"use client"

import { Feedback } from "@/components/ui/feedback"

import { NativeSelect } from "@/components/ui/native-select"

import { useState } from "react"
import { usePagedCollection } from "@/components/ui/paged-collection"
import { Input } from "@/components/ui/input"

export type Option = { id: string; name: string; sku: string }

export function ProductSelector({ selected, onChange, status = "all", required = false }: {
  selected: Option | null
  onChange: (product: Option | null) => void
  status?: string
  required?: boolean
}) {
  const [page, setPage] = useState(0)
  const query = usePagedCollection<Option>({ path: "/products", queryKey: ["products", "picker"], page, setPage, sort: "name", direction: "asc", filters: { barcode_priority: "true", ...(status === "all" ? {} : { status }) } })
  const rows = query.items
  const options = selected && !rows.some(row => row.id === selected.id) ? [selected, ...rows] : rows
  return <div className="space-y-2">
    <Input aria-label="Search products" placeholder="Name, SKU or exact barcode" value={query.search} onChange={e => query.setSearch(e.target.value)} />
    <NativeSelect required={required} aria-label="Select product"
      value={selected?.id ?? ""} onChange={e => onChange(options.find(row => row.id === e.target.value) ?? null)}>
      <option value="">Select product</option>
      {options.map(row => <option key={row.id} value={row.id}>{row.name} ({row.sku})</option>)}
    </NativeSelect>
    {query.pager}
    {query.isError && <Feedback>Unable to load products.</Feedback>}
  </div>
}
