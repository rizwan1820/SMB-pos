"use client"

import { Feedback } from "@/components/ui/feedback"

import { quantityMessage, stockThousandths } from "@/components/stock-quantity"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import Link from "next/link"
import { FormEvent, useState } from "react"
import { Boxes, ClipboardList, PackageCheck, Truck } from "lucide-react"

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { InventoryActionForm } from "@/app/(app)/inventory/_components/inventory-action-form"
import { LowStockList } from "@/app/(app)/inventory/_components/low-stock-list"
import { MovementHistoryTable } from "@/app/(app)/inventory/_components/movement-history-table"
import { ProductSelector, type Option } from "@/app/(app)/inventory/_components/product-selector"
import {
  createInventoryMovement,
  formatQuantity,
  getProductStock,
} from "@/app/(app)/inventory/_lib/inventory-api"
import {
  emptyInventoryForm,
  InventoryAction,
  InventoryFormState,
  InventoryMovement,
  LowStockProduct,
} from "@/app/(app)/inventory/_lib/inventory-types"

import { usePagedCollection, CollectionFilters } from "@/components/ui/paged-collection"

export default function InventoryPage() {
  const queryClient = useQueryClient()
  const [selectedProductId, setSelectedProductId] = useState("")
  const [movementPage, setMovementPage] = useState(0)
  const [lowPage, setLowPage] = useState(0)
  const [picked, setPicked] = useState<Option | null>(null)
  const [action, setAction] = useState<InventoryAction>("receive")
  const [form, setForm] = useState<InventoryFormState>(emptyInventoryForm)
  const [saving, setSaving] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)

  const lowStockQuery = usePagedCollection<LowStockProduct>({ path: "/inventory/low-stock", queryKey: ["inventory", "low-stock"], page: lowPage, setPage: setLowPage, sort: "name", direction: "asc" })
  const stockQuery = useQuery({
    queryKey: ["inventory", "stock", selectedProductId],
    queryFn: () => getProductStock(selectedProductId),
    enabled: Boolean(selectedProductId),
  })
  const movementsQuery = usePagedCollection<InventoryMovement>({ path: `/inventory/products/${selectedProductId}/movements`, queryKey: ["inventory", "movements", selectedProductId], page: movementPage, setPage: setMovementPage, enabled: Boolean(selectedProductId) })

  const lowStockProducts = lowStockQuery.items
  const stock = stockQuery.data ?? null
  const movements = movementsQuery.items
  const loadingProduct =
    Boolean(selectedProductId) &&
    (stockQuery.isLoading || movementsQuery.isLoading)
  const error =
    actionError ??
    (lowStockQuery.error instanceof Error ? lowStockQuery.error.message : null) ??
    (stockQuery.error instanceof Error ? stockQuery.error.message : null) ??
    (movementsQuery.error instanceof Error ? movementsQuery.error.message : null)
  const selectedProduct = picked?.id === selectedProductId ? picked : lowStockProducts.find(row => row.id === selectedProductId) ?? null

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (saving) {
      return
    }

    if (!selectedProductId) {
      setFormError("Select a product before recording inventory.")
      return
    }

    if (stockThousandths(form.quantity) === null) {
      setFormError(quantityMessage)
      return
    }

    if ((action === "damaged" || action === "lost") && !form.notes.trim()) {
      setFormError("Notes are required for damaged or lost stock.")
      return
    }

    setSaving(true)
    setFormError(null)
    setActionError(null)

    try {
      await createInventoryMovement(action, selectedProductId, form)
      setForm(emptyInventoryForm)
      await Promise.all([
        queryClient.invalidateQueries({
          queryKey: ["inventory", "stock", selectedProductId],
        }),
        queryClient.invalidateQueries({
          queryKey: ["inventory", "movements", selectedProductId],
        }),
        queryClient.invalidateQueries({ queryKey: ["inventory", "low-stock"] }),
        queryClient.invalidateQueries({ queryKey: ["reports"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard"] }),
      ])
    } catch (err) {
      setFormError(
        err instanceof Error ? err.message : "Unable to save inventory movement."
      )
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">Inventory</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Track stock levels, receive goods, and review product movement.
          </p>
        </div>
        <Link
          href="/inventory/receipts"
          className="inline-flex h-8 items-center justify-center gap-1.5 rounded-lg bg-primary px-2.5 text-sm font-medium text-primary-foreground hover:bg-primary-hover"
        >
          <Truck aria-hidden="true" className="size-4" />
          Stock Receipts
        </Link>
      </div>

      {error ? (
        <Feedback>{error}</Feedback>
      ) : null}

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_360px]">
        <div className="space-y-4">
          <Card className="rounded-lg">
            <CardHeader className="border-b">
              <CardTitle>Product Stock</CardTitle>
              <CardDescription>
                Select a product to view current stock and inventory history.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <ProductSelector
                selected={selectedProduct}
                onChange={product => { setMovementPage(0); setPicked(product); setSelectedProductId(product?.id ?? "") }}
              />

              <div className="grid gap-3 sm:grid-cols-3">
                <div className="rounded-lg border p-4">
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <PackageCheck className="size-4" aria-hidden="true" />
                    Current stock
                  </div>
                  <p className="mt-3 text-3xl font-semibold tabular-nums">
                    {loadingProduct
                      ? "..."
                      : stock
                        ? formatQuantity(stock.current_stock)
                        : "-"}
                  </p>
                </div>
                <div className="rounded-lg border p-4">
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Boxes className="size-4" aria-hidden="true" />
                    Product
                  </div>
                  <p className="mt-3 truncate text-base font-medium">
                    {selectedProduct?.name ?? "No product selected"}
                  </p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {selectedProduct?.sku ?? "-"}
                  </p>
                </div>
                <div className="rounded-lg border p-4">
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <ClipboardList className="size-4" aria-hidden="true" />
                    Movements on this page
                  </div>
                  <p className="mt-3 text-3xl font-semibold tabular-nums">
                    {loadingProduct ? "..." : movements.length}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="rounded-lg">
            <CardHeader className="border-b">
              <CardTitle>Record Movement</CardTitle>
              <CardDescription>
                Add opening stock, receive stock, or post an adjustment.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <InventoryActionForm
                selectedProductId={selectedProductId}
                action={action}
                form={form}
                saving={saving}
                formError={formError}
                onActionChange={setAction}
                onFormChange={setForm}
                onSubmit={handleSubmit}
              />
            </CardContent>
          </Card>

          <Card className="rounded-lg">
            <CardHeader className="border-b">
              <CardTitle>Movement History</CardTitle>
              <CardDescription>
                Review stock changes for the selected product.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <CollectionFilters collection={movementsQuery} sorts={{ created_at: "Date", movement_type: "Type", quantity: "Quantity" }} />
              <MovementHistoryTable
                movements={movements}
                loading={loadingProduct}
                hasSelectedProduct={Boolean(selectedProductId)}
              />
              {selectedProductId && movementsQuery.pager}
            </CardContent>
          </Card>
        </div>

        <Card className="h-fit rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>Low Stock</CardTitle>
            <CardDescription>
              Products at or below their reorder threshold.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <CollectionFilters collection={lowStockQuery} sorts={{ name: "Name", sku: "SKU", current_stock: "Stock" }} />
            <LowStockList
              products={lowStockProducts}
              loading={lowStockQuery.isLoading}
              onSelectProduct={id => { setMovementPage(0); setPicked(null); setSelectedProductId(id) }}
            />
            {lowStockQuery.pager}
          </CardContent>
        </Card>
      </div>
    </main>
  )
}
