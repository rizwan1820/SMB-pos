import { act, useEffect } from "react"
import { createRoot, type Root } from "react-dom/client"
import { useQueryClient, type QueryClient } from "@tanstack/react-query"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import Dashboard from "../app/(app)/dashboard/page"
import { WorkspaceIdentity } from "../components/workspace-identity"
import { QueryProvider, useDashboardAccess } from "../components/query-provider"
import type { DashboardReport } from "../app/(app)/reports/_lib/report-types"

const report: DashboardReport = { total_sales: "123.45", total_refunds: "0", net_sales: "123.45",
  order_count: 1, products_sold: "2", average_order_value: "123.45", low_stock_count: 0 }
let root: Root
let node: HTMLDivElement
let client: QueryClient
function Workspace({ currency = "USD" }: { currency?: string }) {
  const queryClient = useQueryClient()
  useEffect(() => { client = queryClient }, [queryClient])
  const access = useDashboardAccess()
  return <><a href="/products">Products</a><button onClick={access.deny}>Deny dashboard</button><WorkspaceIdentity.Provider value={{ id: "actor-a", business_id: "business-a", role_id: "role-a", currency, timezone: "Asia/Karachi" }}><Dashboard /></WorkspaceIdentity.Provider></>
}
async function settle() { await act(async () => { await new Promise(resolve => setTimeout(resolve, 10)) }) }
beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubEnv("NEXT_PUBLIC_API_URL", "http://localhost:8000")
  vi.stubGlobal("fetch", vi.fn())
  node = document.createElement("div")
  root = createRoot(node)
})
afterEach(async () => { await act(async () => root.unmount()); vi.unstubAllGlobals(); vi.unstubAllEnvs() })

it("seeds only explicitly authorized bootstrap data without another request", async () => {
  await act(async () => root.render(<QueryProvider dashboardAllowed initialDashboard={report}><Workspace /></QueryProvider>))
  expect(node.textContent).toContain("123.45")
  expect(fetch).not.toHaveBeenCalled()
})

it("denied bootstrap ignores supplied totals and keeps authorized navigation", async () => {
  await act(async () => root.render(<QueryProvider dashboardAllowed={false} initialDashboard={report}><Workspace /></QueryProvider>))
  expect(node.textContent).toContain("Dashboard access unavailable")
  expect(node.querySelector("a")?.getAttribute("href")).toBe("/products")
  expect(node.textContent).not.toContain("123.45")
  expect(fetch).not.toHaveBeenCalled()
  expect(client.getQueryData(["dashboard", "today"])).toBeUndefined()
})

it("deep-link 403 is not retried and does not redirect the workspace", async () => {
  vi.mocked(fetch).mockResolvedValue(Response.json({ detail: "Dashboard permission required" }, { status: 403 }))
  await act(async () => root.render(<QueryProvider><Workspace /></QueryProvider>))
  await settle()
  expect(node.textContent).toContain("Dashboard access unavailable")
  expect(node.textContent).not.toContain("Total Sales")
  expect(node.querySelector("a")).not.toBeNull()
  expect(fetch).toHaveBeenCalledTimes(1)
})

it("a denied refresh removes previously cached totals across dashboard ranges", async () => {
  await act(async () => root.render(<QueryProvider dashboardAllowed initialDashboard={report}><Workspace /></QueryProvider>))
  client.setQueryData(["dashboard", "yesterday"], report)
  vi.mocked(fetch).mockResolvedValue(Response.json({ detail: "Dashboard permission required" }, { status: 403 }))
  await act(async () => { await client.refetchQueries({ queryKey: ["dashboard", "today"] }) })
  await settle()
  expect(node.textContent).toContain("Dashboard access unavailable")
  expect(node.textContent).not.toContain("123.45")
  expect(client.getQueriesData({ queryKey: ["dashboard"] })).toEqual([])
})

it("denial cancels pending data and a late result cannot restore totals", async () => {
  let finish!: (response: Response) => void
  vi.mocked(fetch).mockImplementation(() => new Promise(resolve => { finish = resolve }))
  await act(async () => root.render(<QueryProvider><Workspace /></QueryProvider>))
  await act(async () => node.querySelector("button")!.click())
  await act(async () => finish(Response.json(report)))
  await settle()
  expect(node.textContent).toContain("Dashboard access unavailable")
  expect(node.textContent).not.toContain("123.45")
  expect(client.getQueriesData({ queryKey: ["dashboard"] })).toEqual([])
})

it("a new identity cannot inherit a previous authorized dashboard cache", async () => {
  await act(async () => root.render(<QueryProvider key="a" dashboardAllowed initialDashboard={report}><Workspace /></QueryProvider>))
  await act(async () => root.render(<QueryProvider key="b" dashboardAllowed={false}><Workspace /></QueryProvider>))
  expect(node.textContent).not.toContain("123.45")
  expect(node.textContent).toContain("Dashboard access unavailable")
  expect(fetch).not.toHaveBeenCalled()
})

it("refreshes monetary labels when the verified currency changes without another request", async () => {
  await act(async () => root.render(
    <QueryProvider dashboardAllowed initialDashboard={report}>
      <Workspace currency="USD" />
    </QueryProvider>
  ))
  expect(node.textContent).toContain("$123.45")

  await act(async () => root.render(
    <QueryProvider dashboardAllowed initialDashboard={report}>
      <Workspace currency="PKR" />
    </QueryProvider>
  ))
  expect(node.textContent).toContain("Rs. 123.45")
  expect(node.textContent).not.toContain("$123.45")
  expect(fetch).not.toHaveBeenCalled()
})
