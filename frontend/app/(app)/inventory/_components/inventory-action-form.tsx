"use client"

import { Feedback } from "@/components/ui/feedback"

import { NativeSelect } from "@/components/ui/native-select"

import { FormEvent } from "react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  InventoryAction,
  InventoryFormState,
} from "@/app/(app)/inventory/_lib/inventory-types"

type InventoryActionFormProps = {
  selectedProductId: string
  action: InventoryAction
  form: InventoryFormState
  saving: boolean
  formError: string | null
  onActionChange: (value: InventoryAction) => void
  onFormChange: (form: InventoryFormState) => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
}

const actionLabels: Record<InventoryAction, string> = {
  opening: "Opening Stock",
  receive: "Receive Stock",
  adjustment_in: "Adjustment In",
  adjustment_out: "Adjustment Out",
  damaged: "Damaged",
  lost: "Lost",
}

const requiresNotes = new Set<InventoryAction>(["damaged", "lost"])

export function InventoryActionForm({
  selectedProductId,
  action,
  form,
  saving,
  formError,
  onActionChange,
  onFormChange,
  onSubmit,
}: InventoryActionFormProps) {
  const notesRequired = requiresNotes.has(action)

  return (
    <form className="space-y-4" onSubmit={onSubmit}>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-2">
          <Label htmlFor="movement-type">Action</Label>
          <NativeSelect
            id="movement-type"
            value={action}
            onChange={(event) =>
              onActionChange(event.target.value as InventoryAction)
            }
          >
            <option value="opening">Opening Stock</option>
            <option value="receive">Receive Stock</option>
            <option value="adjustment_in">Adjustment In</option>
            <option value="adjustment_out">Adjustment Out</option>
            <option value="damaged">Damaged</option>
            <option value="lost">Lost</option>
          </NativeSelect>
        </div>
        <div className="space-y-2">
          <Label htmlFor="quantity">Quantity</Label>
          <Input
            id="quantity"
            required
            min="0.001"
            max="99999999999.999"
            step="0.001"
            type="number"
            value={form.quantity}
            onChange={(event) =>
              onFormChange({ ...form, quantity: event.target.value })
            }
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="reference">Reference</Label>
          <Input
            id="reference"
            placeholder="Invoice, count, or reason"
            value={form.reference}
            onChange={(event) =>
              onFormChange({ ...form, reference: event.target.value })
            }
          />
        </div>
        <div className="space-y-2">
          <Label htmlFor="notes">Notes</Label>
          <Input
            id="notes"
            required={notesRequired}
            placeholder={
              notesRequired
                ? "Required reason for damaged or lost stock"
                : "Optional notes"
            }
            value={form.notes}
            onChange={(event) =>
              onFormChange({ ...form, notes: event.target.value })
            }
          />
        </div>
      </div>

      {formError ? (
        <Feedback>{formError}</Feedback>
      ) : null}

      <div className="flex justify-end">
        <Button type="submit" disabled={!selectedProductId || saving}>
          {actionLabels[action]}
        </Button>
      </div>
    </form>
  )
}
