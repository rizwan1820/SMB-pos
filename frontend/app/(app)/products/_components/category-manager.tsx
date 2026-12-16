"use client"

import { Table } from "@/components/ui/table"

import { FormEvent, useEffect, useState } from "react"
import { useQuery } from "@tanstack/react-query"
import { CatalogPager } from "@/components/ui/catalog-pager"
import { SortableHeading } from "@/components/ui/sortable-heading"
import { LoadingState } from "@/components/ui/skeleton"
import { Feedback } from "@/components/ui/feedback"
import { ArchiveConfirmation } from "@/components/ui/archive-confirmation"
import {
  DEFAULT_PAGE_SIZE,
  clampPage,
  type PageSize,
  type SortOrder,
} from "@/lib/pagination"
import {
  getCategoriesPage,
  type CategorySortField,
} from "../_lib/product-api"
import { Archive, Edit, Loader2, Plus, Save, X } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import type { Category } from "@/app/(app)/products/_lib/product-types"

type CategoryManagerProps = {
  canCreate: boolean
  canUpdate: boolean
  savingId: string | null
  creating: boolean
  onCreate: (name: string) => Promise<boolean>
  onUpdate: (category: Category, name: string) => Promise<boolean>
  onArchive: (category: Category) => Promise<boolean>
}

export function CategoryManager({
  canCreate,
  canUpdate,
  savingId,
  creating,
  onCreate,
  onUpdate,
  onArchive,
}: CategoryManagerProps) {
  const [archiveTarget, setArchiveTarget] = useState<Category | null>(null)
  const [newName, setNewName] = useState("")
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editingName, setEditingName] = useState("")

  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState<PageSize>(DEFAULT_PAGE_SIZE)
  const [search, setSearch] = useState("")
  const [debouncedSearch, setDebouncedSearch] = useState("")
  const [sortBy, setSortBy] = useState<CategorySortField>("name")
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

  function handleSort(field: CategorySortField) {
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

  const categoriesQuery = useQuery({
    queryKey: ["categories", "paginated", {
      search: debouncedSearch,
      page,
      pageSize,
      sortBy,
      sortOrder,
    }],
    queryFn: ({ signal }) => getCategoriesPage({
      search: debouncedSearch,
      page,
      pageSize,
      sortBy,
      sortOrder,
    }, signal),
  })

  const categories = categoriesQuery.data?.items ?? []
  const total = categoriesQuery.data?.total

  if (
    total !== undefined &&
    categoriesQuery.isSuccess &&
    !categoriesQuery.isFetching &&
    !categoriesQuery.isPlaceholderData
  ) {
    const validPage = clampPage(page, total, pageSize)
    if (validPage !== page) setPage(validPage)
  }


  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (!canCreate || creating || savingId || !newName.trim()) {
      return
    }

    if (await onCreate(newName)) setNewName("")
  }

  async function handleUpdate(category: Category) {
    if (!canUpdate || creating || savingId || !editingName.trim()) {
      return
    }

    if (!(await onUpdate(category, editingName))) return
    setEditingId(null)
    setEditingName("")
  }

  async function confirmArchive(category: Category) {
    if (!canUpdate || creating || savingId) return
    setArchiveTarget(null)
    await onArchive(category)
  }

  return (
    <div className="space-y-4">
      {canCreate && <form className="flex gap-2" onSubmit={handleCreate}>
        <Input
          value={newName}
          placeholder="New category name"
          onChange={(event) => setNewName(event.target.value)}
        />
        <Button type="submit" disabled={creating || Boolean(savingId) || !newName.trim()}>
          {creating ? <Loader2 className="animate-spin" /> : <Plus />}
          Add
        </Button>
      </form>}

      <Input
        aria-label="Search categories"
        placeholder="Search categories by name..."
        className="max-w-sm"
        value={search}
        onChange={(event) => setSearch(event.target.value)}
      />

      {categoriesQuery.isError ? (
        <Feedback>
          {categoriesQuery.error instanceof Error
            ? categoriesQuery.error.message
            : "Unable to load categories."}
        </Feedback>
      ) : null}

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
              <th className="px-4 py-3 text-right font-medium">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {categoriesQuery.isLoading ? (
              <tr>
                <td colSpan={3} className="px-4 py-8 text-center">
                  <LoadingState label="Loading categories..." />
                </td>
              </tr>
            ) : categoriesQuery.isError ? (
              <tr>
                <td colSpan={3} className="px-4 py-8 text-center">
                  <Button
                    variant="outline"
                    onClick={() => void categoriesQuery.refetch()}
                  >
                    Retry
                  </Button>
                </td>
              </tr>
            ) : categories.length === 0 ? (
              <tr>
                <td
                  colSpan={3}
                  className="px-4 py-8 text-center text-muted-foreground"
                >
                  No categories found.
                </td>
              </tr>
            ) : (
              categories.map((category) => {
                const isEditing = editingId === category.id
                const isSaving = savingId === category.id

                return (
                  <tr key={category.id} className="bg-card">
                    <td className="px-4 py-3">
                      {isEditing && canUpdate ? (
                        <Input
                          value={editingName}
                          onChange={(event) =>
                            setEditingName(event.target.value)
                          }
                        />
                      ) : (
                        <span className="font-medium">{category.name}</span>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <span className="inline-flex rounded-md bg-muted px-2 py-1 text-xs font-medium capitalize text-muted-foreground">
                        {category.status ?? "active"}
                      </span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-2">
                        {canUpdate && (
                        isEditing ? (
                          <>
                            <Button
                              type="button"
                              size="icon-sm"
                              variant="outline"
                              aria-label={`Save ${category.name}`}
                              disabled={creating || Boolean(savingId)}
                              onClick={() => handleUpdate(category)}
                            >
                              {isSaving ? (
                                <Loader2 className="animate-spin" />
                              ) : (
                                <Save />
                              )}
                            </Button>
                            <Button
                              type="button"
                              size="icon-sm"
                              variant="ghost"
                              aria-label="Cancel category edit"
                              onClick={() => {
                                setEditingId(null)
                                setEditingName("")
                              }}
                            >
                              <X />
                            </Button>
                          </>
                        ) : (
                          <>
                            <Button
                              type="button"
                              size="icon-sm"
                              variant="outline"
                              aria-label={`Edit ${category.name}`}
                              disabled={creating || Boolean(savingId)}
                              onClick={() => {
                                setEditingId(category.id)
                                setEditingName(category.name)
                              }}
                            >
                              <Edit />
                            </Button>
                            <Button
                              type="button"
                              size="icon-sm"
                              variant="destructive"
                              aria-label={`Archive ${category.name}`}
                              disabled={
                                category.status === "archived" || creating || Boolean(savingId)
                              }
                              onClick={() => setArchiveTarget(category)}
                            >
                              {isSaving ? (
                                <Loader2 className="animate-spin" />
                              ) : (
                                <Archive />
                              )}
                            </Button>
                          </>
                        )
                        )}
                      </div>
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </Table>
      </div>

      {!categoriesQuery.isError ? (
        <CatalogPager
          page={page}
          pageSize={pageSize}
          total={total ?? 0}
          loading={categoriesQuery.isFetching}
          onPage={setPage}
          onPageSize={handlePageSize}
        />
      ) : null}

      {archiveTarget && (
        <ArchiveConfirmation
          name={archiveTarget.name}
          resource="category"
          disabled={!canUpdate || creating || Boolean(savingId)}
          onCancel={() => setArchiveTarget(null)}
          onConfirm={() => void confirmArchive(archiveTarget)}
        />
      )}
    </div>
  )
}
