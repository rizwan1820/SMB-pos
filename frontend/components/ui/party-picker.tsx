"use client"

import { NativeSelect } from "@/components/ui/native-select"

import { useEffect, useState } from "react"
import { useQuery } from "@tanstack/react-query"
import { getSuppliers } from "@/app/(app)/suppliers/_lib/supplier-api"
import { getCustomers } from "@/app/(app)/customers/_lib/customer-api"
import { CatalogPager } from "./catalog-pager"
import { Input } from "./input"

export function PartyPicker({ kind, id, value, onChange }: {
  kind: "suppliers" | "customers"; id: string; value: string; onChange: (id: string) => void
}) {
  const [search, setSearch] = useState("")
  const [term, setTerm] = useState("")
  const [page, setPage] = useState(0)
  const [selected, setSelected] = useState<{ id: string; name: string } | null>(null)
  useEffect(() => {
    const timeout = setTimeout(() => { setTerm(search.trim()); setPage(0) }, 200)
    return () => clearTimeout(timeout)
  }, [search])
  const query = useQuery<{ id: string; name: string }[]>({
    queryKey: [kind, "active-picker", term, page],
    queryFn: () => kind === "suppliers" ? getSuppliers(term, page, true) : getCustomers(term, page, true),
  })
  const rows = search.trim() === term ? query.data ?? [] : []
  const options = selected?.id === value && !rows.some(row => row.id === value) ? [selected, ...rows] : rows
  return <div className="space-y-2">
    <Input aria-label={`Search ${kind}`} placeholder={`Search ${kind}`} value={search} onChange={e => setSearch(e.target.value)} />
    <NativeSelect id={id} required={kind === "suppliers"} value={value}
      onChange={e => { setSelected(options.find(row => row.id === e.target.value) ?? null); onChange(e.target.value) }}>
      <option value="">{kind === "suppliers" ? "Select supplier" : "Walk-in customer"}</option>
      {options.map(row => <option key={row.id} value={row.id}>{row.name}</option>)}
    </NativeSelect>
    <CatalogPager page={page} count={rows.length} onPage={setPage} />
    {query.isError && <p role="alert">Unable to load {kind}.</p>}
  </div>
}
