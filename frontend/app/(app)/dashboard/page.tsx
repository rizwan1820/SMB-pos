"use client"

import { useMoneyFormatter } from "@/lib/use-money-formatter"
import { Feedback } from "@/components/ui/feedback"

import { useQuery } from "@tanstack/react-query"
import { useEffect, useMemo, useState } from "react"
import { useDashboardAccess } from "@/components/query-provider"
import {
  AlertTriangle,
  Banknote,
  Boxes,
  ReceiptText,
  RotateCcw,
  TrendingUp,
} from "lucide-react"

import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { DateRangeFilter } from "@/app/(app)/reports/_components/date-range-filter"
import { KpiGrid } from "@/app/(app)/reports/_components/kpi-grid"
import { getDashboardReport, DashboardPermissionError } from "@/app/(app)/reports/_lib/report-api"
import type { DateRangeState } from "@/app/(app)/reports/_lib/report-types"

const today = new Date().toISOString().slice(0, 10)

export default function DashboardPage() {
  const access = useDashboardAccess()
  return access.denied ? <DashboardDenied /> : <DashboardContent />
}

function DashboardDenied() {
  return (
    <section aria-labelledby="dashboard-denied-title" className="space-y-4">
      <h1 id="dashboard-denied-title" className="text-2xl font-semibold">Dashboard access unavailable</h1>
      <Feedback variant="info">You do not have permission to view the dashboard. Use the navigation to access your authorized modules.</Feedback>
    </section>
  )
}

function DashboardContent() {
  const formatMoney = useMoneyFormatter()
  const access = useDashboardAccess()
  const [rangeState, setRangeState] = useState<DateRangeState>({
    range: "today",
    startDate: today,
    endDate: today,
  })
  const hasValidRange =
    rangeState.range !== "custom" ||
    Boolean(rangeState.startDate && rangeState.endDate)
  const dashboardQuery = useQuery({
    queryKey: ["dashboard", rangeState.range === "today" ? "today" : rangeState],
    queryFn: ({ signal }) => getDashboardReport(rangeState, signal),
    enabled: hasValidRange && !access.denied,
    retry: (count, error) => !(error instanceof DashboardPermissionError) && count < 1,
  })
  const denied = access.denied || dashboardQuery.error instanceof DashboardPermissionError
  useEffect(() => { if (denied && !access.denied) access.deny() }, [denied, access])
  const report = denied ? null : dashboardQuery.data ?? null
  const error =
    dashboardQuery.error instanceof Error ? dashboardQuery.error.message : null

  const metricCards = useMemo(
    () => [
      {
        title: "Total Sales",
        value: report ? formatMoney(report.total_sales) : formatMoney(0),
        description: "Completed orders",
        icon: Banknote,
      },
      {
        title: "Orders",
        value: report ? String(report.order_count) : "0",
        description: "Completed orders",
        icon: ReceiptText,
      },
      {
        title: "Products Sold",
        value: report ? String(report.products_sold) : "0",
        description: "Completed order items",
        icon: Boxes,
      },
      {
        title: "Returns/Refunds",
        value: report ? formatMoney(report.total_refunds) : formatMoney(0),
        description: "Completed refunds",
        icon: RotateCcw,
      },
      {
        title: "Average Order Value",
        value: report ? formatMoney(report.average_order_value) : formatMoney(0),
        description: "Sales divided by orders",
        icon: TrendingUp,
      },
      {
        title: "Low Stock",
        value: report ? String(report.low_stock_count) : "0",
        description: "Products needing attention",
        icon: AlertTriangle,
      },
    ],
    [report, formatMoney]
  )

  if (denied) return <DashboardDenied />

  return (
    <main className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-normal">Dashboard</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Review sales, refunds, and inventory signals from backend reports.
        </p>
      </div>

      <DateRangeFilter value={rangeState} onChange={setRangeState} />

      {error ? (
        <Card className="rounded-lg border-destructive/30 bg-destructive/5">
          <CardHeader>
            <CardTitle>Dashboard unavailable</CardTitle>
            <CardDescription>{error}</CardDescription>
          </CardHeader>
        </Card>
      ) : null}

      <KpiGrid cards={metricCards} loading={dashboardQuery.isLoading} />
    </main>
  )
}
