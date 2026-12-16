"use client"

import { useMoneyFormatter } from "@/lib/use-money-formatter"
import { LoadingState } from "@/components/ui/skeleton"

import { Table } from "@/components/ui/table"
import { SortableHeading } from "@/components/ui/sortable-heading"
import type { SortOrder } from "@/lib/pagination"
import type { ProductSortField } from "@/app/(app)/products/_lib/product-api"

import { Archive, Edit, Loader2 } from "lucide-react"
import { useState } from "react"
import { Button } from "@/components/ui/button"

import { Product } from "@/app/(app)/products/_lib/product-types"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"

type ProductTableProps = {
  sortBy: ProductSortField
  sortOrder: SortOrder
  onSort: (field: ProductSortField) => void
  products: Product[]
  categoryNameById: Map<string, string>
  loading: boolean
  archivingId: string | null
  canEdit?: boolean
  onEdit: (product: Product) => void
  onArchive: (product: Product) => void
}

export function ProductTable({
  sortBy,
  sortOrder,
  onSort,
  products,
  categoryNameById,
  loading,
  archivingId,
  canEdit = false,
  onEdit,
  onArchive,
}: ProductTableProps) {
  const formatCurrency = useMoneyFormatter()
  const [productToArchive, setProductToArchive] = useState<Product | null>(null)
  return (
    <>
    <div className="overflow-hidden rounded-lg border">
      <div className="overflow-x-auto">
        <Table className="w-full min-w-[820px] text-left text-sm">
          <thead className="bg-muted/60 text-xs uppercase text-muted-foreground">
            <tr>
              <SortableHeading active={sortBy === "name"} order={sortOrder} onSort={() => onSort("name")}>Name</SortableHeading>
              <SortableHeading active={sortBy === "sku"} order={sortOrder} onSort={() => onSort("sku")}>SKU</SortableHeading>
              <th className="px-4 py-3 font-medium">Category</th>
              <SortableHeading active={sortBy === "cost_price"} order={sortOrder} onSort={() => onSort("cost_price")} numeric>Cost Price</SortableHeading>
              <SortableHeading active={sortBy === "selling_price"} order={sortOrder} onSort={() => onSort("selling_price")} numeric>Selling Price</SortableHeading>
              <SortableHeading active={sortBy === "status"} order={sortOrder} onSort={() => onSort("status")}>Status</SortableHeading>
              <th className="px-4 py-3 text-right font-medium">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y">
            {loading ? (
              <tr>
                <td
                  colSpan={7}
                  className="px-4 py-10 text-center text-muted-foreground"
                >
                  <LoadingState label="Loading products..." />
                </td>
              </tr>
            ) : products.length === 0 ? (
              <tr>
                <td
                  colSpan={7}
                  className="px-4 py-10 text-center text-muted-foreground"
                >
                  No products match the current filters.
                </td>
              </tr>
            ) : (
              products.map((product) => (
                <tr key={product.id} className="bg-card">
                  <td className="px-4 py-3 font-medium">{product.name}</td>
                  <td className="px-4 py-3 text-muted-foreground">
                    {product.sku}
                  </td>
                  <td className="px-4 py-3">
                    {product.category_id ? categoryNameById.get(product.category_id) ?? "-" : "-"}
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums">
                    {formatCurrency(product.cost_price)}
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums">
                    {formatCurrency(product.selling_price)}
                  </td>
                  <td className="px-4 py-3">
                    <span className="inline-flex rounded-md bg-muted px-2 py-1 text-xs font-medium capitalize text-muted-foreground">
                      {product.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-2">
                      {canEdit && (<Button
                        size="icon-sm"
                        variant="outline"
                        aria-label={`Edit ${product.name}`}
                        onClick={() => onEdit(product)}
                      >
                        <Edit aria-hidden="true" />
                      </Button>)}
                      {canEdit && (<Button
                        size="icon-sm"
                        variant="destructive"
                        aria-label={`Archive ${product.name}`}
                        disabled={
                          product.status === "archived" ||
                          archivingId === product.id
                        }
                        onClick={() => setProductToArchive(product)}
                      >
                        {archivingId === product.id ? (
                          <Loader2 className="animate-spin" aria-hidden="true" />
                        ) : (
                          <Archive aria-hidden="true" />
                        )}
                      </Button>)}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </Table>
      </div>
    </div>
    <AlertDialog
  open={canEdit && productToArchive !== null}
  onOpenChange={(open) => {
    if (!open) {
      setProductToArchive(null)
    }
  }}
>
  <AlertDialogContent>
    <AlertDialogHeader>
      <AlertDialogTitle>
        Archive product?
      </AlertDialogTitle>

      <AlertDialogDescription>
        Are you sure you want to archive{" "}
        <strong>{productToArchive?.name}</strong>?
        The product will no longer be active, but its historical
        records will remain available.
      </AlertDialogDescription>
    </AlertDialogHeader>

    <AlertDialogFooter>
      <AlertDialogCancel>
        Cancel
      </AlertDialogCancel>

      <AlertDialogAction
        onClick={() => {
          if (!productToArchive) return

          canEdit && onArchive(productToArchive)
          setProductToArchive(null)
        }}
      >
        Archive Product
      </AlertDialogAction>
    </AlertDialogFooter>
  </AlertDialogContent>
</AlertDialog>
</>
  )
}
