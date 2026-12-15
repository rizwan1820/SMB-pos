"use client"

import { Feedback } from "@/components/ui/feedback"

import { CatalogPager } from "@/components/ui/catalog-pager"

import { useQuery, useQueryClient } from "@tanstack/react-query"
import { FormEvent, useEffect, useState } from "react"
import { Input } from "@/components/ui/input"
import {
  DEFAULT_PAGE_SIZE,
  clampPage,
  type PageSize,
  type SortOrder,
} from "@/lib/pagination"
import type { SupplierSortField } from "./_lib/supplier-api"
import { Truck } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { ArchiveSupplierDialog } from "@/app/(app)/suppliers/_components/archive-supplier-dialog"
import { SupplierFormDialog } from "@/app/(app)/suppliers/_components/supplier-form-dialog"
import { SupplierTable } from "@/app/(app)/suppliers/_components/supplier-table"
import {
  archiveSupplier,
  createSupplier,
  getSuppliersPage,
  supplierToForm,
  updateSupplier,
} from "@/app/(app)/suppliers/_lib/supplier-api"
import {
  emptySupplierForm,
  Supplier,
  SupplierFormState,
} from "@/app/(app)/suppliers/_lib/supplier-types"

export default function SuppliersPage() {
  const queryClient = useQueryClient()
  const [saving, setSaving] = useState(false)
  const [archivingId, setArchivingId] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [formOpen, setFormOpen] = useState(false)
  const [editingSupplier, setEditingSupplier] = useState<Supplier | null>(null)
  const [supplierToArchive, setSupplierToArchive] = useState<Supplier | null>(
    null
  )
  const [form, setForm] = useState<SupplierFormState>(emptySupplierForm)

  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState<PageSize>(DEFAULT_PAGE_SIZE)
  const [search, setSearch] = useState("")
  const [debouncedSearch, setDebouncedSearch] = useState("")
  const [sortBy, setSortBy] = useState<SupplierSortField>("name")
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc")

  useEffect(() => {
    const value = search.trim()
    if (value === debouncedSearch) return

    const handle = window.setTimeout(() => {
      setPage(0)
      setDebouncedSearch(value)
    }, 250)

    return () => window.clearTimeout(handle)
  }, [search, debouncedSearch])

  function handleSort(field: SupplierSortField) {
    setPage(0)
    setSortOrder(
      field === sortBy && sortOrder === "asc" ? "desc" : "asc"
    )
    setSortBy(field)
  }

  function handlePageSize(size: PageSize) {
    setPage(0)
    setPageSize(size)
  }

  const suppliersQuery = useQuery({
    queryKey: ["suppliers", "paginated", {
      search: debouncedSearch,
      page,
      pageSize,
      sortBy,
      sortOrder,
    }],
    queryFn: ({ signal }) => getSuppliersPage({
      search: debouncedSearch,
      page,
      pageSize,
      sortBy,
      sortOrder,
    }, signal),
  })

  const suppliers = suppliersQuery.data?.items ?? []
  const total = suppliersQuery.data?.total

  if (
    total !== undefined &&
    suppliersQuery.isSuccess &&
    !suppliersQuery.isFetching &&
    !suppliersQuery.isPlaceholderData
  ) {
    const validPage = clampPage(page, total, pageSize)
    if (validPage !== page) setPage(validPage)
  }

  const error =
    actionError ??
    (suppliersQuery.error instanceof Error ? suppliersQuery.error.message : null)

  function openAddForm() {
    setEditingSupplier(null)
    setForm(emptySupplierForm)
    setFormError(null)
    setFormOpen(true)
  }

  function openEditForm(supplier: Supplier) {
    setEditingSupplier(supplier)
    setForm(supplierToForm(supplier))
    setFormError(null)
    setFormOpen(true)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (saving) {
      return
    }

    setSaving(true)
    setFormError(null)

    try {
      if (editingSupplier) {
        await updateSupplier(editingSupplier.id, form)
      } else {
        await createSupplier(form)
      }

      setFormOpen(false)
      await queryClient.invalidateQueries({ queryKey: ["suppliers"] })
    } catch (err) {
      setFormError(
        err instanceof Error ? err.message : "Unable to save supplier."
      )
    } finally {
      setSaving(false)
    }
  }

  async function confirmArchive() {
    if (!supplierToArchive || archivingId) {
      return
    }

    setArchivingId(supplierToArchive.id)
    setActionError(null)

    try {
      await archiveSupplier(supplierToArchive.id)
      setSupplierToArchive(null)
      await queryClient.invalidateQueries({ queryKey: ["suppliers"] })
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to archive supplier."
      )
    } finally {
      setArchivingId(null)
    }
  }

  return (
    <main className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">Suppliers</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage vendor contacts and supplier account status.
          </p>
        </div>
        <Button onClick={openAddForm}>
          <Truck aria-hidden="true" />
          Add Supplier
        </Button>
      </div>

      <Card className="rounded-lg">
        <CardHeader className="border-b">
          <CardTitle>Supplier Directory</CardTitle>
          <CardDescription>
            Review supplier contact details and purchasing status.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {error ? (
            <Feedback>{error}</Feedback>
          ) : null}

          <Input
            aria-label="Search suppliers"
            placeholder="Search suppliers by name..."
            className="max-w-sm"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
          <SupplierTable
            suppliers={suppliers}
            loading={suppliersQuery.isLoading}
            sortBy={sortBy}
            sortOrder={sortOrder}
            onSort={handleSort}
            archivingId={archivingId}
            onEdit={openEditForm}
            onArchive={setSupplierToArchive}
          />
          {!suppliersQuery.isError ? (
            <CatalogPager
              page={page}
              pageSize={pageSize}
              total={total ?? 0}
              loading={suppliersQuery.isFetching}
              onPage={setPage}
              onPageSize={handlePageSize}
            />
          ) : null}
        </CardContent>
      </Card>

      {formOpen ? (
        <SupplierFormDialog
          editingSupplier={editingSupplier}
          form={form}
          formError={formError}
          saving={saving}
          onFormChange={setForm}
          onClose={() => setFormOpen(false)}
          onSubmit={handleSubmit}
        />
      ) : null}

      {supplierToArchive ? (
        <ArchiveSupplierDialog
          supplier={supplierToArchive}
          archiving={archivingId === supplierToArchive.id}
          onCancel={() => setSupplierToArchive(null)}
          onConfirm={confirmArchive}
        />
      ) : null}
    </main>
  )
}
