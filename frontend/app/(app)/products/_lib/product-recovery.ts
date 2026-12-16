import type {
  OpeningStockDraft,
  ProductFormState,
} from "./product-types"

export type OpeningAttempt = {
  key: string
  body: string
  date: string
}

export type ProductRecovery = {
  form: ProductFormState
  opening: OpeningStockDraft
  attempt: OpeningAttempt | null
  previouslyUncertain: boolean
}

const pending = new Map<string, ProductRecovery>()

export function productRecoveryScope(identity: {
  id: string
  business_id: string
}) {
  return JSON.stringify([identity.id, identity.business_id])
}

export function readProductRecovery(scope: string) {
  return pending.get(scope) ?? null
}

export function reserveProductRecovery(
  scope: string,
  recovery: ProductRecovery,
) {
  if (pending.has(scope)) return false

  pending.set(scope, recovery)
  return true
}

export function markProductUncertain(scope: string) {
  const recovery = pending.get(scope)

  if (recovery) {
    pending.set(scope, {
      ...recovery,
      previouslyUncertain: true,
    })
  }
}

export function clearProductRecovery(scope: string) {
  pending.delete(scope)
}

export function isConfirmedProductRejection(
  status: number,
  previouslyUncertain: boolean,
) {
  // A later rejection does not disprove an earlier commit.
  if (previouslyUncertain) return false

  return [400, 403, 404, 409, 422].includes(status)
}
