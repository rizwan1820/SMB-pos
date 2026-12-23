"use client"

import { Feedback } from "@/components/ui/feedback"

import { usePagedCollection, CollectionFilters } from "@/components/ui/paged-collection"
import { useQuery } from "@tanstack/react-query"
import { useState } from "react"

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { OrderDetailPanel } from "@/app/(app)/orders/_components/order-detail-panel"
import { OrdersTable } from "@/app/(app)/orders/_components/orders-table"
import {
  getOrder,
} from "@/app/(app)/orders/_lib/order-api"
import type { OrderSummary } from "@/app/(app)/orders/_lib/order-types"

export default function OrdersPage() {
  const [selectedOrderId, setSelectedOrderId] = useState<string | null>(null)

  const [orderPage, setOrderPage] = useState(0)
  const ordersQuery = usePagedCollection<OrderSummary>({ path: "/orders", queryKey: ["orders", "page"], page: orderPage, setPage: setOrderPage, sort: "created_at" })
  const orderDetailQuery = useQuery({
    queryKey: ["orders", "detail", selectedOrderId],
    queryFn: () => getOrder(selectedOrderId as string),
    enabled: Boolean(selectedOrderId),
  })

  const orders = ordersQuery.items
  const selectedOrder = orderDetailQuery.data ?? null
  const error =
    ordersQuery.error instanceof Error ? ordersQuery.error.message : null
  const detailError =
    orderDetailQuery.error instanceof Error ? orderDetailQuery.error.message : null


  async function selectOrder(order: OrderSummary) {
    setSelectedOrderId(order.id)
  }

  return (
    <main className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-normal">Orders</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Review completed checkout history and backend-confirmed totals.
        </p>
      </div>

      {error ? (
        <Feedback>{error}</Feedback>
      ) : null}

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_minmax(420px,520px)]">
        <Card className="rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>Order History</CardTitle>
            <CardDescription>
              Newest orders appear first. Select an order to inspect details.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <CollectionFilters collection={ordersQuery} sorts={{ created_at: "Date", total_amount: "Total", status: "Status" }} />
            <OrdersTable
              orders={orders}
              selectedOrderId={selectedOrderId}
              loading={ordersQuery.isLoading}
              onSelectOrder={selectOrder}
            />
            {ordersQuery.pager}
          </CardContent>
        </Card>

        <Card className="h-fit rounded-lg">
          <CardHeader className="border-b">
            <CardTitle>Order Detail</CardTitle>
            <CardDescription>
              Financial values come from the checkout backend.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <OrderDetailPanel
              order={selectedOrder}
              loading={orderDetailQuery.isLoading}
              error={detailError}
            />
          </CardContent>
        </Card>
      </div>
    </main>
  )
}
