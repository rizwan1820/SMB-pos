"use client"

import { useEffect, useRef, useState } from "react"
import { ChevronDown, Pencil, Archive } from "lucide-react"
import { useInfiniteQuery, useQuery, useQueryClient } from "@tanstack/react-query"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Feedback } from "@/components/ui/feedback"
import { ArchiveConfirmation } from "@/components/ui/archive-confirmation"
import {
  createCatalogueAttribute,
  updateCatalogueAttribute,
  archiveCatalogueAttribute,
  getCataloguePage,
  resolveCatalogueAttributes,
  type CatalogueResource,
  type CatalogueAttribute,
} from "../_lib/product-api"

type Props = {
  resource: CatalogueResource
  label: string
  value: string
  onChange: (value: string) => void
  canCreate: boolean
  canUpdate?: boolean
  onMutationBusy?: (busy: boolean) => boolean | void
  disabled?: boolean
  initialName?: string
}

export function CataloguePicker({
  resource,
  label,
  value,
  onChange,
  canCreate,
  canUpdate = false,
  onMutationBusy,
  disabled = false,
  initialName,
}: Props) {
  const queryClient = useQueryClient()
  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState("")
  const [debounced, setDebounced] = useState("")
  const [selected, setSelected] = useState<CatalogueAttribute | null>(null)
  const [creating, setCreating] = useState(false)
  const [newName, setNewName] = useState("")
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [archiveTarget, setArchiveTarget] = useState<CatalogueAttribute | null>(null)
  const inFlight = useRef(false)
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open || archiveTarget) return

    function dismiss(event: PointerEvent) {
      if (!inFlight.current &&
          !containerRef.current?.contains(event.target as Node)) {
        setOpen(false)
      }
    }

    function escape(event: KeyboardEvent) {
      if (event.key === "Escape" && !inFlight.current) {
        event.stopPropagation()
        setOpen(false)
        containerRef.current?.querySelector("button")?.focus()
      }
    }

    document.addEventListener("pointerdown", dismiss)
    document.addEventListener("keydown", escape, true)

    return () => {
      document.removeEventListener("pointerdown", dismiss)
      document.removeEventListener("keydown", escape, true)
    }
  }, [open, archiveTarget])
  const [editing, setEditing] = useState<CatalogueAttribute | null>(null)
  const [editingName, setEditingName] = useState("")

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebounced(search.trim())
    }, 250)
    return () => window.clearTimeout(timer)
  }, [search])

  const query = useInfiniteQuery({
    queryKey: ["catalogue", resource, "picker", debounced],
    queryFn: ({ signal, pageParam }) =>
      getCataloguePage(resource, debounced, pageParam, signal),
    initialPageParam: 0,
    getNextPageParam: (lastPage, pages) =>
      pages.length * 25 < (lastPage.total ?? 0)
        ? pages.length
        : undefined,
    enabled: open && !disabled,
    staleTime: 0,
  })

  const items = Array.from(new Map(
    (query.data?.pages ?? []).flatMap(page => page.items)
      .filter(item => !item.status || item.status === "active")
      .map(item => [item.id, item] as const)
  ).values())

  function select(item: CatalogueAttribute) {
    setSelected(item)
    onChange(item.id)
    setOpen(false)
    setCreating(false)
    setError(null)
  }

  async function create() {
    if (!canCreate || disabled || inFlight.current) return
    const name = newName.trim()
    if (!name || name.length > 100) return

    if (onMutationBusy?.(true) === false) return
    inFlight.current = true
    setPending(true)
    setError(null)

    try {
      const item = await createCatalogueAttribute(resource, name)
      select(item)
      setNewName("")
      void queryClient.invalidateQueries({
        queryKey: ["catalogue", resource],
      })
      void queryClient.invalidateQueries({
        queryKey: ["products"],
      })

      if (resource === "categories") {
        void queryClient.invalidateQueries({
          queryKey: ["categories"],
        })
      }
    } catch (err) {
      setError(err instanceof Error
        ? err.message : `Unable to create ${label.toLowerCase()}.`)
    } finally {
      inFlight.current = false
      setPending(false)
      onMutationBusy?.(false)
    }
  }

  async function mutate(item: CatalogueAttribute, archive: boolean) {
    if (!canUpdate || disabled || inFlight.current) return

    const name = editingName.trim()
    if (!archive && (!name || name.length > 100)) return


    if (onMutationBusy?.(true) === false) return
    inFlight.current = true
    setPending(true)
    setError(null)

    try {
      const result = archive
        ? await archiveCatalogueAttribute(resource, item.id)
        : await updateCatalogueAttribute(resource, item.id, name)

      if (value === item.id) {
        setSelected(result)
      }

      setEditing(null)
      setEditingName("")

      await queryClient.invalidateQueries({
        queryKey: ["catalogue", resource],
      })

      await queryClient.invalidateQueries({
        queryKey: ["products"],
      })

      if (resource === "categories") {
        await queryClient.invalidateQueries({
          queryKey: ["categories"],
        })
      }
    } catch (err) {
      setError(err instanceof Error
        ? err.message : "Unable to update catalogue record.")
    } finally {
      inFlight.current = false
      setPending(false)
      onMutationBusy?.(false)
    }
  }

  const selectedQuery = useQuery({
    queryKey: ["catalogue", resource, "selected", value],
    queryFn: ({ signal }) =>
      resolveCatalogueAttributes(resource, [value], signal),
    enabled: Boolean(value) && selected?.id !== value,
  })

  const resolvedRecord = Array.isArray(selectedQuery.data)
    ? selectedQuery.data.find(item => item.id === value)
    : undefined

  const selectedRecord = selected?.id === value
    ? selected
    : resolvedRecord ?? items.find(item => item.id === value)

  const selectedName = selectedRecord
    ? `${selectedRecord.name}${selectedRecord.status === "archived" ? " (archived)" : ""}`
    : initialName || (
      selectedQuery.isFetching
        ? "Loading selection..."
        : "Existing selection"
    )

  return (
    <div ref={containerRef} className="relative min-w-0 space-y-1.5">
      <Label htmlFor={`picker-${resource}`}>{label}</Label>

      <div className="flex gap-2">
        <Button
          id={`picker-${resource}`}
          type="button"
          variant="outline"
          className="min-w-0 flex-1 justify-between font-normal"
          disabled={disabled || pending}
          aria-expanded={open}
          onClick={() => setOpen(!open)}
        >
          <span className="truncate">
            {value ? selectedName : `Select ${label.toLowerCase()}`}
          </span>
          <ChevronDown className="size-4 opacity-60" aria-hidden="true" />
        </Button>

        {value && (
          <Button
            type="button"
            variant="ghost"
            disabled={disabled || pending}
            aria-label={`Clear ${label.toLowerCase()}`}
            onClick={() => {
              setSelected(null)
              onChange("")
            }}
          >
            Clear
          </Button>
        )}
      </div>

      {open && (
        <div className="absolute inset-x-0 top-full z-40 mt-1 space-y-2 rounded-md border bg-card p-2 shadow-lg">
          <Input
            autoFocus
            aria-label={`Search ${resource}`}
            placeholder={`Search ${resource}...`}
            maxLength={100}
            disabled={pending || disabled}
            value={search}
            onChange={event => setSearch(event.target.value)}
            onKeyDown={event => {
              if (event.key === "Enter") event.preventDefault()
              if (event.key === "Escape" && !pending) setOpen(false)
            }}
          />

          {query.isFetching && !query.isFetchingNextPage ? (
            <p className="text-sm text-muted-foreground">Loading...</p>
          ) : query.isError ? (
            <Feedback>Unable to load {resource}.</Feedback>
          ) : (
            <div className="max-h-44 space-y-0.5 overflow-y-auto overscroll-contain">
              {items.length === 0 && (
                <p className="p-2 text-sm text-muted-foreground">
                  No matching active records.
                </p>
              )}
              {items.map(item => (
                <div key={item.id} className="flex flex-wrap items-center gap-1">
                  {editing?.id === item.id && canUpdate ? (
                    <>
                      <Input
                        aria-label={`Rename ${item.name}`}
                        value={editingName}
                        maxLength={100}
                        disabled={pending || disabled}
                        onChange={event => setEditingName(event.target.value)}
                        onKeyDown={event => {
                          if (event.key === "Enter") {
                            event.preventDefault()
                            void mutate(item, false)
                          }
                        }}
                      />
                      <Button
                        type="button"
                        size="sm"
                        disabled={pending || disabled || !editingName.trim()}
                        onClick={() => void mutate(item, false)}
                      >
                        Save name
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="ghost"
                        disabled={pending || disabled}
                        onClick={() => setEditing(null)}
                      >
                        Cancel
                      </Button>
                    </>
                  ) : (
                    <>
                      <Button
                        type="button"
                        variant={item.id === value ? "secondary" : "ghost"}
                        className="h-8 min-w-0 flex-1 justify-start truncate font-normal"
                        disabled={pending || disabled}
                        onClick={() => select(item)}
                      >
                        {item.name}
                      </Button>
                      {canUpdate && (
                        <>
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            disabled={pending || disabled}
                            aria-label={`Rename ${item.name}`}
                            onClick={() => {
                              setEditing(item)
                              setEditingName(item.name)
                              setCreating(false)
                            }}
                          >
                            <Pencil className="size-3.5" aria-hidden="true" />
                          </Button>
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            disabled={pending || disabled}
                            aria-label={`Archive ${item.name}`}
                            onClick={() => setArchiveTarget(item)}
                          >
                            <Archive className="size-3.5" aria-hidden="true" />
                          </Button>
                        </>
                      )}
                    </>
                  )}
                </div>
              ))}
            </div>
          )}

          {query.hasNextPage && (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="w-full text-muted-foreground"
              disabled={disabled || pending || query.isFetching}
              onClick={() => void query.fetchNextPage()}
            >
              {query.isFetchingNextPage ? "Loading..." : "Load more"}
            </Button>
          )}

          {canCreate && (
            <div className="space-y-2 border-t pt-2">
              {!creating ? (
                <Button
                  type="button"
                  variant="outline"
                  disabled={pending || disabled}
                  onClick={() => {
                    setEditing(null)
                    setNewName(search)
                    setCreating(true)
                  }}
                >
                  + Add {label.toLowerCase()}
                </Button>
              ) : (
                <>
                  <Input
                    aria-label={`New ${label.toLowerCase()} name`}
                    maxLength={100}
                    value={newName}
                    disabled={pending || disabled}
                    onChange={event => setNewName(event.target.value)}
                    onKeyDown={event => {
                      if (event.key === "Enter") {
                        event.preventDefault()
                        void create()
                      }
                    }}
                  />
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      loading={pending}
                      disabled={disabled || !newName.trim()}
                      onClick={() => void create()}
                    >
                      Add
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      disabled={pending || disabled}
                      onClick={() => setCreating(false)}
                    >
                      Cancel
                    </Button>
                  </div>
                </>
              )}
            </div>
          )}

          {error && <Feedback>{error}</Feedback>}
        </div>
      )}

      {archiveTarget && (
        <ArchiveConfirmation
          name={archiveTarget.name}
          resource={label.toLowerCase()}
          disabled={!canUpdate || disabled || pending}
          onCancel={() => setArchiveTarget(null)}
          onConfirm={() => {
            if (!canUpdate || disabled || inFlight.current) return
            const item = archiveTarget
            setArchiveTarget(null)
            void mutate(item, true)
          }}
        />
      )}
    </div>
  )
}
