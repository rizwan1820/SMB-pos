"use client"

import { useEffect, useId, useRef, useState } from "react"
import { ChevronDown } from "lucide-react"
import { useInfiniteQuery, useQuery } from "@tanstack/react-query"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Feedback } from "@/components/ui/feedback"
import { useWorkspaceIdentity } from "@/components/workspace-identity"
import {
  getSupplierCategoriesPage,
  getSupplierCategoryProfile,
} from "../_lib/supplier-api"
import type { SupplierCategory } from "../_lib/supplier-types"

type Props = {
  label: string
  placeholder?: string
  value: string
  onChange: (value: string) => void
  activeOnly?: boolean
  disabled?: boolean
}

export function SupplierCategoryPicker({
  label,
  placeholder = "Select category",
  value,
  onChange,
  activeOnly = true,
  disabled = false,
}: Props) {
  const identity = useWorkspaceIdentity()
  const panelId = useId()
  const containerRef = useRef<HTMLDivElement>(null)
  const triggerRef = useRef<HTMLButtonElement>(null)

  const [open, setOpen] = useState(false)
  const [search, setSearch] = useState("")
  const [debounced, setDebounced] = useState("")

  const scope = JSON.stringify([
    identity.business_id,
    identity.id,
    identity.role_id,
  ])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebounced(search.trim())
    }, 250)

    return () => window.clearTimeout(timer)
  }, [search])

  useEffect(() => {
    if (!open) return

    function dismiss(event: PointerEvent) {
      if (!containerRef.current?.contains(event.target as Node)) {
        setOpen(false)
      }
    }

    function escape(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.stopPropagation()
        setOpen(false)
        triggerRef.current?.focus()
      }
    }

    document.addEventListener("pointerdown", dismiss)
    document.addEventListener("keydown", escape, true)

    return () => {
      document.removeEventListener("pointerdown", dismiss)
      document.removeEventListener("keydown", escape, true)
    }
  }, [open])

  const query = useInfiniteQuery({
    queryKey: [
      "supplier-categories",
      scope,
      "picker",
      activeOnly,
      debounced,
    ],
    queryFn: ({ signal, pageParam }) =>
      getSupplierCategoriesPage({
        page: pageParam,
        pageSize: 25,
        search: debounced,
        status: activeOnly ? "active" : undefined,
      }, signal),
    initialPageParam: 0,
    getNextPageParam: (lastPage) =>
      lastPage.offset + lastPage.limit < lastPage.total
        ? Math.floor(lastPage.offset / lastPage.limit) + 1
        : undefined,
    enabled: open && !disabled,
    staleTime: 0,
    retry: false,
  })

  const items = Array.from(new Map(
    (query.data?.pages ?? [])
      .flatMap(page => page.items)
      .filter(item => !activeOnly || item.status === "active")
      .map(item => [item.id, item] as const)
  ).values())

  const selectedQuery = useQuery({
    queryKey: [
      "supplier-categories",
      "profile",
      identity.id,
      identity.business_id,
      identity.role_id,
      value,
    ],
    queryFn: ({ signal }) =>
      getSupplierCategoryProfile(value, signal),
    enabled: Boolean(value) && !disabled,
    staleTime: 0,
    refetchOnMount: "always",
    retry: false,
  })

  const selectedRecord =
    !disabled &&
    !selectedQuery.isFetching &&
    !selectedQuery.isError &&
    selectedQuery.isSuccess &&
    selectedQuery.data?.id === value
      ? selectedQuery.data
      : undefined

  const selectedName = disabled
    ? "Existing category"
    : selectedQuery.isFetching
      ? "Loading category..."
      : selectedRecord
        ? selectedRecord.name +
          (selectedRecord.status === "archived" ? " (archived)" : "")
        : "Category unavailable"

  function select(item: SupplierCategory) {
    if (disabled || (activeOnly && item.status !== "active")) return

    onChange(item.id)
    setOpen(false)
    triggerRef.current?.focus()
  }

  return (
    <div ref={containerRef} className="relative min-w-0 w-full sm:w-56">
      <div className="flex gap-1">
        <Button
          ref={triggerRef}
          type="button"
          variant="outline"
          aria-label={label}
          aria-expanded={open && !disabled}
          aria-controls={panelId}
          disabled={disabled}
          className="min-w-0 flex-1 justify-between font-normal"
          onClick={() => setOpen(!open)}
        >
          <span className="truncate">
            {value ? selectedName : placeholder}
          </span>
          <ChevronDown className="size-4 opacity-60" aria-hidden="true" />
        </Button>

        {value && (
          <Button
            type="button"
            variant="ghost"
            disabled={disabled}
            aria-label="Clear supplier category"
            onClick={() => {
              onChange("")
              setOpen(false)
            }}
          >
            Clear
          </Button>
        )}
      </div>

      {open && !disabled && (
        <div
          id={panelId}
          className="absolute inset-x-0 top-full z-40 mt-1 space-y-2 rounded-md border bg-card p-2 shadow-lg"
        >
          <Input
            autoFocus
            aria-label="Search supplier categories"
            placeholder="Search categories..."
            maxLength={100}
            value={search}
            onChange={event => setSearch(event.target.value)}
            onKeyDown={event => {
              if (event.key === "Enter") event.preventDefault()
            }}
          />

          {search.trim() !== debounced ||
           (query.isFetching && !query.isFetchingNextPage) ? (
            <p className="p-2 text-sm text-muted-foreground">
              Loading categories...
            </p>
          ) : query.isError ? (
            <>
              <Feedback>Unable to load supplier categories.</Feedback>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => void query.refetch()}
              >
                Retry
              </Button>
            </>
          ) : (
            <div className="max-h-44 space-y-1 overflow-y-auto overscroll-contain">
              {items.length === 0 && (
                <p className="p-2 text-sm text-muted-foreground">
                  No matching categories.
                </p>
              )}

              {items.map(item => (
                <Button
                  key={item.id}
                  type="button"
                  variant={item.id === value ? "secondary" : "ghost"}
                  className="w-full justify-start font-normal"
                  onClick={() => select(item)}
                >
                  <span className="truncate">
                    {item.name}
                    {item.status === "archived" ? " (archived)" : ""}
                  </span>
                </Button>
              ))}
            </div>
          )}

          {query.hasNextPage && !query.isError &&
           search.trim() === debounced && (
            <Button
              type="button"
              variant="ghost"
              size="sm"
              className="w-full"
              disabled={query.isFetching}
              onClick={() => void query.fetchNextPage()}
            >
              {query.isFetchingNextPage ? "Loading..." : "Load more"}
            </Button>
          )}
        </div>
      )}
    </div>
  )
}
