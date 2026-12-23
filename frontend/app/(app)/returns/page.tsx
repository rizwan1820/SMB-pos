"use client"

import { useMoneyFormatter } from "@/lib/use-money-formatter"
import { Feedback } from "@/components/ui/feedback"

import { quantityMessage, stockThousandths } from "@/components/stock-quantity"
import { usePagedCollection, CollectionFilters } from "@/components/ui/paged-collection"
import { useQuery, useQueryClient } from "@tanstack/react-query"
import { useRef, useState } from "react"

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { ReturnCreatePanel } from "@/app/(app)/returns/_components/return-create-panel"
import { ReturnDetailPanel } from "@/app/(app)/returns/_components/return-detail-panel"
import { ReturnsHistoryTable } from "@/app/(app)/returns/_components/returns-history-table"
import { createReturn, getOrder, getReturn, toNumber } from "@/app/(app)/returns/_lib/return-api"
import type {
  OrderDetail,
  OrderSummary,
  ReturnFormItem,
  ReturnPayload,
  ReturnSummary,
} from "@/app/(app)/returns/_lib/return-types"

type RefundMethod = "cash" | "card" | "other"

export default function ReturnsPage() {
  const formatMoney = useMoneyFormatter()
  const queryClient = useQueryClient()
  const [selectedOrderId, setSelectedOrderId] = useState("")
  const [selectedOrder, setSelectedOrder] = useState<OrderDetail | null>(null)
  const [formItems, setFormItems] = useState<ReturnFormItem[]>([])
  const [returnedQuantityByOrderItemId, setReturnedQuantityByOrderItemId] =
    useState<Map<string, number>>(new Map())
  const [reason, setReason] = useState("")
  const [restock, setRestock] = useState(true)
  const [refundMethod, setRefundMethod] = useState<RefundMethod>("cash")
  const [refundReference, setRefundReference] = useState("")
  const [selectedReturnId, setSelectedReturnId] = useState<string | null>(null)
  const detailQuery = useQuery({
    queryKey: ["returns", "detail", selectedReturnId],
    queryFn: () => getReturn(selectedReturnId as string),
    enabled: Boolean(selectedReturnId),
    staleTime: 60_000,
  })
  const [loadingOrder, setLoadingOrder] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)

  const [orderPage, setOrderPage] = useState(0)
  const ordersQuery = usePagedCollection<OrderSummary>({ path: "/orders", queryKey: ["returns", "orders"], page: orderPage, setPage: setOrderPage })
  const [returnPage, setReturnPage] = useState(0)
  const returnsQuery = usePagedCollection<ReturnSummary>({ path: "/returns", queryKey: ["returns", "page"], page: returnPage, setPage: setReturnPage, sort: "created_at" })
  const orders = ordersQuery.items
  const returns = returnsQuery.items
  const loading = ordersQuery.isLoading || returnsQuery.isLoading
  const error =
    (ordersQuery.error instanceof Error ? ordersQuery.error.message : null) ??
    (returnsQuery.error instanceof Error ? returnsQuery.error.message : null)



  const orderRequest = useRef(0)
  async function selectOrder(orderId: string) {
    const request = ++orderRequest.current
    setSelectedOrderId(orderId)
    setSelectedOrder(null)
    setFormItems([])
    setReturnedQuantityByOrderItemId(new Map())
    setFormError(null)
    setSuccess(null)

    if (!orderId) {
      setLoadingOrder(false)
      return
    }

    setLoadingOrder(true)

    try {
      const order = await queryClient.fetchQuery({
        queryKey: ["orders", "detail", orderId],
        queryFn: () => getOrder(orderId),
        staleTime: 60_000,
      })
      if (request !== orderRequest.current) return
      setSelectedOrder(order)
      setFormItems(
        order.items.map((item) => ({
          order_item_id: item.id,
          selected: false,
          quantity: "",
        }))
      )
      setReturnedQuantityByOrderItemId(new Map(order.items.map(item => [item.id, toNumber(item.returned_quantity)])))
    } catch (err) {
      if (request !== orderRequest.current) return
      setFormError(
        err instanceof Error ? err.message : "Unable to load order detail."
      )
    } finally {
      if (request === orderRequest.current) setLoadingOrder(false)
    }
  }

  function toggleItem(orderItemId: string, selected: boolean) {
    setFormItems((currentItems) =>
      currentItems.map((item) =>
        item.order_item_id === orderItemId
          ? { ...item, selected, quantity: selected ? item.quantity || "1" : "" }
          : item
      )
    )
  }

  function changeQuantity(orderItemId: string, quantity: string) {
    setFormItems((currentItems) =>
      currentItems.map((item) =>
        item.order_item_id === orderItemId ? { ...item, quantity } : item
      )
    )
  }

  function validatePayload(): ReturnPayload | null {
    if (!selectedOrder) {
      setFormError("Select an order before creating a return.")
      return null
    }

    if (!reason.trim()) {
      setFormError("Return reason is required.")
      return null
    }

    const selectedItems = formItems.filter((item) => item.selected)

    if (selectedItems.length === 0) {
      setFormError("Select at least one item to return.")
      return null
    }

    const orderItemById = new Map(
      selectedOrder.items.map((item) => [item.id, item])
    )

    for (const item of selectedItems) {
      const orderItem = orderItemById.get(item.order_item_id)
      const requestedQuantity = stockThousandths(item.quantity)
      const purchasedQuantity = stockThousandths(orderItem?.quantity ?? 0) ?? 0
      const alreadyReturned =
        returnedQuantityByOrderItemId.get(item.order_item_id) ?? 0
      const remainingQuantity = Math.max(
        purchasedQuantity - (stockThousandths(alreadyReturned) ?? 0),
        0
      )

      if (!orderItem || requestedQuantity === null) {
        setFormError(quantityMessage)
        return null
      }

      if (requestedQuantity > remainingQuantity) {
        setFormError("Return quantity cannot exceed remaining quantity.")
        return null
      }
    }

    return {
      order_id: selectedOrder.id,
      reason: reason.trim(),
      restock,
      items: selectedItems.map((item) => ({
        order_item_id: item.order_item_id,
        quantity: item.quantity,
      })),
      refund_method: refundMethod,
      refund_reference: refundReference.trim() || null,
    }
  }

  async function submitReturn() {
    if (submitting) {
      return
    }

    const payload = validatePayload()

    if (!payload) {
      return
    }

    setSubmitting(true)
    setFormError(null)
    setSuccess(null)

    try {
      const createdReturn = await createReturn(payload)
      orderRequest.current++
      setSelectedOrderId("")
      setSelectedOrder(null)
      setFormItems([])
      setReturnedQuantityByOrderItemId(new Map())
      setReason("")
      setRestock(true)
      setRefundMethod("cash")
      setRefundReference("")
      setSelectedReturnId(createdReturn.id)
      setSuccess(
        `Return completed. Refund amount: ${formatMoney(
          createdReturn.total_refund_amount
        )}`
      )
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["returns", "page"] }),
        queryClient.invalidateQueries({ queryKey: ["returns", "orders"] }),
        queryClient.invalidateQueries({ queryKey: ["orders"] }),
        queryClient.invalidateQueries({ queryKey: ["inventory"] }),
        queryClient.invalidateQueries({ queryKey: ["dashboard"] }),
        queryClient.invalidateQueries({ queryKey: ["reports"] }),
        queryClient.invalidateQueries({ queryKey: ["customers", "profile"] }),
        queryClient.invalidateQueries({ queryKey: ["invoices"] }),
        queryClient.invalidateQueries({ queryKey: ["products"] }),
        queryClient.invalidateQueries({ queryKey: ["pos", "products"] }),
      ])
    } catch (err) {
      setFormError(
        err instanceof Error ? err.message : "Return could not be completed."
      )
    } finally {
      setSubmitting(false)
    }
  }

  function selectReturn(returnSummary: ReturnSummary) {
    setSelectedReturnId(returnSummary.id)
  }

  return (
    <main className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-normal">Returns</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Process completed-order returns and review refund history.
        </p>
      </div>

      {error ? (
        <Feedback>{error}</Feedback>
      ) : null}

      {success ? (
        <div className="rounded-lg border border-green-600/30 bg-green-600/5 p-4 text-sm text-green-700">
          {success}
        </div>
      ) : null}

      <Card className="rounded-lg">
        <CardHeader className="border-b">
          <CardTitle>Create Return</CardTitle>
          <CardDescription>
            Backend return processing calculates all refund amounts.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {formError ? (
            <Feedback>{formError}</Feedback>
          ) : null}
          <CollectionFilters collection={ordersQuery} sorts={{ created_at: "Date", total_amount: "Total", status: "Status" }} />
          {ordersQuery.pager}
            <ReturnCreatePanel
            orders={orders}
            order={selectedOrder}
            selectedOrderId={selectedOrderId}
            formItems={formItems}
            returnedQuantityByOrderItemId={returnedQuantityByOrderItemId}
            reason={reason}
            restock={restock}
            refundMethod={refundMethod}
            refundReference={refundReference}
            loadingOrder={loadingOrder}
            submitting={submitting}
            onOrderChange={selectOrder}
            onToggleItem={toggleItem}
            onQuantityChange={changeQuantity}
            onReasonChange={setReason}
            onRestockChange={setRestock}
            onRefundMethodChange={setRefundMethod}
            onRefundReferenceChange={setRefundReference}
            onSubmit={submitReturn}
          />
        </CardContent>
      </Card>

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(420px,520px)]">
        <Card className="rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>Return History</CardTitle>
            <CardDescription>
              Newest returns appear first. Select one for detail.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <CollectionFilters collection={returnsQuery} sorts={{ created_at: "Date", reason: "Reason" }} />
            <ReturnsHistoryTable
              returns={returns}
              selectedReturnId={selectedReturnId}
              loading={loading}
              onSelectReturn={selectReturn}
            />
            {returnsQuery.pager}
          </CardContent>
        </Card>

        <Card className="h-fit rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>Return Detail</CardTitle>
            <CardDescription>
              Refund and item values come from the backend.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ReturnDetailPanel
              returnDetail={detailQuery.data ?? null}
              loading={detailQuery.isLoading}
              error={detailQuery.error?.message ?? null}
            />
          </CardContent>
        </Card>
      </div>
    </main>
  )
}
