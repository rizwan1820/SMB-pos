"use client"

import { useSupplierPermissions } from "./_lib/use-supplier-permissions"
import {
  currentSessionGeneration,
  assertCurrentSession,
  subscribeSessionRetirement,
} from "@/components/session-cache"
import { useWorkspaceIdentity } from "@/components/workspace-identity"
import { Feedback } from "@/components/ui/feedback"

import { CatalogPager } from "@/components/ui/catalog-pager"

import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useRef, FormEvent, useEffect, useLayoutEffect, useState, useSyncExternalStore } from "react"
import { Input } from "@/components/ui/input"
import { SupplierCategoryPicker } from "./_components/supplier-category-picker"
import { NativeSelect } from "@/components/ui/native-select"
import {
  DEFAULT_PAGE_SIZE,
  clampPage,
  type PageSize,
  type SortOrder,
} from "@/lib/pagination"
import type { SupplierSortField } from "./_lib/supplier-api"
import { Truck, Tags } from "lucide-react"
import { ReactivateSupplierAction } from "@/app/(app)/suppliers/_components/reactivate-supplier-action"
import Link from "next/link"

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
  prepareSupplierRegistration,
  SupplierRequestError,
  getSuppliersPage,
} from "@/app/(app)/suppliers/_lib/supplier-api"
import {
  emptySupplierForm,
  Supplier,
  SupplierFormState,
} from "@/app/(app)/suppliers/_lib/supplier-types"

import {
  type RegistrationAttempt,
  synchronizeRegistrationRecovery,
  subscribeRegistrationRecovery,
  getRegistrationRecovery,
  getEmptyRegistrationRecovery,
  beginRegistrationAttempt,
  finishRegistrationAttempt,
} from "./_lib/supplier-registration-recovery"

export default function SuppliersPage() {
  const registrationMounted = useRef(false)
  const registrationRevision = useRef(0)
  const [registrationNotice, setRegistrationNotice] =
    useState<string | null>(null)

  const identity = useWorkspaceIdentity()
  const permissions = useSupplierPermissions()
  const queryClient = useQueryClient()
  const [archivingId, setArchivingId] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [formOpen, setFormOpen] = useState(false)
  const [supplierToArchive, setSupplierToArchive] = useState<Supplier | null>(
    null
  )
  const [form, setForm] = useState<SupplierFormState>(emptySupplierForm)

  const registrationScope = JSON.stringify([
    identity.id,
    identity.business_id,
    identity.role_id,
  ])

  const registrationGeneration = useSyncExternalStore(
    subscribeSessionRetirement,
    currentSessionGeneration,
    currentSessionGeneration,
  )

  const recovery = useSyncExternalStore(
    subscribeRegistrationRecovery,
    () => getRegistrationRecovery(registrationScope),
    getEmptyRegistrationRecovery,
  )

  const saving = recovery.busy
  const registrationUnresolved =
    Boolean(recovery.attempt) && !recovery.busy

  useLayoutEffect(() => {
    synchronizeRegistrationRecovery(registrationScope)
  }, [registrationScope, registrationGeneration])
  const registrationAccess = useRef(permissions.canCreate)
  const registrationReadAccess = useRef(permissions.canRead)
  const registrationScopeRef = useRef(registrationScope)
  const registrationGenerationRef = useRef(registrationGeneration)

  useLayoutEffect(() => {
    registrationMounted.current = true

    return () => {
      registrationMounted.current = false
      registrationRevision.current += 1
    }
  }, [])

  useLayoutEffect(() => {
    registrationReadAccess.current = permissions.canRead

    const identityChanged =
      registrationScopeRef.current !== registrationScope ||
      registrationGenerationRef.current !== registrationGeneration

    if (
      registrationAccess.current !== permissions.canCreate ||
      identityChanged
    ) {
      registrationRevision.current += 1
    }

    registrationAccess.current = permissions.canCreate
    registrationScopeRef.current = registrationScope
    registrationGenerationRef.current = registrationGeneration

    if (!permissions.canCreate || identityChanged) {
      setFormOpen(false)
      setForm(emptySupplierForm)
      setFormError(null)
      setRegistrationNotice(null)
    }
  }, [
    permissions.canCreate,
    permissions.canRead,
    registrationScope,
    registrationGeneration,
  ])

  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState<PageSize>(DEFAULT_PAGE_SIZE)
  const [search, setSearch] = useState("")
  const [categoryFilter, setCategoryFilter] = useState("")
  const [statusFilter, setStatusFilter] = useState<
    "" | "active" | "inactive" | "archived"
  >("")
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
    queryKey: ["suppliers", "paginated",
      identity.id,
      identity.business_id,
      identity.role_id,
    {
      search: debouncedSearch,
      status: statusFilter || undefined,
      categoryId: categoryFilter || undefined,
      page,
      pageSize,
      sortBy,
      sortOrder,
    }],
    queryFn: ({ signal }) => getSuppliersPage({
      search: debouncedSearch,
      status: statusFilter || undefined,
      categoryId: categoryFilter || undefined,
      page,
      pageSize,
      sortBy,
      sortOrder,
    }, signal),
    enabled: permissions.canRead,
    staleTime: 0,
    refetchOnMount: "always",
    retry: false,
  })

  const directoryVerified =
    permissions.canRead &&
    suppliersQuery.isSuccess &&
    !suppliersQuery.isError &&
    !suppliersQuery.isFetching

  const suppliers = directoryVerified
    ? suppliersQuery.data?.items ?? []
    : []
  const total = directoryVerified
    ? suppliersQuery.data?.total
    : undefined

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
    if (
      !permissions.mutationsReady ||
      !permissions.canDispatchMutation("suppliers.create")
    ) return
    if (
      !permissions.canCreate ||
      getRegistrationRecovery(registrationScope).busy ||
      getRegistrationRecovery(registrationScope).attempt
    ) return

    setForm(emptySupplierForm)
    setFormError(null)
    setRegistrationNotice(null)
    setFormOpen(true)
  }

  async function executeRegistration(retry = false) {
    if (
      !permissions.mutationsReady ||
      !permissions.canDispatchMutation("suppliers.create")
    ) return
    if (
      !registrationMounted.current ||
      !registrationAccess.current ||
      registrationScopeRef.current !== registrationScope ||
      registrationGenerationRef.current !== currentSessionGeneration() ||
      registrationGeneration !== currentSessionGeneration() ||
      getRegistrationRecovery(registrationScope).busy ||
      !permissions.canCreate
    ) return

    const generation = currentSessionGeneration()
    const revision = registrationRevision.current
    const scope = registrationScope

    function canPublish() {
      return (
        registrationMounted.current &&
        registrationAccess.current &&
        registrationRevision.current === revision &&
        registrationScopeRef.current === scope &&
        currentSessionGeneration() === generation
      )
    }

    let attempt: RegistrationAttempt | null =
      getRegistrationRecovery(scope).attempt

    if (retry) {
      if (
        !attempt ||
        attempt.generation !== generation ||
        attempt.scope !== scope
      ) return

      if (
        attempt.hasCategory &&
        !registrationReadAccess.current
      ) return
    } else {
      if (attempt) return

      if (!form.name.trim()) {
        setFormError("Supplier name is required.")
        return
      }

      if (
        form.category_id &&
        !registrationReadAccess.current
      ) {
        setFormError("Category access is required for this selection.")
        return
      }

      attempt = {
        key: crypto.randomUUID(),
        body: prepareSupplierRegistration(form),
        generation,
        scope,
        hasCategory: Boolean(form.category_id),
      }

    }

    if (
      !permissions.canDispatchMutation("suppliers.create") ||
      (attempt.hasCategory &&
        !permissions.canDispatchMutation("suppliers.read"))
    ) return

    if (!beginRegistrationAttempt(attempt, retry)) return

    let resolved = false
    setFormError(null)
    setRegistrationNotice(null)

    try {
      const result = await createSupplier(
        attempt.body,
        attempt.key,
      )

      assertCurrentSession(generation)

      if (
        !result ||
        typeof result.id !== "string" ||
        !result.id ||
        typeof result.supplier_code !== "string" ||
        !/^SUP-[0-9]{6,19}$/.test(result.supplier_code) ||
        result.status !== "active" ||
        !Number.isSafeInteger(result.version) ||
        result.version < 1 ||
        !Array.isArray(result.warnings)
      ) {
        throw new Error("Registration response could not be verified.")
      }

      resolved = true

      if (
        registrationMounted.current &&
        registrationScopeRef.current === scope &&
        currentSessionGeneration() === generation
      ) {
        setFormOpen(false)
        setForm(emptySupplierForm)
      }

      if (canPublish()) {
        const duplicate = result.warnings.some(
          warning => warning?.code === "duplicate_name",
        )

        setRegistrationNotice(
          duplicate
            ? `Supplier registered successfully. Code: ${result.supplier_code}. Warning: a supplier with this name already exists.`
            : `Supplier registered successfully. Code: ${result.supplier_code}.`,
        )
      }

      void queryClient.invalidateQueries({
        queryKey: ["suppliers"],
      }).catch(() => undefined)

    } catch (err) {
      if (
        generation !== currentSessionGeneration() ||
        registrationScopeRef.current !== scope ||
        !registrationMounted.current
      ) return

      // A first-attempt validation rejection permits correction.
      // A later rejection must not discard an uncertain original request.
      const definitiveRejection =
        !retry &&
        err instanceof SupplierRequestError &&
        (err.status === 400 || err.status === 422)

      if (definitiveRejection) {
        resolved = true

        if (canPublish()) {
          setFormError(err.message)
        }
      } else {
        setFormOpen(false)
        setForm(emptySupplierForm)

        if (canPublish()) {
          setRegistrationNotice(
            "Registration could not be confirmed. Retry the original request before registering another supplier.",
          )
        }
      }
    } finally {
      finishRegistrationAttempt(attempt, resolved)
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    await executeRegistration()
  }

  const archiveLock = useRef(false)
  const archiveRefreshLock = useRef(false)
  const archiveRefreshRequiredRef = useRef(false)
  const [archiveRefreshRequired, setArchiveRefreshRequired] =
    useState(false)
  const [archiveRefreshing, setArchiveRefreshing] =
    useState(false)
  const archiveRevision = useRef(0)
  const canArchiveSupplier =
    permissions.canRead && permissions.canArchive

  const archiveAccess = useRef(canArchiveSupplier)
  const archiveContext = JSON.stringify([canArchiveSupplier, registrationScope, registrationGeneration])
  const [renderedArchiveContext, setRenderedArchiveContext] = useState(archiveContext)
  if (renderedArchiveContext !== archiveContext) {
    setRenderedArchiveContext(archiveContext)
    setSupplierToArchive(null)
    setActionError(null)
  }

  useLayoutEffect(() => {
    archiveAccess.current = canArchiveSupplier
    archiveRevision.current += 1
  }, [
    canArchiveSupplier,
    registrationScope,
    registrationGeneration,
  ])

  const archiveAvailable =
    canArchiveSupplier &&
    directoryVerified &&
    !suppliersQuery.isPlaceholderData &&
    search.trim() === debouncedSearch &&
    !archivingId &&
    !archiveRefreshing &&
    !archiveRefreshRequired

  function requireArchiveRefresh() {
    archiveRefreshRequiredRef.current = true
    setArchiveRefreshRequired(true)
  }

  async function reloadArchiveDirectory() {
    if (
      !archiveAccess.current ||
      !canArchiveSupplier ||
      archiveLock.current ||
      archiveRefreshLock.current ||
      !archiveRefreshRequiredRef.current
    ) return

    const generation = currentSessionGeneration()
    const scope = registrationScope
    const revision = archiveRevision.current

    function canPublish() {
      return (
        registrationMounted.current &&
        archiveAccess.current &&
        registrationScopeRef.current === scope &&
        archiveRevision.current === revision &&
        currentSessionGeneration() === generation
      )
    }

    archiveRefreshLock.current = true
    setArchiveRefreshing(true)

    try {
      const result = await suppliersQuery.refetch({
        throwOnError: true,
      })

      if (!canPublish()) return

      if (
        !result.isSuccess ||
        result.isError ||
        result.isPlaceholderData ||
        !result.data ||
        !Array.isArray(result.data.items)
      ) {
        throw new Error("Directory verification failed.")
      }

      archiveRefreshRequiredRef.current = false
      setArchiveRefreshRequired(false)
      setActionError(null)

    } catch {
      if (canPublish()) {
        setActionError(
          "Unable to refresh supplier records. Reload the directory before continuing."
        )
      }
    } finally {
      archiveRefreshLock.current = false

      if (registrationMounted.current) {
        setArchiveRefreshing(false)
      }
    }
  }

  async function confirmArchive() {
    if (
      !permissions.mutationsReady ||
      !permissions.canDispatchMutation("suppliers.read", "suppliers.archive")
    ) return
    if (
      !supplierToArchive ||
      archivingId ||
      archiveLock.current ||
      archiveRefreshLock.current ||
      archiveRefreshRequiredRef.current ||
      !archiveAccess.current ||
      !canArchiveSupplier
    ) return

    const target = supplierToArchive

    const current = suppliers.find(
      supplier => supplier.id === target.id
    )

    if (
      !directoryVerified ||
      suppliersQuery.isPlaceholderData ||
      search.trim() !== debouncedSearch ||
      !current ||
      !["active", "inactive"].includes(current.status) ||
      current.status !== target.status ||
      current.version !== target.version
    ) {
      setSupplierToArchive(null)
      setActionError(
        "Supplier details have changed or could not be verified. Review the latest record before archiving."
      )

      requireArchiveRefresh()

      return
    }

    const generation = currentSessionGeneration()
    const revision = archiveRevision.current
    const scope = registrationScope

    function sameSession() {
      return (
        registrationMounted.current &&
        currentSessionGeneration() === generation &&
        registrationScopeRef.current === scope
      )
    }

    function canPublish() {
      return (
        sameSession() &&
        archiveAccess.current &&
        archiveRevision.current === revision
      )
    }

    archiveLock.current = true
    setArchivingId(target.id)
    setActionError(null)

    try {
      const result = await archiveSupplier(
        target.id,
        target.version,
      )

      assertCurrentSession(generation)

      if (
        !result ||
        result.id !== target.id ||
        result.business_id !== target.business_id ||
        result.supplier_code !== target.supplier_code ||
        result.version !== target.version + 1 ||
        result.status !== "archived"
      ) {
        throw new Error("Archive response could not be verified.")
      }

      if (canPublish()) {
        setSupplierToArchive(null)
      }

    } catch (err) {
      if (canPublish()) {
        setSupplierToArchive(null)

        setActionError(
          err instanceof SupplierRequestError &&
          err.status === 409
            ? "Supplier details have changed. Review the latest record before archiving again."
            : "Archiving could not be confirmed. Check the latest supplier status before trying again."
        )
      }
    } finally {
      try {
        if (sameSession()) {
          await queryClient.invalidateQueries({
            queryKey: ["suppliers"],
          }, {
            throwOnError: true,
          })
        }
      } catch {
        if (sameSession()) {
          requireArchiveRefresh()
        }

        if (canPublish()) {
          setActionError(
            "Unable to refresh supplier records. Reload the directory before continuing."
          )
        }
      } finally {
        archiveLock.current = false

        if (registrationMounted.current) {
          setArchivingId(null)
        }
      }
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
        <div className="flex flex-wrap gap-2">
          {permissions.canRead ? (
            <Link
              href="/suppliers/categories"
              className="inline-flex h-9 items-center justify-center gap-2 rounded-md border border-input bg-background px-4 text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <Tags className="size-4" aria-hidden="true" />
              Manage Categories
            </Link>
          ) : null}

          {permissions.canCreate ? (
            <Button
              onClick={openAddForm}
              disabled={!permissions.mutationsReady || saving || registrationUnresolved}
            >
              <Truck aria-hidden="true" />
              Add Supplier
            </Button>
          ) : null}
        </div>
      </div>

      {permissions.isLoading ? (
        <p role="status" className="text-sm text-muted-foreground">
          Verifying supplier permissions...
        </p>
      ) : !permissions.verified ? (
        <Feedback>
          {permissions.isError
            ? "Unable to verify supplier permissions."
            : "Verifying supplier permissions..."}
          {permissions.isError ? (
            <Button
              variant="outline"
              onClick={() => void permissions.refetch()}
            >
              Retry
            </Button>
          ) : null}
        </Feedback>
      ) : !permissions.canRead ? (
        <Feedback>
          You do not have permission to view the supplier directory.
        </Feedback>
      ) : null}

      {permissions.canCreate && registrationNotice ? (
        <Feedback
          variant={
            registrationNotice.startsWith("Supplier registered successfully.")
              ? registrationNotice.includes("Warning:")
                ? "info"
                : "success"
              : "error"
          }
        >
          {registrationNotice}
        </Feedback>
      ) : null}

      {permissions.canCreate && registrationUnresolved ? (
        <Card className="rounded-lg">
          <CardHeader>
            <CardTitle>Unconfirmed supplier registration</CardTitle>
            <CardDescription>
              The previous request may already have succeeded.
              Retry the original request to verify its outcome
              without creating a second supplier.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {recovery.attempt?.hasCategory &&
             !permissions.canRead ? (
              <Feedback>
                Category access must be restored before retrying
                this registration.
              </Feedback>
            ) : null}

            <Button
              type="button"
              variant="outline"
              disabled={
                !permissions.mutationsReady ||
                saving ||
                (Boolean(recovery.attempt?.hasCategory) &&
                 !permissions.canRead)
              }
              onClick={() => void executeRegistration(true)}
            >
              {saving ? "Verifying..." : "Retry Original Registration"}
            </Button>
          </CardContent>
        </Card>
      ) : null}

      {permissions.canRead ? (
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

          {archiveRefreshRequired && canArchiveSupplier ? (
            <div className="space-y-2">
              <Feedback>
                Archive actions are paused until supplier records
                have been refreshed successfully.
              </Feedback>
              <Button
                type="button"
                variant="outline"
                disabled={archiveRefreshing || Boolean(archivingId)}
                onClick={() => void reloadArchiveDirectory()}
              >
                {archiveRefreshing
                  ? "Refreshing..."
                  : "Reload Supplier Directory"}
              </Button>
            </div>
          ) : null}

          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <Input
              aria-label="Search suppliers"
              placeholder="Search code, name, contact, phone or city..."
              className="w-full sm:max-w-sm"
              maxLength={255}
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />

            <NativeSelect
              aria-label="Filter supplier status"
              className="w-full sm:w-44"
              value={statusFilter}
              onChange={(event) => {
                setPage(0)
                setStatusFilter(
                  event.target.value as "" | "active" | "inactive" | "archived"
                )
              }}
            >
              <option value="">All statuses</option>
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
              <option value="archived">Archived</option>
            </NativeSelect>

            <SupplierCategoryPicker
              label="Filter supplier category"
              placeholder="All categories"
              value={categoryFilter}
              activeOnly={false}
              onChange={(value) => {
                setPage(0)
                setCategoryFilter(value)
              }}
            />

            {search || statusFilter || categoryFilter ? (
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setPage(0)
                  setSearch("")
                  setDebouncedSearch("")
                  setStatusFilter("")
                  setCategoryFilter("")
                }}
              >
                Clear filters
              </Button>
            ) : null}
          </div>
          <SupplierTable
            renderReactivation={supplier => <ReactivateSupplierAction supplier={supplier}
                scope={JSON.stringify([identity.id, identity.business_id, identity.role_id, currentSessionGeneration()])}
                allowed={permissions.canRead && permissions.canReactivate}
                ready={permissions.mutationsReady}
                canDispatch={permissions.canDispatchMutation} />}
            suppliers={suppliers}
            loading={suppliersQuery.isLoading || suppliersQuery.isFetching}
            canArchive={directoryVerified && permissions.canArchive}
            archiveDisabled={!permissions.mutationsReady || !archiveAvailable}
            sortBy={sortBy}
            sortOrder={sortOrder}
            onSort={handleSort}
            archivingId={archivingId}
            onArchive={(supplier) => {
              if (
                permissions.mutationsReady &&
                archiveAvailable &&
                archiveAccess.current &&
                !archiveLock.current &&
                !archiveRefreshLock.current &&
                !archiveRefreshRequiredRef.current &&
                ["active", "inactive"].includes(supplier.status)
              ) {
                setSupplierToArchive(supplier)
              }
            }}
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
      ) : null}

      {formOpen && permissions.canCreate && !registrationUnresolved ? (
        <SupplierFormDialog
          editingSupplier={null}
          canReadCategories={permissions.canRead}
          canCreateCategories={
            permissions.canCreate &&
            permissions.canRead &&
            permissions.canManageCategories
          }
          mutationsReady={permissions.mutationsReady}
          canDispatchCategoryMutation={() =>
            permissions.canDispatchMutation(
              "suppliers.read",
              "suppliers.create",
              "suppliers.category.manage"
            )
          }
          submissionBlocked={
            !permissions.mutationsReady ||
            Boolean(form.category_id) && !permissions.canRead
          }
          form={form}
          formError={formError}
          saving={saving}
          onFormChange={setForm}
          onClose={() => setFormOpen(false)}
          onSubmit={handleSubmit}
        />
      ) : null}

      {supplierToArchive &&
        permissions.canRead &&
        permissions.canArchive ? (
        <ArchiveSupplierDialog
          supplier={supplierToArchive}
          archiving={archivingId === supplierToArchive.id}
          disabled={!permissions.mutationsReady || !archiveAvailable}
          onCancel={() => setSupplierToArchive(null)}
          onConfirm={confirmArchive}
        />
      ) : null}
    </main>
  )
}
