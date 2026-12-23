"use client"

import { NativeSelect } from "@/components/ui/native-select"

import { FormEvent, useRef, useState } from "react"

import { Button } from "@/components/ui/button"
import { Feedback } from "@/components/ui/feedback"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { CataloguePicker } from "./catalogue-picker"
import { validateProductPricing } from "../_lib/product-validation"
import {
  Category,
  Product,
  ProductFormState,
  OpeningStockDraft,
  productStatusOptions,
} from "@/app/(app)/products/_lib/product-types"

export type ProductFormProps = {
  openingStock?: OpeningStockDraft
  onOpeningStockChange?: (draft: OpeningStockDraft) => void
  canPostOpening?: boolean
  openingDate?: string
  submissionLocked?: boolean
  retryOpening?: boolean
  canSaveAndEdit?: boolean
  onBusyChange?: (busy: boolean) => void
  canCreateAttributes?: boolean
  canUpdateAttributes?: boolean
  categories: Category[]
  editingProduct: Product | null
  form: ProductFormState
  formError: string | null
  saving: boolean
  onFormChange: (form: ProductFormState) => void
  onClose: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void | Promise<void>
}

export function ProductForm({
  onBusyChange,
  openingStock,
  onOpeningStockChange,
  canPostOpening = false,
  openingDate,
  submissionLocked = false,
  retryOpening = false,
  canSaveAndEdit = false,
  canCreateAttributes = false,
  canUpdateAttributes = false,
  categories,
  editingProduct,
  form,
  formError,
  saving,
  onFormChange,
  onClose,
  onSubmit,
}: ProductFormProps) {
  const inFlight = useRef(false)
  const openingCostOverridden = useRef(
    Boolean(openingStock?.unitCost.trim() &&
      openingStock.unitCost !== form.cost_price)
  )
  const [pending, setPending] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)
  const cataloguePending = useRef(0)
  const [catalogueBusy, setCatalogueBusy] = useState(false)
  const busy = saving || pending || catalogueBusy || submissionLocked
  const submitBlocked = saving || pending || catalogueBusy ||
    (submissionLocked && !retryOpening)

  function handleCatalogueBusy(active: boolean) {
    if (active && (
      cataloguePending.current > 0 ||
      inFlight.current || saving || submissionLocked
    )) return false

    cataloguePending.current = active ? 1 : 0
    const blocked = cataloguePending.current > 0
    setCatalogueBusy(blocked)
    onBusyChange?.(blocked)
    return true
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitBlocked || inFlight.current || cataloguePending.current > 0) return
    const invalid = validateProductPricing(form)
    setValidationError(invalid)
    if (invalid) return

    inFlight.current = true
    setPending(true)
    onBusyChange?.(true)
    try { await onSubmit(event) }
    finally {
      inFlight.current = false
      setPending(false)
      onBusyChange?.(false)
    }
  }
  return (
      <form onSubmit={submit}>
        <fieldset disabled={saving || pending} className="space-y-4">
            <div className="grid gap-x-4 gap-y-3 sm:grid-cols-2 xl:grid-cols-3">
              <div className="space-y-1.5">
                <Label htmlFor="name">Name</Label>
                <Input disabled={busy}
                  id="name"
                  maxLength={255}
                  required
                  value={form.name}
                  onChange={(event) =>
                    onFormChange({ ...form, name: event.target.value })
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="sku">SKU {!editingProduct && "(optional)"}</Label>
                <Input disabled={busy}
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
              <CataloguePicker
                resource="categories"
                label="Category"
                value={form.category_id}
                initialName={categories.find(
                  category => category.id === form.category_id
                )?.name}
                canCreate={canCreateAttributes}
                canUpdate={canUpdateAttributes}
                onMutationBusy={handleCatalogueBusy}
                disabled={busy}
                onChange={value =>
                  onFormChange({ ...form, category_id: value })
                }
              />
              <div className="space-y-1.5">
                <Label htmlFor="barcode">Barcode</Label>
                <Input disabled={busy}
                  id="barcode"
                  maxLength={100}
                  value={form.barcode}
                  onChange={(event) =>
                    onFormChange({ ...form, barcode: event.target.value })
                  }
                />
              </div>
              <CataloguePicker
                resource="brands"
                label="Brand"
                value={form.brand_id ?? ""}
                canCreate={canCreateAttributes}
                canUpdate={canUpdateAttributes}
                onMutationBusy={handleCatalogueBusy}
                disabled={busy}
                onChange={value =>
                  onFormChange({ ...form, brand_id: value })
                }
              />
              <CataloguePicker
                resource="units"
                label="Unit"
                value={form.unit_id ?? ""}
                canCreate={canCreateAttributes}
                canUpdate={canUpdateAttributes}
                onMutationBusy={handleCatalogueBusy}
                disabled={busy}
                onChange={value =>
                  onFormChange({ ...form, unit_id: value })
                }
              />
              <CataloguePicker
                resource="sizes"
                label="Size"
                value={form.size_id ?? ""}
                canCreate={canCreateAttributes}
                canUpdate={canUpdateAttributes}
                onMutationBusy={handleCatalogueBusy}
                disabled={busy}
                onChange={value =>
                  onFormChange({ ...form, size_id: value })
                }
              />
              <CataloguePicker
                resource="colours"
                label="Colour"
                value={form.colour_id ?? ""}
                canCreate={canCreateAttributes}
                canUpdate={canUpdateAttributes}
                onMutationBusy={handleCatalogueBusy}
                disabled={busy}
                onChange={value =>
                  onFormChange({ ...form, colour_id: value })
                }
              />
              <div className="space-y-1.5">
                <Label htmlFor="model-number">Model number</Label>
                <Input disabled={busy}
                  id="model-number"
                  maxLength={100}
                  value={form.model_number ?? ""}
                  onChange={event => onFormChange({
                    ...form, model_number: event.target.value
                  })}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="manufacturer-reference">Manufacturer reference</Label>
                <Input disabled={busy}
                  id="manufacturer-reference"
                  maxLength={100}
                  value={form.manufacturer_reference ?? ""}
                  onChange={event => onFormChange({
                    ...form, manufacturer_reference: event.target.value
                  })}
                />
              </div>
              <div className="space-y-2 sm:col-span-2 xl:col-span-3">
                <Label htmlFor="description">Description</Label>
                <textarea
                  disabled={busy}
                  id="description"
                  rows={3}
                  maxLength={10000}
                  className="w-full rounded-md border bg-background p-3 text-sm"
                  value={form.description ?? ""}
                  onChange={event => onFormChange({
                    ...form, description: event.target.value
                  })}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="cost-price">Purchase price</Label>
                <Input disabled={busy}
                  id="cost-price"
                  inputMode="decimal"
                  type="text"
                  value={form.cost_price}
                  onChange={(event) => {
                    const cost = event.target.value
                    onFormChange({ ...form, cost_price: cost })
                    if (
                      openingStock?.enabled &&
                      onOpeningStockChange &&
                      !openingCostOverridden.current
                    ) {
                      onOpeningStockChange({
                        ...openingStock,
                        unitCost: cost,
                      })
                    }
                  }}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="selling-price">Retail price</Label>
                <Input disabled={busy}
                  id="selling-price"
                  inputMode="decimal"
                  type="text"
                  value={form.selling_price}
                  onChange={(event) =>
                    onFormChange({
                      ...form,
                      selling_price: event.target.value,
                    })
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="wholesale-price">Wholesale price (optional)</Label>
                <Input
                  disabled={busy}
                  id="wholesale-price"
                  inputMode="decimal"
                  type="text"
                  placeholder="Not configured"
                  value={form.wholesale_price ?? ""}
                  onChange={event => onFormChange({
                    ...form, wholesale_price: event.target.value
                  })}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="tax-rate">Tax rate</Label>
                <Input disabled={busy}
                  id="tax-rate"
                  required
                  inputMode="decimal"
                  type="text"
                  value={form.tax_rate}
                  onChange={(event) =>
                    onFormChange({ ...form, tax_rate: event.target.value })
                  }
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="low-stock">Low stock threshold</Label>
                <Input disabled={busy}
                  id="low-stock"
                  inputMode="decimal"
                  type="text"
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
                    disabled={busy}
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

            {!editingProduct && openingStock && onOpeningStockChange &&
              (canPostOpening || openingStock.enabled) && (
              <section className="space-y-3 rounded-lg border p-3">
                <div>
                  <h3 className="font-semibold">Opening Stock</h3>
                  <p className="text-sm text-muted-foreground">
                    Record existing stock when creating this product.
                  </p>
                </div>

                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={openingStock.enabled}
                    disabled={busy || !canPostOpening}
                    onChange={event => onOpeningStockChange({
                      ...openingStock,
                      enabled: event.target.checked,
                      unitCost: event.target.checked
                        ? openingCostOverridden.current
                          ? openingStock.unitCost
                          : form.cost_price.trim()
                        : openingStock.unitCost,
                    })}
                  />
                  Add opening stock
                </label>

                {openingStock.enabled && (
                  <div className="grid gap-4 sm:grid-cols-3">
                    <div className="space-y-1.5">
                      <Label htmlFor="opening-quantity">Opening quantity</Label>
                      <Input
                        id="opening-quantity"
                        inputMode="decimal"
                        disabled={busy || !canPostOpening}
                        value={openingStock.quantity}
                        onChange={event => onOpeningStockChange({
                          ...openingStock,
                          quantity: event.target.value,
                        })}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="opening-cost">Opening unit cost</Label>
                      <Input
                        id="opening-cost"
                        placeholder="Purchase price"
                        title="Defaults to purchase price. Editable."
                        inputMode="decimal"
                        disabled={busy || !canPostOpening}
                        value={openingStock.unitCost}
                        onChange={event => {
                          openingCostOverridden.current = true
                          onOpeningStockChange({
                            ...openingStock,
                            unitCost: event.target.value,
                          })
                        }}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="opening-date">Effective date</Label>
                      <Input
                        id="opening-date"
                        value={openingDate ?? ""}
                        readOnly
                        disabled
                      />
                    </div>
                  </div>
                )}

                {openingStock.enabled && !canPostOpening && (
                  <Feedback>Opening stock permission is unavailable.</Feedback>
                )}
              </section>
            )}

            {validationError && (
              <Feedback>{validationError}</Feedback>
            )}

            {formError ? (
              <Feedback>{formError}</Feedback>
            ) : null}

            <div className="flex justify-end gap-2 border-t pt-4">
              <Button type="button" variant="outline" onClick={onClose} disabled={busy}>
                {editingProduct ? "Cancel" : "Back"}
              </Button>
              {!editingProduct && canSaveAndEdit && !submissionLocked && (
                <Button
                  type="submit"
                  name="intent"
                  value="save-and-edit"
                  variant="outline"
                  disabled={submitBlocked}
                >
                  Save & Edit
                </Button>
              )}
              <Button type="submit" name="intent" value="save" disabled={submitBlocked} loading={saving || pending} loadingText="Saving...">
                {retryOpening ? "Retry same submission" : editingProduct ? "Save Changes" : "Save"}
              </Button>
            </div>
          </fieldset>
      </form>
  )
}
