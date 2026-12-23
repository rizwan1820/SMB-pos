"use client"

import Link from "next/link"
import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore } from "react"
import {
  currentSessionGeneration,
  subscribeSessionRetirement,
} from "@/components/session-cache"
import { useQuery } from "@tanstack/react-query"
import { ArrowLeft, Plus, Edit, Archive } from "lucide-react"
import { ArchiveConfirmation } from "@/components/ui/archive-confirmation"
import { useSupplierCategoryMutations } from "../_lib/use-supplier-category-mutations"
import type { SupplierCategory } from "../_lib/supplier-types"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { NativeSelect } from "@/components/ui/native-select"
import { Feedback } from "@/components/ui/feedback"
import { Table } from "@/components/ui/table"
import { LoadingState } from "@/components/ui/skeleton"
import { CatalogPager } from "@/components/ui/catalog-pager"
import { SortableHeading } from "@/components/ui/sortable-heading"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"

import { useWorkspaceIdentity } from "@/components/workspace-identity"
import {
  DEFAULT_PAGE_SIZE,
  clampPage,
  type PageSize,
  type SortOrder,
} from "@/lib/pagination"

import { useSupplierPermissions } from "../_lib/use-supplier-permissions"
import {
  getSupplierCategoriesPage,
  type SupplierCategorySortField,
} from "../_lib/supplier-api"

export default function SupplierCategoriesPage() {
  const identity = useWorkspaceIdentity()
  const permissions = useSupplierPermissions()
  const canManage =
    permissions.canRead && permissions.canManageCategories

  const mutations = useSupplierCategoryMutations(
    canManage,
    () => permissions.canDispatchMutation(
      "suppliers.read",
      "suppliers.category.manage"
    )
  )

  const [newName, setNewName] = useState("")
  const [editing, setEditing] = useState<SupplierCategory | null>(null)
  const [editingName, setEditingName] = useState("")
  const [archiveTarget, setArchiveTarget] =
    useState<SupplierCategory | null>(null)

  const generation = useSyncExternalStore(
    subscribeSessionRetirement,
    currentSessionGeneration,
    currentSessionGeneration,
  )

  const scope = JSON.stringify([
    identity.id,
    identity.business_id,
    identity.role_id,
    generation,
  ])

  const draftScope = useRef(scope)

  useLayoutEffect(() => {
    const scopeChanged = draftScope.current !== scope
    draftScope.current = scope

    if (!canManage || scopeChanged) {
      setEditing(null)
      setEditingName("")
      setArchiveTarget(null)
      setNewName("")
    }
  }, [canManage, scope])

  const [search, setSearch] = useState("")
  const [debouncedSearch, setDebouncedSearch] = useState("")
  const [status, setStatus] = useState<
    "" | "active" | "archived"
  >("")
  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState<PageSize>(
    DEFAULT_PAGE_SIZE
  )
  const [sortBy, setSortBy] =
    useState<SupplierCategorySortField>("name")
  const [sortOrder, setSortOrder] =
    useState<SortOrder>("asc")

  useEffect(() => {
    const value = search.trim()

    if (value === debouncedSearch) return

    const timer = window.setTimeout(() => {
      setPage(0)
      setDebouncedSearch(value)
    }, 250)

    return () => window.clearTimeout(timer)
  }, [search, debouncedSearch])

  const categoriesQuery = useQuery({
    queryKey: [
      "supplier-categories",
      "management",
      identity.id,
      identity.business_id,
      identity.role_id,
      {
        search: debouncedSearch,
        status,
        page,
        pageSize,
        sortBy,
        sortOrder,
      },
    ],
    queryFn: ({ signal }) =>
      getSupplierCategoriesPage({
        search: debouncedSearch,
        status: status || undefined,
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

  const verified =
    permissions.canRead &&
    categoriesQuery.isSuccess &&
    !categoriesQuery.isError &&
    !categoriesQuery.isFetching &&
    !categoriesQuery.isPlaceholderData &&
    search.trim() === debouncedSearch

  const categories = verified
    ? categoriesQuery.data?.items ?? []
    : []

  const total = verified
    ? categoriesQuery.data?.total ?? 0
    : 0

  if (verified) {
    const validPage = clampPage(page, total, pageSize)

    if (validPage !== page) {
      setPage(validPage)
    }
  }

  async function handleCreate() {
    if (!permissions.mutationsReady) return
    if (
      !canManage || mutations.busy ||
      editing || archiveTarget ||
      mutations.unresolvedName || mutations.uncertain ||
      !newName.trim()
    ) return

    const result = await mutations.create(newName)

    if (result) setNewName("")
  }

  function beginEdit(category: SupplierCategory) {
    if (!permissions.mutationsReady) return
    if (
      !canManage || !verified || mutations.busy ||
      mutations.unresolvedName || mutations.uncertain ||
      editing || archiveTarget ||
      category.status !== "active"
    ) return

    mutations.clearFeedback()
    setArchiveTarget(null)
    setEditing({ ...category })
    setEditingName(category.name)
  }

  function cancelEdit() {
    if (mutations.busy || mutations.uncertain) return

    setEditing(null)
    setEditingName("")
    mutations.clearFeedback()
  }

  function matchesCurrentVersion(original: SupplierCategory) {
    return categories.some(category =>
      category.id === original.id &&
      category.version === original.version &&
      category.status === "active"
    )
  }

  async function reloadAfterConflict() {
    if (!canManage || mutations.busy || mutations.uncertain) return

    setEditing(null)
    setEditingName("")
    setArchiveTarget(null)
    mutations.clearFeedback()

    await categoriesQuery.refetch()
  }

  async function saveEdit() {
    if (!permissions.mutationsReady) return
    if (
      !canManage || !verified || !editing ||
      mutations.busy || mutations.conflict ||
      mutations.unresolvedName || mutations.uncertain ||
      !editingName.trim()
    ) return

    if (!matchesCurrentVersion(editing)) return

    const result = await mutations.update(editing, editingName)

    if (result) {
      setEditing(null)
      setEditingName("")
    }
  }

  function beginArchive(category: SupplierCategory) {
    if (!permissions.mutationsReady) return
    if (
      !canManage || !verified || mutations.busy ||
      mutations.unresolvedName || mutations.uncertain ||
      editing || archiveTarget ||
      category.status !== "active"
    ) return

    mutations.clearFeedback()
    setEditing(null)
    setEditingName("")
    setArchiveTarget({ ...category })
  }

  async function confirmArchive() {
    if (!permissions.mutationsReady) return
    if (
      !canManage || !verified || !archiveTarget ||
      mutations.busy || mutations.conflict ||
      mutations.unresolvedName
    ) return

    if (!matchesCurrentVersion(archiveTarget)) return

    const result = await mutations.archive(archiveTarget)

    if (result) setArchiveTarget(null)
  }

  function handleSort(field: SupplierCategorySortField) {
    setPage(0)
    setSortOrder(
      field === sortBy && sortOrder === "asc"
        ? "desc"
        : "asc"
    )
    setSortBy(field)
  }

  return (
    <main className="space-y-5">
      <Link
        href="/suppliers"
        className="inline-flex h-9 items-center justify-center gap-2 rounded-md px-3 text-sm font-medium transition-colors hover:bg-accent hover:text-accent-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        Back to Suppliers
      </Link>

      <div>
        <h1 className="text-2xl font-semibold tracking-normal">
          Supplier Categories
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Organize suppliers into business-specific categories.
        </p>
      </div>

      {canManage && mutations.uncertain ? <div className="space-y-2" role="status">
        <Feedback>{mutations.error ?? "Outcome unconfirmed. Your draft is retained."}</Feedback>
        {mutations.uncertain.draftName !== undefined ? <p>Retained draft name: {mutations.uncertain.draftName}</p> : null}
        <Button variant="outline" disabled={mutations.busy || !permissions.mutationsReady}
          onClick={() => void mutations.verifyCurrent()}>Verify current category</Button>
        {mutations.uncertain.current ? <Button variant="outline" disabled={mutations.busy || !permissions.mutationsReady}
          onClick={() => {
            if (!mutations.acknowledgeRecovery()) return
            setEditing(null)
            setEditingName("")
            setArchiveTarget(null)
            void categoriesQuery.refetch()
          }}>I reviewed the current category; close draft</Button> : null}
      </div> : null}

      {permissions.isLoading ? (
        <p role="status" className="text-sm text-muted-foreground">
          Verifying supplier permissions...
        </p>
      ) : !permissions.verified ? (
        <div className="space-y-3">
          <Feedback>
            {permissions.isError
              ? "Unable to verify supplier permissions."
              : "Verifying supplier permissions..."}
          </Feedback>

          {permissions.isError ? (
            <Button
              variant="outline"
              onClick={() => void permissions.refetch()}
            >
              Retry
            </Button>
          ) : null}
        </div>
      ) : !permissions.canRead ? (
        <Feedback>
          You do not have permission to view supplier categories.
        </Feedback>
      ) : (
        <Card className="rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>Category Directory</CardTitle>
            <CardDescription>
              Browse active and archived supplier categories.
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-4">
            {canManage && (
              <div className="space-y-3 rounded-lg border p-4">
                <p className="text-sm font-medium">
                  Create supplier category
                </p>

                <form
                  className="flex flex-col gap-2 sm:flex-row"
                  onSubmit={event => {
                    event.preventDefault()
                    void handleCreate()
                  }}
                >
                  <Input
                    aria-label="New category name"
                    placeholder="Enter category name"
                    maxLength={100}
                    required
                    value={newName}
                    disabled={
                      mutations.busy ||
                      Boolean(mutations.unresolvedName)
                    }
                    onChange={event => setNewName(event.target.value)}
                  />

                  <Button
                    type="submit"
                    disabled={
                      !permissions.mutationsReady ||
                      mutations.busy ||
                      !newName.trim() ||
                      Boolean(mutations.unresolvedName) ||
                      Boolean(editing) ||
                      Boolean(archiveTarget)
                    }
                  >
                    <Plus aria-hidden="true" />
                    {mutations.busy ? "Processing..." : "Add Category"}
                  </Button>
                </form>

                {mutations.unresolvedName && !mutations.busy && (
                  <div className="space-y-2">
                    <Feedback>
                      A category creation request remains unresolved.
                      Retry the original request before creating another.
                    </Feedback>
                    <Button
                      type="button"
                      variant="outline"
                      disabled={!permissions.mutationsReady}
                      onClick={() => {
                        if (!permissions.mutationsReady) return
                        const name = mutations.unresolvedName
                        if (
                          !name || !canManage ||
                          mutations.busy ||
                          editing || archiveTarget
                        ) return

                        setNewName(name)
                        void mutations.create(name).then(result => {
                          if (result) setNewName("")
                        })
                      }}
                    >
                      Retry Original Request
                    </Button>
                  </div>
                )}
              </div>
            )}

            {canManage && mutations.error && !mutations.uncertain && (
              <Feedback>{mutations.error}</Feedback>
            )}

            {canManage && !mutations.uncertain && (
              mutations.conflict ||
              (verified && editing && !matchesCurrentVersion(editing)) ||
              (verified && archiveTarget && !matchesCurrentVersion(archiveTarget))
            ) && (
              <div role="alert" className="space-y-3 rounded-lg border p-4">
                <p className="text-sm font-medium">
                  Reload category before continuing
                </p>
                <p className="text-sm text-muted-foreground">
                  Your pending changes have not been confirmed.
                  The category may have changed, moved outside the
                  current results, or conflicted with existing data.
                  Reload and review the latest record before trying again.
                </p>
                <Button
                  type="button"
                  variant="outline"
                  disabled={mutations.busy || Boolean(mutations.uncertain)}
                  onClick={() => void reloadAfterConflict()}
                >
                  Discard Draft and Reload
                </Button>
              </div>
            )}
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <Input
                aria-label="Search supplier categories"
                placeholder="Search categories..."
                maxLength={100}
                className="w-full sm:max-w-sm"
                value={search}
                onChange={event => setSearch(event.target.value)}
              />

              <NativeSelect
                aria-label="Filter category status"
                className="w-full sm:w-44"
                value={status}
                onChange={event => {
                  setPage(0)
                  setStatus(
                    event.target.value as "" | "active" | "archived"
                  )
                }}
              >
                <option value="">All statuses</option>
                <option value="active">Active</option>
                <option value="archived">Archived</option>
              </NativeSelect>

              {search || status ? (
                <Button
                  variant="outline"
                  onClick={() => {
                    setSearch("")
                    setDebouncedSearch("")
                    setStatus("")
                    setPage(0)
                  }}
                >
                  Clear filters
                </Button>
              ) : null}
            </div>

            {categoriesQuery.isError ? (
              <div className="space-y-3">
                <Feedback>
                  Unable to load supplier categories.
                </Feedback>
                <Button
                  variant="outline"
                  onClick={() => void categoriesQuery.refetch()}
                >
                  Retry
                </Button>
              </div>
            ) : (
              <>
                <div className="overflow-hidden rounded-lg border">
                  <Table className="w-full text-left text-sm">
                    <thead className="bg-muted/60 text-xs uppercase text-muted-foreground">
                      <tr>
                        <SortableHeading
                          active={sortBy === "name"}
                          order={sortOrder}
                          onSort={() => handleSort("name")}
                        >
                          Name
                        </SortableHeading>

                        <SortableHeading
                          active={sortBy === "status"}
                          order={sortOrder}
                          onSort={() => handleSort("status")}
                        >
                          Status
                        </SortableHeading>
                        {canManage && (
                          <th className="px-4 py-3 text-right font-medium">
                            Actions
                          </th>
                        )}
                      </tr>
                    </thead>

                    <tbody className="divide-y">
                      {!verified ? (
                        <tr>
                          <td colSpan={canManage ? 3 : 2} className="px-4 py-8 text-center">
                            <LoadingState label="Loading categories..." />
                          </td>
                        </tr>
                      ) : categories.length === 0 ? (
                        <tr>
                          <td colSpan={canManage ? 3 : 2} className="px-4 py-8 text-center text-muted-foreground">
                            No supplier categories found.
                          </td>
                        </tr>
                      ) : (
                        categories.map(category => (
                          <tr key={category.id} className="bg-card">
                            <td className="px-4 py-3 font-medium">
                              {canManage && editing?.id === category.id ? (
                                <Input
                                  aria-label="Edit category name"
                                  maxLength={100}
                                  value={editingName}
                                  disabled={mutations.busy || mutations.conflict}
                                  onChange={event =>
                                    setEditingName(event.target.value)
                                  }
                                />
                              ) : category.name}
                            </td>
                            <td className="px-4 py-3">
                              <span className="inline-flex rounded-md bg-muted px-2 py-1 text-xs font-medium capitalize text-muted-foreground">
                                {category.status}
                              </span>
                            </td>

                            {canManage && (
                              <td className="px-4 py-3">
                                <div className="flex flex-wrap justify-end gap-2">
                                  {editing?.id === category.id ? (
                                    <>
                                      <Button
                                        size="sm"
                                        disabled={
                                          !permissions.mutationsReady ||
                                          mutations.busy ||
                                          mutations.conflict ||
                                          !editingName.trim() ||
                                          !matchesCurrentVersion(editing) ||
                                          category.status !== "active"
                                        }
                                        onClick={() => void saveEdit()}
                                      >
                                        Save
                                      </Button>

                                      <Button
                                        size="sm"
                                        variant="outline"
                                        disabled={mutations.busy || Boolean(mutations.uncertain)}
                                        onClick={cancelEdit}
                                      >
                                        Cancel
                                      </Button>
                                    </>
                                  ) : category.status === "active" ? (
                                    <>
                                      <Button
                                        size="icon-sm"
                                        variant="outline"
                                        aria-label={`Edit ${category.name}`}
                                        disabled={
                                          !permissions.mutationsReady ||
                                          mutations.busy ||
                                          Boolean(editing) ||
                                          Boolean(archiveTarget) ||
                                          Boolean(mutations.unresolvedName)
                                        }
                                        onClick={() => beginEdit(category)}
                                      >
                                        <Edit aria-hidden="true" />
                                      </Button>

                                      <Button
                                        size="icon-sm"
                                        variant="destructive"
                                        aria-label={`Archive ${category.name}`}
                                        disabled={
                                          !permissions.mutationsReady ||
                                          mutations.busy ||
                                          Boolean(editing) ||
                                          Boolean(archiveTarget) ||
                                          Boolean(mutations.unresolvedName)
                                        }
                                        onClick={() => beginArchive(category)}
                                      >
                                        <Archive aria-hidden="true" />
                                      </Button>
                                    </>
                                  ) : null}
                                </div>
                              </td>
                            )}
                          </tr>
                        ))
                      )}
                    </tbody>
                  </Table>
                </div>

                <CatalogPager
                  page={page}
                  pageSize={pageSize}
                  total={total}
                  loading={!verified}
                  onPage={setPage}
                  onPageSize={size => {
                    setPage(0)
                    setPageSize(size)
                  }}
                />
              </>
            )}
          </CardContent>
        </Card>
      )}
      {canManage && editing && (
        <div className="flex flex-wrap items-center gap-2">
          <p className="text-sm text-muted-foreground">
            Editing: {editing.name}
          </p>
          <Button
            variant="outline"
            size="sm"
            disabled={mutations.busy || Boolean(mutations.uncertain)}
            onClick={cancelEdit}
          >
            Discard Edit
          </Button>
        </div>
      )}

      {canManage && archiveTarget && !mutations.uncertain && (
        <ArchiveConfirmation
          name={archiveTarget.name}
          resource="category"
          associationLabel="supplier"
          disabled={
            !permissions.mutationsReady ||
            mutations.busy ||
            mutations.conflict ||
            !verified ||
            !matchesCurrentVersion(archiveTarget)
          }
          onCancel={() => {
            if (mutations.busy || mutations.uncertain) return
            setArchiveTarget(null)
            mutations.clearFeedback()
          }}
          onConfirm={() => void confirmArchive()}
        />
      )}
    </main>
  )
}
