"use client"

import { useQuery } from "@tanstack/react-query"
import type { ComponentType, SVGProps } from "react"
import { useState } from "react"
import {
  BadgeDollarSign,
  PackageSearch,
  Boxes,
  RotateCcw,
  Users,
} from "lucide-react"

import { CatalogPager } from "@/components/ui/catalog-pager"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { CustomersSection } from "@/app/(app)/reports/_components/customers-section"
import { DateRangeFilter } from "@/app/(app)/reports/_components/date-range-filter"
import { InventorySection } from "@/app/(app)/reports/_components/inventory-section"
import { ProductsSection } from "@/app/(app)/reports/_components/products-section"
import { ReturnsSection } from "@/app/(app)/reports/_components/returns-section"
import { SalesSection } from "@/app/(app)/reports/_components/sales-section"
import {
  getCustomersReport,
  getInventoryReport,
  getProductsReport,
  getReturnsReport,
  getSalesReport,
} from "@/app/(app)/reports/_lib/report-api"
import type {
  CustomersReport,
  DateRangeState,
  InventoryReport,
  ProductsReport,
  ReturnsReport,
  SalesReport,
} from "@/app/(app)/reports/_lib/report-types"

type ReportTab = "sales" | "products" | "inventory" | "customers" | "returns"
type ReportResult =
  | SalesReport
  | ProductsReport
  | InventoryReport
  | CustomersReport
  | ReturnsReport

const today = new Date().toISOString().slice(0, 10)

const tabs: Array<{
  value: ReportTab
  label: string
  icon: ComponentType<SVGProps<SVGSVGElement>>
}> = [
  { value: "sales", label: "Sales", icon: BadgeDollarSign },
  { value: "products", label: "Products", icon: PackageSearch },
  { value: "inventory", label: "Inventory", icon: Boxes },
  { value: "customers", label: "Customers", icon: Users },
  { value: "returns", label: "Returns", icon: RotateCcw },
]

export default function ReportsPage() {
  const [rangeState, setRangeState] = useState<DateRangeState>({
    range: "today",
    startDate: today,
    endDate: today,
  })
  const [activeTab, setActiveTab] = useState<ReportTab>("sales")
  const [salesPage, setSalesPage] = useState(0)
  const [productPage, setProductPage] = useState(0)
  const [inventoryPage, setInventoryPage] = useState(0)
  const hasValidRange =
    rangeState.range !== "custom" ||
    Boolean(rangeState.startDate && rangeState.endDate)
  const reportQuery = useQuery<ReportResult>({
    queryKey: [
      "reports",
      activeTab,
      activeTab === "inventory" ? inventoryPage : rangeState,
      activeTab === "sales" ? salesPage : activeTab === "products" ? productPage : 0,
    ],
    queryFn: () => {
      if (activeTab === "sales") {
        return getSalesReport(rangeState, salesPage)
      }

      if (activeTab === "products") {
        return getProductsReport(rangeState, productPage)
      }

      if (activeTab === "inventory") {
        return getInventoryReport(inventoryPage)
      }

      if (activeTab === "customers") {
        return getCustomersReport(rangeState)
      }

      return getReturnsReport(rangeState)
    },
    enabled: activeTab === "inventory" || hasValidRange,
  })
  const activeReport = reportQuery.data ?? null
  const error =
    reportQuery.error instanceof Error ? reportQuery.error.message : null

  return (
    <main className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-normal">Reports</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Review Phase 1 sales, product, customer, and return reports.
        </p>
      </div>

      <DateRangeFilter value={rangeState} onChange={value => { setSalesPage(0); setRangeState(value) }} />

      <div className="flex flex-wrap gap-2">
        {tabs.map((tab) => {
          const Icon = tab.icon

          return (
            <Button
              key={tab.value}
              type="button"
              variant={activeTab === tab.value ? "default" : "outline"}
              onClick={() => setActiveTab(tab.value)}
            >
              <Icon aria-hidden="true" />
              {tab.label}
            </Button>
          )
        })}
      </div>

      {error ? (
        <Card className="rounded-lg border-destructive/30 bg-destructive/5">
          <CardHeader>
            <CardTitle>Report unavailable</CardTitle>
            <CardDescription>{error}</CardDescription>
          </CardHeader>
        </Card>
      ) : null}

      {!activeReport && reportQuery.isLoading ? (
        <div className="grid gap-4">
          <Card className="min-h-52 animate-pulse rounded-lg" />
          <Card className="min-h-52 animate-pulse rounded-lg" />
        </div>
      ) : null}

      {activeTab === "sales" && activeReport ? (
        <div className="space-y-3"><CatalogPager page={salesPage} count={(activeReport as SalesReport).order_totals.length} onPage={setSalesPage} /><SalesSection report={activeReport as SalesReport} /></div>
      ) : null}

      {activeTab === "products" && activeReport ? (
        <div className="space-y-3"><ProductsSection report={activeReport as ProductsReport} /><CatalogPager page={productPage} count={(activeReport as ProductsReport).low_stock_products.length} onPage={setProductPage} /></div>
      ) : null}

      {activeTab === "inventory" && activeReport ? (
        <div className="space-y-3">
          <div className="flex items-center gap-2">
            <Button variant="outline" disabled={!inventoryPage} onClick={() => setInventoryPage(inventoryPage - 1)}>Previous</Button>
            <span>Page {inventoryPage + 1}</span>
            <Button variant="outline" disabled={(inventoryPage + 1) * 25 >= (activeReport as InventoryReport).total_products} onClick={() => setInventoryPage(inventoryPage + 1)}>Next</Button>
          </div>
          <InventorySection report={activeReport as InventoryReport} />
        </div>
      ) : null}

      {activeTab === "customers" && activeReport ? (
        <CustomersSection report={activeReport as CustomersReport} />
      ) : null}

      {activeTab === "returns" && activeReport ? (
        <ReturnsSection report={activeReport as ReturnsReport} />
      ) : null}
    </main>
  )
}
