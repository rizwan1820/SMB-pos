import { assertCurrentSession, currentSessionGeneration } from "@/components/session-cache"
import { CheckoutRejection, getCheckoutReceipt, postCheckout, type CheckoutPayload } from "./pos-api"

type Identity = { id: string; business_id: string }
type Intent = { key: string; digest: string }

function slot(actor: Identity) {
  return `smb-pos:checkout:${actor.business_id}:${actor.id}`
}

function pending(actor: Identity): Intent | null {
  const stored = localStorage.getItem(slot(actor))
  if (stored === null) return null
  const value = JSON.parse(stored)
  if (!value || typeof value.key !== "string" || !/^[a-f0-9]{64}$/.test(value.digest)) {
    throw new Error("Previous checkout cannot be verified. Contact your administrator.")
  }
  return value
}

export function hasPendingCheckout(actor: Identity) {
  return pending(actor) !== null
}

async function digest(payload: CheckoutPayload) {
  const bytes = new TextEncoder().encode(JSON.stringify(payload))
  const hash = await crypto.subtle.digest("SHA-256", bytes)
  return Array.from(new Uint8Array(hash), (byte) => byte.toString(16).padStart(2, "0")).join("")
}

// Persist only the operation key and digest. Receipts and payment details stay off disk.
export async function settleCheckout(actor: Identity, payload: CheckoutPayload, checkOnly = false) {
  const generation = currentSessionGeneration()
  if (!navigator.locks) throw new Error("Checkout requires a secure browser with Web Locks support.")
  return navigator.locks.request(slot(actor), { ifAvailable: true }, async (lock) => {
    if (!lock) throw new Error("Checkout is already in progress in another tab.")
    assertCurrentSession(generation)
    const previous = pending(actor)
    const fingerprint = await digest(payload)
    assertCurrentSession(generation)
    if (previous) {
      const result = await getCheckoutReceipt(previous.key)
      assertCurrentSession(generation)
      if (result) {
        localStorage.removeItem(slot(actor))
        return { result, matchesCart: previous.digest === fingerprint }
      }
      if (checkOnly || previous.digest !== fingerprint) {
        throw new Error("No receipt confirmed yet. Check again or submit the original cart to retry the same sale.")
      }
    }
    if (checkOnly) throw new Error("No pending sale for this operator.")
    const intent = previous ?? { key: crypto.randomUUID(), digest: fingerprint }
    localStorage.setItem(slot(actor), JSON.stringify(intent))
    try {
      const result = await postCheckout(payload, intent.key)
      assertCurrentSession(generation)
      localStorage.removeItem(slot(actor))
      return { result, matchesCart: true }
    } catch (error) {
      assertCurrentSession(generation)
      if (!previous && error instanceof CheckoutRejection && [400, 403, 404, 422].includes(error.status)) {
        localStorage.removeItem(slot(actor))
      }
      throw error
    }
  })
}
