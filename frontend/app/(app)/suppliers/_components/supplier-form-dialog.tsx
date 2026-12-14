"use client"

import { NativeSelect } from "@/components/ui/native-select"
import { Textarea } from "@/components/ui/textarea"

import { FormEvent, useRef, useState } from "react"

import { Button } from "@/components/ui/button"
import { FormDialog } from "@/components/ui/dialog"
import { Feedback } from "@/components/ui/feedback"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Supplier,
  SupplierFormState,
  supplierStatusOptions,
} from "@/app/(app)/suppliers/_lib/supplier-types"

type SupplierFormDialogProps = {
  editingSupplier: Supplier | null
  form: SupplierFormState
  formError: string | null
  saving: boolean
  onFormChange: (form: SupplierFormState) => void
  onClose: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void | Promise<void>
}

export function SupplierFormDialog({
  editingSupplier,
  form,
  formError,
  saving,
  onFormChange,
  onClose,
  onSubmit,
}: SupplierFormDialogProps) {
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
    <FormDialog title={editingSupplier ? "Edit Supplier" : "Add Supplier"}
      description={editingSupplier ? "Update this supplier record." : "Create a new supplier record."}
      busy={busy} onClose={onClose} className="max-w-2xl">
      <form onSubmit={submit}>
        <fieldset disabled={busy} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-2 sm:col-span-2">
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
                <Label htmlFor="contact-person">Contact person</Label>
                <Input
                  id="contact-person"
                  required
                  value={form.contact_person}
                  onChange={(event) =>
                    onFormChange({
                      ...form,
                      contact_person: event.target.value,
                    })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="phone">Phone</Label>
                <Input
                  id="phone"
                  required
                  value={form.phone}
                  onChange={(event) =>
                    onFormChange({ ...form, phone: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  required
                  type="email"
                  value={form.email}
                  onChange={(event) =>
                    onFormChange({ ...form, email: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="address">Address</Label>
                <Input
                  id="address"
                  required
                  value={form.address}
                  onChange={(event) =>
                    onFormChange({ ...form, address: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2 sm:col-span-2">
                <Label htmlFor="notes">Notes</Label>
                <Textarea
                  id="notes"
                  value={form.notes}
                  onChange={(event) =>
                    onFormChange({ ...form, notes: event.target.value })
                  }
                />
              </div>
              {editingSupplier ? (
                <div className="space-y-2 sm:col-span-2">
                  <Label htmlFor="status">Status</Label>
                  <NativeSelect
                    id="status"
                    value={form.status}
                    onChange={(event) =>
                      onFormChange({ ...form, status: event.target.value })
                    }
                  >
                    {supplierStatusOptions.map((option) => (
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
                {editingSupplier ? "Save Changes" : "Create Supplier"}
              </Button>
            </div>
          </fieldset>
      </form>
    </FormDialog>
  )
}
