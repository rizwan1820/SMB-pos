"use client"

import { Feedback } from "@/components/ui/feedback"
import { CatalogPager } from "@/components/ui/catalog-pager"
import { DEFAULT_PAGE_SIZE, clampPage, type PageSize, type SortOrder } from "@/lib/pagination"
import type { CustomerSortField } from "@/app/(app)/customers/_lib/customer-api"

import { useQuery, useQueryClient } from "@tanstack/react-query"
import { FormEvent, useEffect, useState } from "react"
import { UserPlus } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { ArchiveCustomerDialog } from "@/app/(app)/customers/_components/archive-customer-dialog"
import { CustomerFormDialog } from "@/app/(app)/customers/_components/customer-form-dialog"
import { CustomerSearch } from "@/app/(app)/customers/_components/customer-search"
import { CustomerTable } from "@/app/(app)/customers/_components/customer-table"
import {
  archiveCustomer,
  createCustomer,
  customerToForm,
  getCustomersPage,
  updateCustomer,
} from "@/app/(app)/customers/_lib/customer-api"
import {
  Customer,
  CustomerFormState,
  emptyCustomerForm,
} from "@/app/(app)/customers/_lib/customer-types"

export default function CustomersPage() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState("")
  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState<PageSize>(DEFAULT_PAGE_SIZE)
  const [sortBy, setSortBy] = useState<CustomerSortField>("name")
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc")

  function handleSort(field: CustomerSortField) {
    setPage(0)
    setSortOrder(field === sortBy && sortOrder === "asc" ? "desc" : "asc")
    setSortBy(field)
  }

  function handlePageSize(size: PageSize) {
    setPage(0)
    setPageSize(size)
  }
  const [debouncedSearch, setDebouncedSearch] = useState("")
  const [saving, setSaving] = useState(false)
  const [archivingId, setArchivingId] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [formOpen, setFormOpen] = useState(false)
  const [editingCustomer, setEditingCustomer] = useState<Customer | null>(null)
  const [customerToArchive, setCustomerToArchive] = useState<Customer | null>(
    null
  )
  const [form, setForm] = useState<CustomerFormState>(emptyCustomerForm)

  useEffect(() => {
    if (search === debouncedSearch) return
    const handle = window.setTimeout(() => {
      setPage(0)
      setDebouncedSearch(search)
    }, 250)

    return () => window.clearTimeout(handle)
  }, [search, debouncedSearch])

  const customersQuery = useQuery({
    queryKey: ["customers", "paginated", { search: debouncedSearch, page, pageSize, sortBy, sortOrder }],
    queryFn: ({ signal }) => getCustomersPage({ search: debouncedSearch, page, pageSize, sortBy, sortOrder }, signal),
  })
  const customers = customersQuery.data?.items ?? []
  const total = customersQuery.data?.total

  if (
    total !== undefined &&
    customersQuery.isSuccess &&
    !customersQuery.isFetching &&
    !customersQuery.isPlaceholderData
  ) {
    const validPage = clampPage(page, total, pageSize)
    if (validPage !== page) {
      setPage(validPage)
    }
  }
  const error =
    actionError ??
    (customersQuery.error instanceof Error ? customersQuery.error.message : null)

  function openAddForm() {
    setEditingCustomer(null)
    setForm(emptyCustomerForm)
    setFormError(null)
    setFormOpen(true)
  }

  function openEditForm(customer: Customer) {
    setEditingCustomer(customer)
    setForm(customerToForm(customer))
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
      if (editingCustomer) {
        await updateCustomer(editingCustomer.id, form)
      } else {
        await createCustomer(form)
      }

      setFormOpen(false)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["customers"] }),
        queryClient.invalidateQueries({ queryKey: ["pos", "customers"] }),
        queryClient.invalidateQueries({ queryKey: ["orders", "customers"] }),
        queryClient.invalidateQueries({ queryKey: ["reports", "customers"] }),
      ])
    } catch (err) {
      setFormError(
        err instanceof Error ? err.message : "Unable to save customer."
      )
    } finally {
      setSaving(false)
    }
  }

  async function confirmArchive() {
    if (!customerToArchive || archivingId) {
      return
    }

    setArchivingId(customerToArchive.id)
    setActionError(null)

    try {
      await archiveCustomer(customerToArchive.id)
      setCustomerToArchive(null)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["customers"] }),
        queryClient.invalidateQueries({ queryKey: ["pos", "customers"] }),
        queryClient.invalidateQueries({ queryKey: ["orders", "customers"] }),
        queryClient.invalidateQueries({ queryKey: ["reports", "customers"] }),
      ])
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to archive customer."
      )
    } finally {
      setArchivingId(null)
    }
  }

  return (
    <main className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">Customers</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage customer profiles, contact details, and account status.
          </p>
        </div>
        <Button onClick={openAddForm}>
          <UserPlus aria-hidden="true" />
          Add Customer
        </Button>
      </div>

      <Card className="rounded-lg">
        <CardHeader className="border-b">
          <CardTitle>Customer Directory</CardTitle>
          <CardDescription>
            Search customer records by name, phone, or email.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <CustomerSearch search={search} onSearchChange={setSearch} />

          {error ? (
            <Feedback>{error}</Feedback>
          ) : null}

          <CustomerTable
            customers={customers}
            loading={customersQuery.isLoading}
            sortBy={sortBy}
            sortOrder={sortOrder}
            onSort={handleSort}
            archivingId={archivingId}
            onEdit={openEditForm}
            onArchive={setCustomerToArchive}
          />
          {!customersQuery.isError && (
            <CatalogPager
              page={page}
              total={total ?? 0}
              pageSize={pageSize}
              loading={customersQuery.isFetching}
              onPage={setPage}
              onPageSize={handlePageSize}
            />
          )}
        </CardContent>
      </Card>

      {formOpen ? (
        <CustomerFormDialog
          editingCustomer={editingCustomer}
          form={form}
          formError={formError}
          saving={saving}
          onFormChange={setForm}
          onClose={() => setFormOpen(false)}
          onSubmit={handleSubmit}
        />
      ) : null}

      {customerToArchive ? (
        <ArchiveCustomerDialog
          customer={customerToArchive}
          archiving={archivingId === customerToArchive.id}
          onCancel={() => setCustomerToArchive(null)}
          onConfirm={confirmArchive}
        />
      ) : null}
    </main>
  )
}
