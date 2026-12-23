"use client"

import { SortableHeading } from "@/components/ui/sortable-heading"
import type { SortOrder } from "@/lib/pagination"
import type { SupplierSortField } from "../_lib/supplier-api"

import { LoadingState } from "@/components/ui/skeleton"

import { Table } from "@/components/ui/table"

import { Archive, Loader2 } from "lucide-react"
import Link from "next/link"

import { Button } from "@/components/ui/button"
import type { Supplier } from "@/app/(app)/suppliers/_lib/supplier-types"

type SupplierTableProps = {
  suppliers: Supplier[]
  loading: boolean
  sortBy: SupplierSortField
  sortOrder: SortOrder
  onSort: (field: SupplierSortField) => void
  archivingId: string | null
  canArchive?: boolean
  archiveDisabled?: boolean
  renderReactivation?: (supplier: Supplier) => React.ReactNode
  onArchive: (supplier: Supplier) => void
}

export function SupplierTable({
  suppliers,
  loading,
  sortBy,
  sortOrder,
  onSort,
  archivingId,
  canArchive = false,
  archiveDisabled = false,
  onArchive,
  renderReactivation,
}: SupplierTableProps) {
  return (
    <div className="overflow-hidden rounded-lg border">
      <div className="overflow-x-auto">
        <Table className="w-full min-w-[1000px] text-left text-sm">
          <thead className="bg-muted/60 text-xs uppercase text-muted-foreground">
            <tr>
              <th scope="col" className="px-4 py-3 font-medium">
                Supplier Code
              </th>
              <SortableHeading
                active={sortBy === "name"}
                order={sortOrder}
                onSort={() => onSort("name")}
              >
                Name
              </SortableHeading>
              <SortableHeading
                active={sortBy === "contact_person"}
                order={sortOrder}
                onSort={() => onSort("contact_person")}
              >
                Contact Person
              </SortableHeading>
              <SortableHeading
                active={sortBy === "phone"}
                order={sortOrder}
                onSort={() => onSort("phone")}
              >
                Phone
              </SortableHeading>
              <SortableHeading
                active={sortBy === "email"}
                order={sortOrder}
                onSort={() => onSort("email")}
              >
                Email
              </SortableHeading>
              <SortableHeading
                active={sortBy === "city"}
                order={sortOrder}
                onSort={() => onSort("city")}
              >
                City
              </SortableHeading>
              <SortableHeading
                active={sortBy === "status"}
                order={sortOrder}
                onSort={() => onSort("status")}
              >
                Status
              </SortableHeading>
              <th className="px-4 py-3 text-right font-medium">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {loading ? (
              <tr>
                <td
                  colSpan={8}
                  className="px-4 py-10 text-center text-muted-foreground"
                >
                  <LoadingState label="Loading suppliers..." />
                </td>
              </tr>
            ) : suppliers.length === 0 ? (
              <tr>
                <td
                  colSpan={8}
                  className="px-4 py-10 text-center text-muted-foreground"
                >
                  No suppliers found.
                </td>
              </tr>
            ) : (
              suppliers.map((supplier) => (
                <tr key={supplier.id} className="bg-card">
                  <td className="whitespace-nowrap px-4 py-3 font-medium tabular-nums">
                    {supplier.supplier_code}
                  </td>
                  <td className="px-4 py-3 font-medium">
                    <Link
                      href={`/suppliers/${supplier.id}`}
                      className="hover:underline underline-offset-4"
                    >
                      {supplier.name}
                    </Link>
                  </td>
                  <td className="px-4 py-3">{supplier.contact_person || "-"}</td>
                  <td className="px-4 py-3 text-muted-foreground">
                    {supplier.phone || "-"}
                  </td>
                  <td className="px-4 py-3 text-muted-foreground">
                    {supplier.email || "-"}
                  </td>
                  <td className="max-w-52 truncate px-4 py-3 text-muted-foreground">
                    {supplier.city || "-"}
                  </td>
                  <td className="px-4 py-3">
                    <span className="inline-flex rounded-md bg-muted px-2 py-1 text-xs font-medium capitalize text-muted-foreground">
                      {supplier.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-2">
                      {renderReactivation?.(supplier)}
                      {canArchive ? (
                      <Button
                        size="icon-sm"
                        variant="destructive"
                        aria-label={`Archive ${supplier.name}`}
                        disabled={
                          archiveDisabled ||
                          supplier.status === "archived" ||
                          Boolean(archivingId)
                        }
                        onClick={() => onArchive(supplier)}
                      >
                        {archivingId === supplier.id ? (
                          <Loader2 className="animate-spin" aria-hidden="true" />
                        ) : (
                          <Archive aria-hidden="true" />
                        )}
                      </Button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </Table>
      </div>
    </div>
  )
}
