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
  customerStatusOptions,
  customerTypeOptions,
  Customer,
  CustomerFormState,
} from "@/app/(app)/customers/_lib/customer-types"

type CustomerFormDialogProps = {
  editingCustomer: Customer | null
  form: CustomerFormState
  formError: string | null
  saving: boolean
  onFormChange: (form: CustomerFormState) => void
  onClose: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void | Promise<void>
}

export function CustomerFormDialog({
  editingCustomer,
  form,
  formError,
  saving,
  onFormChange,
  onClose,
  onSubmit,
}: CustomerFormDialogProps) {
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
    <FormDialog title={editingCustomer ? "Edit Customer" : "Add Customer"}
      description={editingCustomer ? "Update this customer record." : "Create a new customer record."}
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
                <Label htmlFor="phone">Phone</Label>
                <Input
                  id="phone"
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
                  type="email"
                  value={form.email}
                  onChange={(event) =>
                    onFormChange({ ...form, email: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2 sm:col-span-2">
                <Label htmlFor="address">Address</Label>
                <Input
                  id="address"
                  value={form.address}
                  onChange={(event) =>
                    onFormChange({ ...form, address: event.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="customer-type">Customer Type</Label>
                <NativeSelect
                  id="customer-type"
                  value={form.customer_type}
                  onChange={(event) =>
                    onFormChange({
                      ...form,
                      customer_type: event.target.value as CustomerFormState["customer_type"],
                    })
                  }
                >
                  {customerTypeOptions.map((option) => (
                    <option key={option} value={option}>
                      {option}
                    </option>
                  ))}
                </NativeSelect>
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
              {editingCustomer ? (
                <div className="space-y-2 sm:col-span-2">
                  <Label htmlFor="status">Status</Label>
                  <NativeSelect
                    id="status"
                    value={form.status}
                    onChange={(event) =>
                      onFormChange({ ...form, status: event.target.value })
                    }
                  >
                    {customerStatusOptions.map((option) => (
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
                {editingCustomer ? "Save Changes" : "Create Customer"}
              </Button>
            </div>
          </fieldset>
      </form>
    </FormDialog>
  )
}
