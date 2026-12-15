"use client"

import { NativeSelect } from "@/components/ui/native-select"

import { useState } from "react"
import { usePagedCollection } from "./paged-collection"
import { Input } from "./input"

export function PartyPicker({ kind, id, value, onChange }: {
  kind: "suppliers" | "customers"; id: string; value: string; onChange: (id: string) => void
}) {
  const [page, setPage] = useState(0)
  const [selected, setSelected] = useState<{ id: string; name: string } | null>(null)
  const query = usePagedCollection<{ id: string; name: string }>({ path: `/${kind}`, queryKey: [kind, "active-picker"], page, setPage, sort: "name", direction: "asc", filters: { active_only: "true" } })
  const rows = query.items
  const options = selected?.id === value && !rows.some(row => row.id === value) ? [selected, ...rows] : rows
  return <div className="space-y-2">
    <Input aria-label={`Search ${kind}`} placeholder={`Search ${kind}`} value={query.search} onChange={e => query.setSearch(e.target.value)} />
    <NativeSelect id={id} required={kind === "suppliers"} value={value}
      onChange={e => { setSelected(options.find(row => row.id === e.target.value) ?? null); onChange(e.target.value) }}>
      <option value="">{kind === "suppliers" ? "Select supplier" : "Walk-in customer"}</option>
      {options.map(row => <option key={row.id} value={row.id}>{row.name}</option>)}
    </NativeSelect>
    {query.pager}
    {query.isError && <p role="alert">Unable to load {kind}.</p>}
  </div>
}
