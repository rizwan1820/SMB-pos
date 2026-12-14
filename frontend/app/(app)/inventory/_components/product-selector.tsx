"use client"

import { Feedback } from "@/components/ui/feedback"

import { NativeSelect } from "@/components/ui/native-select"

import { useEffect, useState } from "react"
import { useQuery } from "@tanstack/react-query"
import { getProducts } from "@/app/(app)/products/_lib/product-api"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"

export type Option = { id: string; name: string; sku: string }

export function ProductSelector({ selected, onChange, status = "all", required = false }: {
  selected: Option | null
  onChange: (product: Option | null) => void
  status?: string
  required?: boolean
}) {
  const [search, setSearch] = useState("")
  const [term, setTerm] = useState("")
  const [page, setPage] = useState(0)
  useEffect(() => {
    const timer = setTimeout(() => { setTerm(search.trim()); setPage(0) }, 200)
    return () => clearTimeout(timer)
  }, [search])
  const filters = { page, search: term, categoryId: "all", status }
  const query = useQuery({ queryKey: ["products", filters], queryFn: () => getProducts(filters) })
  const rows = term === search.trim() ? query.data ?? [] : []
  const options = selected && !rows.some(row => row.id === selected.id) ? [selected, ...rows] : rows
  return <div className="space-y-2">
    <Input aria-label="Search products" placeholder="Name, SKU or exact barcode" value={search} onChange={e => setSearch(e.target.value)} />
    <NativeSelect required={required} aria-label="Select product"
      value={selected?.id ?? ""} onChange={e => onChange(options.find(row => row.id === e.target.value) ?? null)}>
      <option value="">Select product</option>
      {options.map(row => <option key={row.id} value={row.id}>{row.name} ({row.sku})</option>)}
    </NativeSelect>
    <div className="flex items-center gap-2">
      <Button type="button" variant="outline" size="sm" disabled={!page} onClick={() => setPage(page - 1)}>Previous</Button>
      <span>Page {page + 1}</span>
      <Button type="button" variant="outline" size="sm" disabled={rows.length !== 25} onClick={() => setPage(page + 1)}>Next</Button>
    </div>
    {query.isError && <Feedback>Unable to load products.</Feedback>}
  </div>
}
