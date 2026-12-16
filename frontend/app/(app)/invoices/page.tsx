"use client"

import { LoadingState } from "@/components/ui/skeleton"

import { Feedback } from "@/components/ui/feedback"

import { Table } from "@/components/ui/table"

import { usePagedCollection, CollectionFilters } from "@/components/ui/paged-collection"



import Link from "next/link"
import { useState } from "react"
import { Eye, FileText, X } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { useWorkspaceIdentity } from "@/components/workspace-identity"

type InvoiceSummary = {
  id: string
  invoice_number: string
  invoice_date: string
  order_id: string
  customer_name: string | null
  total_amount: string | number
  payments: { id: string; method: string; status: string }[]
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value))
}

import { formatMoney } from "@/lib/currency"

function titleCase(value: string | null) {
  if (!value) {
    return "Not recorded"
  }

  return value.replace(/_/g, " ").replace(/\b\w/g, (match) =>
    match.toUpperCase()
  )
}

export default function InvoicesPage() {
  const [page, setPage] = useState(0)
  const [startDate, setStartDate] = useState("")
  const [endDate, setEndDate] = useState("")

  const invoicesQuery = usePagedCollection<InvoiceSummary>({ path: "/invoices", queryKey: ["invoices"], page, setPage,
    sort: "invoice_date", filters: { ...(startDate ? { start_date: startDate } : {}), ...(endDate ? { end_date: endDate } : {}) } })
  const invoices = invoicesQuery.items
  const { currency } = useWorkspaceIdentity()
  const error =
    invoicesQuery.error instanceof Error ? invoicesQuery.error.message : null

  function clearFilters() {
    setPage(0)
    invoicesQuery.setSearch("")
    setStartDate("")
    setEndDate("")
  }

  return (
    <main className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-normal">Invoices</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Search invoice history using backend-confirmed totals.
        </p>
      </div>

      <Card className="rounded-lg">
        <CardHeader className="border-b">
          <CardTitle>Invoice History</CardTitle>
          <CardDescription>
            Newest invoices appear first. Filters use invoice date.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 lg:grid-cols-[minmax(220px,1fr)_160px_160px_auto] lg:items-end">
            <CollectionFilters collection={invoicesQuery} sorts={{ invoice_date: "Date", invoice_number: "Invoice", customer_name: "Customer", total_amount: "Total" }} />

            <div className="space-y-1.5">
              <Label htmlFor="invoice-start-date">Start Date</Label>
              <Input
                id="invoice-start-date"
                type="date"
                value={startDate}
                onChange={(event) => { setPage(0); setStartDate(event.target.value) }}
              />
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="invoice-end-date">End Date</Label>
              <Input
                id="invoice-end-date"
                type="date"
                value={endDate}
                onChange={(event) => { setPage(0); setEndDate(event.target.value) }}
              />
            </div>

            <Button
              type="button"
              variant="outline"
              onClick={clearFilters}
              disabled={!invoicesQuery.search && !startDate && !endDate}
            >
              <X aria-hidden="true" />
              Clear
            </Button>
          </div>

          {error ? (
            <Feedback>{error}</Feedback>
          ) : null}

          <div className="overflow-x-auto rounded-lg border">
            <Table className="w-full min-w-[820px] text-sm">
              <thead className="bg-muted/60 text-left">
                <tr>
                  <th className="px-3 py-2 font-medium">Invoice</th>
                  <th className="px-3 py-2 font-medium">Date</th>
                  <th className="px-3 py-2 font-medium">Customer</th>
                  <th className="px-3 py-2 font-medium">Total</th>
                  <th className="px-3 py-2 font-medium">Payment</th>
                  <th className="px-3 py-2 text-right font-medium">Action</th>
                </tr>
              </thead>
              <tbody>
                {invoicesQuery.isLoading ? (
                  <tr>
                    <td
                      colSpan={6}
                      className="px-3 py-10 text-center text-muted-foreground"
                    ><LoadingState label="Loading invoices..." /></td>
                  </tr>
                ) : invoices.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-3 py-10 text-center">
                      <div className="flex flex-col items-center gap-2 text-muted-foreground">
                        <FileText aria-hidden="true" className="size-8" />
                        <span>No invoices match these filters.</span>
                      </div>
                    </td>
                  </tr>
                ) : (
                  invoices.map((invoice) => (
                    <tr key={invoice.id} className="border-t">
                      <td className="px-3 py-3 font-medium">
                        <div>{invoice.invoice_number}</div>
                        <div className="text-xs text-muted-foreground">
                          Order {invoice.order_id.slice(0, 8)}
                        </div>
                      </td>
                      <td className="px-3 py-3">
                        {formatDate(invoice.invoice_date)}
                      </td>
                      <td className="px-3 py-3">
                        {invoice.customer_name || "Walk-in"}
                      </td>
                      <td className="px-3 py-3 font-medium">
                        {formatMoney(invoice.total_amount, currency)}
                      </td>
                      <td className="px-3 py-3">
                        {invoice.payments.length === 0 ? "Not recorded" : invoice.payments.map(payment => (
                          <div key={payment.id}>{titleCase(payment.method)} - {titleCase(payment.status)}</div>
                        ))}
                      </td>
                      <td className="px-3 py-3 text-right">
                        <Link
                          href={`/invoices/${invoice.id}`}
                          className="inline-flex h-8 items-center justify-center gap-1.5 rounded-lg border border-border bg-background px-2.5 text-sm font-medium hover:bg-muted"
                        >
                          <Eye aria-hidden="true" className="size-4" />
                          View Invoice
                        </Link>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </Table>
          </div>
          {invoicesQuery.pager}
        </CardContent>
      </Card>
    </main>
  )
}
