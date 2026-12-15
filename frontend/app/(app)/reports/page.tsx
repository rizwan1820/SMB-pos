"use client"

import { useQuery } from "@tanstack/react-query"
import type { ComponentType, SVGProps } from "react"
import { useEffect, useState } from "react"
import {
  BadgeDollarSign,
  PackageSearch,
  Boxes,
  RotateCcw,
  Users,
} from "lucide-react"

import { DEFAULT_PAGE_SIZE, clampPage, type PageSize } from "@/lib/pagination"
import { CollectionFilters } from "@/components/ui/paged-collection"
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
  getReturnsReport,
  getPaginatedReport,
  type ReportPagination,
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
  const [pageSize, setPageSize] = useState<PageSize>(DEFAULT_PAGE_SIZE)
  const [movementPage, setMovementPage] = useState(0)
  const [movementSize, setMovementSize] = useState<PageSize>(DEFAULT_PAGE_SIZE)
  const [search, setSearch] = useState("")
  const [term, setTerm] = useState("")
  const [sortBy, setSortBy] = useState("created_at")
  const [sortOrder, setSortOrder] = useState("desc")
  function resetPages() { setSalesPage(0); setProductPage(0); setInventoryPage(0); setMovementPage(0) }
  useEffect(() => {
    if (search.trim() === term) return
    const timer = setTimeout(() => { setTerm(search.trim()); setSalesPage(0); setProductPage(0); setInventoryPage(0) }, 250)
    return () => clearTimeout(timer)
  }, [search, term])
  const page = activeTab === "sales" ? salesPage : activeTab === "products" ? productPage : inventoryPage
  const setPage = activeTab === "sales" ? setSalesPage : activeTab === "products" ? setProductPage : setInventoryPage
  const paginated = ["sales", "products", "inventory"].includes(activeTab)
  const sorts: Record<string, string> = activeTab === "sales" ? { created_at: "Date", total_amount: "Total" } : activeTab === "products" ? { name: "Name", sku: "SKU" } : { name: "Name", sku: "SKU", current_stock: "Stock", inventory_value: "Value" }
  const params = new URLSearchParams({ include_total: "true", limit: String(pageSize), offset: String(page * pageSize),
    search: term, sort_by: sortBy, sort_order: sortOrder, movement_offset: String(movementPage * movementSize), movement_limit: String(movementSize) })
  const hasValidRange =
    rangeState.range !== "custom" ||
    Boolean(rangeState.startDate && rangeState.endDate)
  const reportQuery = useQuery<ReportResult & { pagination?: ReportPagination; movement_pagination?: ReportPagination }>({
    queryKey: [
      "reports",
      activeTab, params.toString(),
      activeTab === "inventory" ? inventoryPage : rangeState,
      activeTab === "sales" ? salesPage : activeTab === "products" ? productPage : 0,
    ],
    queryFn: ({ signal }) => {
      if (paginated) return getPaginatedReport<ReportResult>(activeTab, rangeState, params, signal)

      if (activeTab === "customers") {
        return getCustomersReport(rangeState)
      }

      return getReturnsReport(rangeState)
    },
    enabled: activeTab === "inventory" || hasValidRange,
  })
  const activeReport = reportQuery.data ?? null
  if (reportQuery.isSuccess && !reportQuery.isFetching && activeReport?.pagination) {
    const valid = clampPage(page, activeReport.pagination.total, pageSize)
    if (valid !== page) setPage(valid)
    if (activeReport.movement_pagination) {
      const validMovement = clampPage(movementPage, activeReport.movement_pagination.total, movementSize)
      if (validMovement !== movementPage) setMovementPage(validMovement)
    }
  }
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

      <DateRangeFilter value={rangeState} onChange={value => { resetPages(); setRangeState(value) }} />

      <div className="flex flex-wrap gap-2">
        {tabs.map((tab) => {
          const Icon = tab.icon

          return (
            <Button
              key={tab.value}
              type="button"
              variant={activeTab === tab.value ? "default" : "outline"}
              onClick={() => { setActiveTab(tab.value); resetPages(); setSearch(""); setTerm(""); setSortBy(tab.value === "sales" ? "created_at" : "name"); setSortOrder(tab.value === "sales" ? "desc" : "asc") }}
            >
              <Icon aria-hidden="true" />
              {tab.label}
            </Button>
          )
        })}
      </div>

      {paginated && <CollectionFilters collection={{ search, setSearch, sortBy, sortOrder,
        setSort: value => { setSortBy(value); resetPages() }, setDirection: value => { setSortOrder(value); resetPages() } }}
        sorts={sorts} label="Search report rows" />}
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
        <div className="space-y-3"><SalesSection report={activeReport as SalesReport} /></div>
      ) : null}

      {activeTab === "products" && activeReport ? (
        <div className="space-y-3"><ProductsSection report={activeReport as ProductsReport} /></div>
      ) : null}

      {activeTab === "inventory" && activeReport ? (
        <div className="space-y-3">
          <InventorySection report={activeReport as InventoryReport} movementPager={
            <CatalogPager page={movementPage} onPage={setMovementPage} pageSize={movementSize}
              onPageSize={size => { setMovementSize(size); setMovementPage(0) }} loading={reportQuery.isFetching}
              total={activeReport.movement_pagination?.total ?? 0} />
          } />
        </div>
      ) : null}

      {paginated && <CatalogPager page={page} onPage={setPage} pageSize={pageSize}
        onPageSize={size => { setPageSize(size); resetPages() }} loading={reportQuery.isFetching}
        total={activeReport?.pagination?.total ?? 0} />}

      {activeTab === "customers" && activeReport ? (
        <CustomersSection report={activeReport as CustomersReport} />
      ) : null}

      {activeTab === "returns" && activeReport ? (
        <ReturnsSection report={activeReport as ReturnsReport} />
      ) : null}
    </main>
  )
}
