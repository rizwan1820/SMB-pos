import { sessionFetch } from "@/components/session-cache"
import type {
  CheckoutResult,
  Customer,
  PaymentMethod,
  Product,
} from "@/app/(app)/pos/_lib/pos-types"

function apiUrl(endpoint: string) {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL

  if (!baseUrl) {
    throw new Error("NEXT_PUBLIC_API_URL is not configured.")
  }

  return `${baseUrl}${endpoint}`
}

async function fetchJson<T>(endpoint: string, init?: RequestInit): Promise<T> {
  const response = await sessionFetch(apiUrl(endpoint), {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...init?.headers,
    },
  })

  if (!response.ok) {
    const message = await response.text()
    throw new Error(message || `Request failed for ${endpoint}.`)
  }

  return response.json()
}

export function toMoney(value: string | number) {
  const amount = Number(value)

  if (Number.isNaN(amount)) {
    return "$0.00"
  }

  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(amount)
}

export function toNumber(value: string | number) {
  const amount = Number(value)

  return Number.isNaN(amount) ? 0 : amount
}

export async function getPosProducts(search: string, page: number) {
  const query = new URLSearchParams({ search, status: "active", limit: "25", offset: String(page * 25) })
  return fetchJson<Product[]>(`/products?${query}`)
}


export type CheckoutPayload = {
  customer_id: string | null
  items: Array<{ product_id: string; quantity: number }>
  discount_amount: string
  payment_method: PaymentMethod
  payment_reference: string | null
}

export async function postCheckout(payload: CheckoutPayload, key: string) {
  const response = await sessionFetch(apiUrl("/checkout"), {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json", "Idempotency-Key": key },
    body: JSON.stringify(payload),
  })
  if (!response.ok) throw new CheckoutRejection(await response.text(), response.status)
  return receipt(response)
}

export class CheckoutRejection extends Error {
  constructor(message: string, readonly status: number) { super(message) }
}

async function receipt(response: Response): Promise<CheckoutResult> {
  const result = await response.json()
  if (!result?.order_id || result.total_amount == null || !result.payment) {
    throw new Error("Checkout confirmation is incomplete. Check the previous sale.")
  }
  return result
}

export async function getCheckoutReceipt(key: string) {
  const response = await sessionFetch(apiUrl(`/checkout/operations/${key}`), {
    credentials: "include", cache: "no-store",
  })
  if (response.status === 404) return null
  if (!response.ok) throw new Error("Unable to verify the previous sale.")
  return receipt(response)
}
