"use client"

import { NativeSelect } from "@/components/ui/native-select"

import { FormEvent, useRef, useState } from "react"

import { Button } from "@/components/ui/button"
import { FormDialog } from "@/components/ui/dialog"
import { Feedback } from "@/components/ui/feedback"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Category,
  Product,
  ProductFormState,
  productStatusOptions,
} from "@/app/(app)/products/_lib/product-types"

type ProductFormDialogProps = {
  categories: Category[]
  editingProduct: Product | null
  form: ProductFormState
  formError: string | null
  saving: boolean
  onFormChange: (form: ProductFormState) => void
  onClose: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void | Promise<void>
}

export function ProductFormDialog({
  categories,
  editingProduct,
  form,
  formError,
  saving,
  onFormChange,
  onClose,
  onSubmit,
}: ProductFormDialogProps) {
  const inFlight = useRef(false)
  const [pending, setPending] = useState(false)
  const busy = saving || pending
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (busy || inFlight.current) return
    inFlight.current = true
    setPending(true)
    try { await onSubmit(event) }
    finally { inFlight.current = false; setPending(false) }
  }
  return (
    <FormDialog title={editingProduct ? "Edit Product" : "Add Product"}
      description={editingProduct ? "Update this product record." : "Create a new product record."}
      busy={busy} onClose={onClose} className="max-w-2xl">
      <form onSubmit={submit}>
        <fieldset disabled={busy} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label htmlFor="name">Name</Label>
                <Input
                  id="name"
                  required
                  value={form.name}
                  onChange={(event) =>
                    onFormChange({ ...form, name: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="sku">SKU {!editingProduct && "(optional)"}</Label>
                <Input
                  id="sku"
                  required={Boolean(editingProduct)}
                  maxLength={100}
                  placeholder={editingProduct ? undefined : "Leave blank to generate automatically"}
                  value={form.sku}
                  onChange={(event) =>
                    onFormChange({ ...form, sku: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="category">Category</Label>
                <NativeSelect
                  id="category"
                  required
                  value={form.category_id}
                  onChange={(event) =>
                    onFormChange({ ...form, category_id: event.target.value })
                  }
                >
                  <option value="" disabled>
                    Select category
                  </option>
                  {categories.map((category) => (
                    <option key={category.id} value={category.id}>
                      {category.name}
                    </option>
                  ))}
                </NativeSelect>
              </div>
              <div className="space-y-2">
                <Label htmlFor="barcode">Barcode</Label>
                <Input
                  id="barcode"
                  required
                  value={form.barcode}
                  onChange={(event) =>
                    onFormChange({ ...form, barcode: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="cost-price">Cost price</Label>
                <Input
                  id="cost-price"
                  min="0"
                  required
                  step="0.01"
                  type="number"
                  value={form.cost_price}
                  onChange={(event) =>
                    onFormChange({ ...form, cost_price: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="selling-price">Selling price</Label>
                <Input
                  id="selling-price"
                  min="0"
                  required
                  step="0.01"
                  type="number"
                  value={form.selling_price}
                  onChange={(event) =>
                    onFormChange({
                      ...form,
                      selling_price: event.target.value,
                    })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="tax-rate">Tax rate</Label>
                <Input
                  id="tax-rate"
                  min="0"
                  required
                  step="0.01"
                  type="number"
                  value={form.tax_rate}
                  onChange={(event) =>
                    onFormChange({ ...form, tax_rate: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="low-stock">Low stock threshold</Label>
                <Input
                  id="low-stock"
                  min="0"
                  required
                  step="1"
                  type="number"
                  value={form.low_stock_threshold}
                  onChange={(event) =>
                    onFormChange({
                      ...form,
                      low_stock_threshold: event.target.value,
                    })
                  }
                />
              </div>
              {editingProduct ? (
                <div className="space-y-2 sm:col-span-2">
                  <Label htmlFor="status">Status</Label>
                  <NativeSelect
                    id="status"
                    value={form.status}
                    onChange={(event) =>
                      onFormChange({ ...form, status: event.target.value })
                    }
                  >
                    {productStatusOptions.map((option) => (
                      <option key={option} value={option}>
                        {option}
                      </option>
                    ))}
                  </NativeSelect>
                </div>
              ) : null}
            </div>

            {formError ? (
              <Feedback>{formError}</Feedback>
            ) : null}

            <div className="flex justify-end gap-2 border-t pt-4">
              <Button type="button" variant="outline" onClick={onClose} disabled={busy}>
                Cancel
              </Button>
              <Button type="submit" loading={busy} loadingText="Saving...">
                {editingProduct ? "Save Changes" : "Create Product"}
              </Button>
            </div>
          </fieldset>
      </form>
    </FormDialog>
  )
}
