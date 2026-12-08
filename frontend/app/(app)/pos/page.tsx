"use client"

import { quantityMessage, stockThousandths } from "@/components/stock-quantity"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect, useMemo, useRef, useState } from "react"
import { Button } from "@/components/ui/button"
import { useWorkspaceIdentity } from "@/components/workspace-identity"
import { hasPendingCheckout, settleCheckout } from "./_lib/checkout-intent"

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { CartPanel } from "@/app/(app)/pos/_components/cart-panel"
import { CheckoutSummary } from "@/app/(app)/pos/_components/checkout-summary"
import { ProductPicker } from "@/app/(app)/pos/_components/product-picker"
import {
  getPosProducts,
  toNumber,
} from "@/app/(app)/pos/_lib/pos-api"
import type {
  CartItem,
  CheckoutResult,
  PaymentMethod,
  Product,
} from "@/app/(app)/pos/_lib/pos-types"

export default function PosPage() {
  const queryClient = useQueryClient()
  const identity = useWorkspaceIdentity()
  const submitting = useRef(false)
  const [pending, setPending] = useState(false)
  const [cartItems, setCartItems] = useState<CartItem[]>([])
  const [productSearch, setProductSearch] = useState("")
  const [selectedCustomerId, setSelectedCustomerId] = useState("")
  const [discountAmount, setDiscountAmount] = useState("0")
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>("cash")
  const [paymentReference, setPaymentReference] = useState("")
  const [processing, setProcessing] = useState(false)
  const [checkoutError, setCheckoutError] = useState<string | null>(null)
  const [checkoutResult, setCheckoutResult] = useState<CheckoutResult | null>(
    null
  )

  const [term, setTerm] = useState("")
  const [page, setPage] = useState(0)
  useEffect(() => {
    const timer = setTimeout(() => { setTerm(productSearch.trim()); setPage(0) }, 200)
    return () => clearTimeout(timer)
  }, [productSearch])
  const productsQuery = useQuery({
    queryKey: ["pos", "products", term, page],
    queryFn: () => getPosProducts(term, page),
  })
  const products = (productsQuery.data ?? []).filter(
    (product) => product.status !== "archived"
  )
  const loading = productsQuery.isLoading
  const error = productsQuery.error instanceof Error ? productsQuery.error.message : null

  const totals = useMemo(() => {
    const subtotal = cartItems.reduce(
      (sum, item) =>
        sum + toNumber(item.product.selling_price) * item.quantity,
      0
    )
    const discount = Math.min(toNumber(discountAmount), subtotal)
    const taxAmount = cartItems.reduce((sum, item) => {
      const lineSubtotal = toNumber(item.product.selling_price) * item.quantity
      const lineDiscount =
        subtotal > 0 && discount > 0
          ? discount * (lineSubtotal / subtotal)
          : 0
      const taxableAmount = Math.max(lineSubtotal - lineDiscount, 0)

      return sum + taxableAmount * (toNumber(item.product.tax_rate) / 100)
    }, 0)

    return {
      subtotal,
      taxAmount,
      totalAmount: Math.max(subtotal - discount + taxAmount, 0),
    }
  }, [cartItems, discountAmount])

  function addProduct(product: Product) {
    setCheckoutResult(null)
    setCartItems((currentItems) => {
      const existingItem = currentItems.find(
        (item) => item.product.id === product.id
      )

      if (!existingItem) {
        return [...currentItems, { product, quantity: 1 }]
      }

      return currentItems.map((item) =>
        item.product.id === product.id
          ? { ...item, quantity: item.quantity + 1 }
          : item
      )
    })
  }

  function increaseQuantity(productId: string) {
    setCartItems((currentItems) =>
      currentItems.map((item) =>
        item.product.id === productId
          ? { ...item, quantity: item.quantity + 1 }
          : item
      )
    )
  }

  function decreaseQuantity(productId: string) {
    setCartItems((currentItems) =>
      currentItems
        .map((item) =>
          item.product.id === productId
            ? { ...item, quantity: item.quantity - 1 }
            : item
        )
        .filter((item) => item.quantity > 0)
    )
  }

  function removeItem(productId: string) {
    setCartItems((currentItems) =>
      currentItems.filter((item) => item.product.id !== productId)
    )
  }

  useEffect(() => {
    function check() {
      try { setPending(hasPendingCheckout(identity)) }
      catch { setCheckoutError("Checkout storage is unavailable. Previous sales cannot be verified.") }
    }
    check()
    window.addEventListener("storage", check)
    return () => window.removeEventListener("storage", check)
  }, [identity])

  async function handleCheckout(checkOnly = false) {
    if (submitting.current || (!checkOnly && cartItems.length === 0)) {
      return
    }

    if (!checkOnly && cartItems.some(item => stockThousandths(item.quantity) === null)) {
      setCheckoutError(quantityMessage)
      return
    }

    submitting.current = true
    setProcessing(true)
    setCheckoutError(null)
    setCheckoutResult(null)

    try {
      const { result, matchesCart } = await settleCheckout(identity, {
        customer_id: selectedCustomerId || null,
        items: cartItems.map((item) => ({
          product_id: item.product.id,
          quantity: item.quantity,
        })),
        discount_amount: discountAmount || "0",
        payment_method: paymentMethod,
        payment_reference: paymentReference.trim() || null,
      }, checkOnly)

      setCheckoutResult(result)
      if (matchesCart) {
        setCartItems([])
        setSelectedCustomerId("")
        setDiscountAmount("0")
        setPaymentReference("")
      }
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["orders"] }),
        queryClient.invalidateQueries({ queryKey: ["products"] }),
        queryClient.invalidateQueries({ queryKey: ["pos", "products"] }),
        queryClient.invalidateQueries({ queryKey: ["inventory"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard"] }),
        queryClient.invalidateQueries({ queryKey: ["reports"] }),
        queryClient.invalidateQueries({ queryKey: ["invoices"] }),
        queryClient.invalidateQueries({ queryKey: ["returns", "orders"] }),
      ])
    } catch (err) {
      setCheckoutError(
        err instanceof Error ? err.message : "Checkout could not be completed."
      )
    } finally {
      submitting.current = false
      try { setPending(hasPendingCheckout(identity)) }
      catch { setCheckoutError("Checkout storage is unavailable. Verify the last sale before retrying.") }
      setProcessing(false)
    }
  }

  return (
    <main className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-normal">POS</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Ring up sales, choose a customer, and send checkout to the backend.
        </p>
      </div>

      {error ? (
        <div className="rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-sm text-destructive">
          {error}
        </div>
      ) : null}

      {checkoutResult ? <CheckoutSummary result={checkoutResult} /> : null}

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_420px]">
        <Card className="rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>Products</CardTitle>
            <CardDescription>
              Search products and click to add them to the cart.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="mb-2 flex items-center gap-2">
              <Button variant="outline" disabled={!page} onClick={() => setPage(page - 1)}>Previous</Button>
              <span>Page {page + 1}</span>
              <Button variant="outline" disabled={products.length !== 25} onClick={() => setPage(page + 1)}>Next</Button>
            </div>
            <ProductPicker
              products={products}
              search={productSearch}
              loading={loading || term !== productSearch.trim()}
              onSearchChange={setProductSearch}
              onAddProduct={addProduct}
            />
          </CardContent>
        </Card>

        <Card className="h-fit rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>Cart</CardTitle>
            <CardDescription>
              Backend checkout remains authoritative for final totals.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {pending && <Button disabled={processing} variant="outline" onClick={() => void handleCheckout(true)}>Check previous sale</Button>}
            {checkoutError ? (
              <div className="rounded-lg border border-destructive/30 bg-destructive/5 p-3 text-sm text-destructive">
                {checkoutError}
              </div>
            ) : null}

            <CartPanel
              cartItems={cartItems}
              selectedCustomerId={selectedCustomerId}
              discountAmount={discountAmount}
              paymentMethod={paymentMethod}
              paymentReference={paymentReference}
              subtotal={totals.subtotal}
              taxAmount={totals.taxAmount}
              totalAmount={totals.totalAmount}
              processing={processing}
              onCustomerChange={setSelectedCustomerId}
              onDiscountChange={setDiscountAmount}
              onPaymentMethodChange={setPaymentMethod}
              onPaymentReferenceChange={setPaymentReference}
              onIncrease={increaseQuantity}
              onDecrease={decreaseQuantity}
              onRemove={removeItem}
              onCheckout={() => void handleCheckout()}
            />
          </CardContent>
        </Card>
      </div>
    </main>
  )
}
