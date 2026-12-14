import { act, useState } from "react"
import { createRoot } from "react-dom/client"
import { expect, it, vi } from "vitest"
import { CustomerFormDialog } from "../app/(app)/customers/_components/customer-form-dialog"
import { emptyCustomerForm } from "../app/(app)/customers/_lib/customer-types"

it("submits once while pending and retains entered values and error after failure", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  let finish!: () => void
  const request = vi.fn(() => new Promise<void>(resolve => { finish = resolve }))
  const close = vi.fn()
  function Harness() {
    const [form, setForm] = useState({ ...emptyCustomerForm, name: "Synthetic customer" })
    const [error, setError] = useState<string | null>(null)
    return <CustomerFormDialog editingCustomer={null} form={form} formError={error} saving={false}
      onFormChange={setForm} onClose={close} onSubmit={async event => {
        event.preventDefault()
        await request()
        setError("Synthetic request failed")
      }} />
  }
  const host = document.createElement("div")
  document.body.append(host)
  const root = createRoot(host)
  try {
    await act(async () => root.render(<Harness />))
    const form = document.querySelector("form")!
    await act(async () => {
      form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
      form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    })
    expect(request).toHaveBeenCalledTimes(1)
    expect(close).not.toHaveBeenCalled()
    await act(async () => finish())
    expect((document.querySelector("#name") as HTMLInputElement).value).toBe("Synthetic customer")
    expect(document.querySelector('[role="alert"]')?.textContent).toContain("Synthetic request failed")
    expect(close).not.toHaveBeenCalled()
  } finally {
    await act(async () => root.unmount())
    host.remove()
    vi.unstubAllGlobals()
  }
})
