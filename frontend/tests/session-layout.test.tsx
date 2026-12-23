import { act, useEffect } from "react"
import { createRoot, type Root } from "react-dom/client"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import AppLayout from "../app/(app)/layout"
import { useMoneyFormatter } from "../lib/use-money-formatter"
import { useWorkspaceIdentity } from "../components/workspace-identity"
import { beginSessionTransition, endSessionTransition, notifySessionChange } from "../components/session-cache"

const replace = vi.fn()
const router = { replace }
const clear = vi.fn()
const cancelQueries = vi.fn(async () => undefined)
const queryClient = { clear, cancelQueries }
let currentPath = "/customers"

vi.mock("next/navigation", () => ({
  useRouter: () => router,
  usePathname: () => currentPath,
}))
vi.mock("@tanstack/react-query", () => ({
  useQueryClient: () => queryClient,
}))
vi.mock("../components/query-provider", () => ({
  QueryProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}))
vi.mock("../components/ui/app-sidebar", () => ({
  AppSidebar: () => <aside>Navigation</aside>,
}))
vi.mock("../components/ui/app-header", () => ({
  AppHeader: () => <header>Header</header>,
}))

let container: HTMLDivElement
let root: Root
const actorA = { id: "a", business_id: "business-a", role_id: "role-a", currency: "PKR", timezone: "Asia/Karachi", name: "A", is_platform_admin: false }
const actorB = { id: "b", business_id: "business-b", role_id: "role-b", currency: "USD", timezone: "America/New_York", name: "B", is_platform_admin: false }
async function settleSession() {
  await act(async () => { await new Promise((resolve) => setTimeout(resolve, 0)) })
}

beforeEach(() => {
  vi.stubEnv("NEXT_PUBLIC_API_URL", "http://localhost:8001")
  vi.stubGlobal("fetch", vi.fn())
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  currentPath = "/customers"
  container = document.createElement("div")
  document.body.append(container)
  root = createRoot(container)
})

afterEach(async () => {
  await act(async () => root.unmount())
  container.remove()
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
  vi.clearAllMocks()
  vi.useRealTimers()
})

it.each([429, 500, 503])("quarantines HTTP %s and recovers only on manual retry", async status => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA)))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  vi.mocked(fetch).mockResolvedValueOnce(new Response("SENSITIVE", { status }))
  await act(async () => window.dispatchEvent(new Event("focus")))
  expect(container.textContent).not.toContain("Tenant content")
  expect(container.textContent).not.toContain("SENSITIVE")
  expect(container.textContent).toContain("Retry session verification")
  expect(replace).not.toHaveBeenCalled()
  expect(clear).toHaveBeenCalled()
  await act(async () => window.dispatchEvent(new Event("focus")))
  expect(fetch).toHaveBeenCalledTimes(2)
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA)))
  await act(async () => container.querySelector("button")!.click())
  await settleSession()
  expect(container.textContent).toContain("Tenant content")
  expect(fetch).toHaveBeenCalledTimes(3)
})

it.each([401, 403])("redirects definitive session/account denial %s", async status => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response("{}", { status }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  expect(replace).toHaveBeenCalledWith("/login")
  expect(container.textContent).not.toContain("Tenant content")
})

it("network failure does not redirect or leave indefinite loading", async () => {
  vi.mocked(fetch).mockRejectedValueOnce(new TypeError("network"))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  expect(container.textContent).toContain("temporarily unavailable")
  expect(container.textContent).not.toContain("Verifying session...")
  expect(replace).not.toHaveBeenCalled()
})

it("times out ignored aborts and rejects late success", async () => {
  vi.useFakeTimers()
  let finish!: (value: Response) => void
  vi.mocked(fetch).mockReturnValueOnce(new Promise(resolve => { finish = resolve }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await act(async () => vi.advanceTimersByTimeAsync(30_001))
  expect(container.textContent).toContain("temporarily unavailable")
  await act(async () => finish(new Response(JSON.stringify(actorA))))
  expect(container.textContent).not.toContain("Tenant content")
  expect(replace).not.toHaveBeenCalled()
})

it("a cross-tab change retires a delayed manual retry", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response("{}", { status: 503 }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  let finish!: (value: Response) => void
  vi.mocked(fetch).mockReturnValueOnce(new Promise(resolve => { finish = resolve }))
  await act(async () => container.querySelector("button")!.click())
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorB)))
  await act(async () => window.dispatchEvent(new StorageEvent("storage", { key: "smb-pos:session-change" })))
  await settleSession()
  await act(async () => finish(new Response("{}", { status: 401 })))
  expect(replace).not.toHaveBeenCalled()
  expect(container.textContent).toContain("Tenant content")
})

it("remounts tenant content after a cross-tab session switch", async () => {
  const fetchMock = vi.mocked(fetch)
  fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(actorB), { status: 200 }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  expect(container.textContent).toContain("Tenant content")
  await act(async () => window.dispatchEvent(new StorageEvent("storage", { key: "smb-pos:session-change" })))
  await settleSession()
  expect(fetchMock).toHaveBeenCalledTimes(2)
  expect(container.textContent).toContain("Tenant content")
  expect(clear).toHaveBeenCalled()
})

it("hides mounted tenant content and redirects on same-tab invalidation", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  expect(container.textContent).toContain("Tenant content")
  vi.mocked(fetch).mockResolvedValueOnce(new Response("{}", { status: 401 }))
  await act(async () => notifySessionChange())
  expect(container.textContent).not.toContain("Tenant content")
  expect(replace).toHaveBeenCalledWith("/login")
})

it("redirects platform actors away from ordinary tenant routes", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ ...actorA, is_platform_admin: true }), { status: 200 }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  expect(container.textContent).not.toContain("Tenant content")
  expect(replace).toHaveBeenCalledWith("/admin/businesses")
})

it("keeps the old actor hidden while login changes cookies and rechecks after completion", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  expect(container.textContent).toContain("Tenant content")
  const transition = await act(async () => beginSessionTransition())
  expect(container.textContent).not.toContain("Tenant content")
  await act(async () => window.dispatchEvent(new StorageEvent("storage", { key: `smb-pos:session-transition:${transition}` })))
  expect(container.textContent).not.toContain("Tenant content")
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorB), { status: 200 }))
  await act(async () => endSessionTransition(transition))
  await settleSession()
  expect(container.textContent).toContain("Tenant content")
  expect(vi.mocked(fetch)).toHaveBeenCalledTimes(2)
})

it("rejects a delayed old /me response during a session transition", async () => {
  let resolveOld!: (response: Response) => void
  vi.mocked(fetch).mockReturnValueOnce(new Promise<Response>((resolve) => { resolveOld = resolve }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  const transition = await act(async () => beginSessionTransition())
  await act(async () => resolveOld(new Response(JSON.stringify(actorA), { status: 200 })))
  expect(container.textContent).not.toContain("Tenant content")
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorB), { status: 200 }))
  await act(async () => endSessionTransition(transition))
  await settleSession()
  expect(container.textContent).toContain("Tenant content")
})

it("keeps content hidden until both concurrent login transitions finish", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  const first = await act(async () => beginSessionTransition())
  const second = await act(async () => beginSessionTransition())
  await act(async () => endSessionTransition(second))
  expect(container.textContent).not.toContain("Tenant content")
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorB), { status: 200 }))
  await act(async () => endSessionTransition(first))
  await settleSession()
  expect(container.textContent).toContain("Tenant content")
})

it("coalesces overlapping focus and visibility checks without remounting the verified workspace", async () => {
  const mounted = vi.fn()
  function Workspace() {
    useEffect(() => { mounted() }, [])
    return <p>Tenant content</p>
  }
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  await act(async () => root.render(<AppLayout><Workspace /></AppLayout>))
  await settleSession()
  let finish!: (response: Response) => void
  vi.mocked(fetch).mockImplementation(() => new Promise<Response>((resolve) => { finish = resolve }))
  await act(async () => {
    window.dispatchEvent(new Event("focus"))
    document.dispatchEvent(new Event("visibilitychange"))
  })
  expect(vi.mocked(fetch)).toHaveBeenCalledTimes(2)
  // An ordinary focus check keeps the previously verified workspace usable.
  expect(container.textContent).toContain("Tenant content")
  expect(container.querySelector("[hidden][inert]")).toBeNull()
  await act(async () => finish(new Response(JSON.stringify(actorA), { status: 200 })))
  await settleSession()
  expect(container.querySelector("[hidden]")).toBeNull()
  expect(mounted).toHaveBeenCalledTimes(1)
})

it("never coalesces a session invalidation into an older in-flight focus check", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  let finishOld!: (response: Response) => void
  vi.mocked(fetch).mockReturnValueOnce(new Promise<Response>((resolve) => { finishOld = resolve }))
  await act(async () => window.dispatchEvent(new Event("focus")))
  let finishNew!: (response: Response) => void
  vi.mocked(fetch).mockReturnValueOnce(new Promise<Response>((resolve) => { finishNew = resolve }))
  await act(async () => notifySessionChange())
  expect(container.textContent).not.toContain("Tenant content")
  await act(async () => finishOld(new Response(JSON.stringify(actorA), { status: 200 })))
  expect(container.textContent).not.toContain("Tenant content")
  await act(async () => finishNew(new Response(JSON.stringify(actorB), { status: 200 })))
  await settleSession()
  expect(container.textContent).toContain("Tenant content")
  expect(vi.mocked(fetch)).toHaveBeenCalledTimes(3)
})

it("discards preserved workspace when focus revalidation fails", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  vi.mocked(fetch).mockResolvedValueOnce(new Response("", { status: 401 }))
  await act(async () => window.dispatchEvent(new Event("focus")))
  await settleSession()
  expect(container.textContent).not.toContain("Tenant content")
  expect(replace).toHaveBeenCalledWith("/login")
})

it("retires visible content as soon as a delayed focus check reports 401", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  let finish!: (response: Response) => void
  vi.mocked(fetch).mockReturnValueOnce(new Promise<Response>((resolve) => { finish = resolve }))
  await act(async () => window.dispatchEvent(new Event("focus")))
  expect(container.textContent).toContain("Tenant content")
  await act(async () => finish(new Response("", { status: 401 })))
  expect(container.textContent).not.toContain("Tenant content")
  expect(clear).toHaveBeenCalled()
  expect(replace).toHaveBeenCalledWith("/login")
})

it("replaces the workspace when focus revalidation detects a different role", async () => {
  const mounted = vi.fn()
  function Workspace() {
    useEffect(() => { mounted() }, [])
    return <p>Tenant content</p>
  }
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  await act(async () => root.render(<AppLayout><Workspace /></AppLayout>))
  await settleSession()
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify({ ...actorA, role_id: "new-role" }), { status: 200 }))
  await act(async () => window.dispatchEvent(new Event("focus")))
  await settleSession()
  expect(mounted).toHaveBeenCalledTimes(2)
  expect(clear).toHaveBeenCalled()
})

it("does not revalidate the workspace for ordinary page navigation", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(new Response(JSON.stringify(actorA), { status: 200 }))
  await act(async () => root.render(<AppLayout><p>Dashboard</p></AppLayout>))
  await settleSession()
  currentPath = "/products"
  await act(async () => root.render(<AppLayout><p>Products</p></AppLayout>))
  await settleSession()
  expect(vi.mocked(fetch)).toHaveBeenCalledTimes(1)
  expect(container.textContent).toContain("Products")
})

it("bootstraps the dashboard once and uses fresh /me on focus", async () => {
  currentPath = "/dashboard"
  vi.mocked(fetch).mockResolvedValueOnce(Response.json({ actor: actorA, dashboard: { order_count: 1 } }))
  await act(async () => root.render(<AppLayout><p>Tenant content</p></AppLayout>))
  await settleSession()
  expect(container.textContent).toContain("Tenant content")
  expect(vi.mocked(fetch).mock.calls[0][0]).toMatch(/workspace\/bootstrap\?include_permissions=true$/)
  vi.mocked(fetch).mockResolvedValueOnce(Response.json(actorA))
  await act(async () => window.dispatchEvent(new Event("focus")))
  expect(vi.mocked(fetch).mock.calls[1][0]).toMatch(/\/me$/)
})


it("refreshes currency for the same actor without remounting", async () => {
  const mounted = vi.fn()

  function Workspace() {
    const formatMoney = useMoneyFormatter()
    useEffect(() => { mounted() }, [])
    return <p>{formatMoney(25000)}</p>
  }

  const fetchMock = vi.mocked(fetch)
  fetchMock.mockResolvedValueOnce(Response.json(actorA))

  await act(async () => root.render(<AppLayout><Workspace /></AppLayout>))
  await settleSession()

  expect(container.textContent).toContain("Rs. 25,000.00")

  fetchMock.mockResolvedValueOnce(
    Response.json({ ...actorA, currency: "USD" })
  )

  await act(async () => window.dispatchEvent(new Event("focus")))
  await settleSession()

  expect(container.textContent).toContain("$25,000.00")
  expect(container.textContent).not.toContain("Rs. 25,000.00")
  expect(mounted).toHaveBeenCalledTimes(1)
  expect(fetchMock).toHaveBeenCalledTimes(2)
})

it("does not retain the previous tenant currency after a session switch", async () => {
  function Workspace() {
    const formatMoney = useMoneyFormatter()
    return <p>{formatMoney(25000)}</p>
  }

  const fetchMock = vi.mocked(fetch)
  fetchMock.mockResolvedValueOnce(Response.json(actorA))
  fetchMock.mockResolvedValueOnce(Response.json(actorB))

  await act(async () => root.render(<AppLayout><Workspace /></AppLayout>))
  await settleSession()

  expect(container.textContent).toContain("Rs. 25,000.00")

  await act(async () => window.dispatchEvent(
    new StorageEvent("storage", { key: "smb-pos:session-change" })
  ))
  await settleSession()

  expect(container.textContent).toContain("$25,000.00")
  expect(container.textContent).not.toContain("Rs. 25,000.00")
  expect(clear).toHaveBeenCalled()
  expect(fetchMock).toHaveBeenCalledTimes(2)
})

it("retires cached data when the verified business timezone changes", async () => {
  const mounted = vi.fn()

  function Workspace() {
    const { timezone } = useWorkspaceIdentity()
    useEffect(() => { mounted() }, [])
    return <p>{timezone}</p>
  }

  const fetchMock = vi.mocked(fetch)
  fetchMock.mockResolvedValueOnce(Response.json(actorA))

  await act(async () => root.render(<AppLayout><Workspace /></AppLayout>))
  await settleSession()

  expect(container.textContent).toContain("Asia/Karachi")

  const clearBefore = clear.mock.calls.length

  fetchMock.mockResolvedValueOnce(
    Response.json({ ...actorA, timezone: "Europe/London" })
  )

  await act(async () => window.dispatchEvent(new Event("focus")))
  await settleSession()

  expect(container.textContent).toContain("Europe/London")
  expect(container.textContent).not.toContain("Asia/Karachi")
  expect(mounted).toHaveBeenCalledTimes(2)
  expect(clear.mock.calls.length).toBeGreaterThan(clearBefore)
  expect(fetchMock).toHaveBeenCalledTimes(2)
})

it("does not retain the previous business timezone after a tenant switch", async () => {
  function Workspace() {
    const { timezone } = useWorkspaceIdentity()
    return <p>{timezone}</p>
  }

  const fetchMock = vi.mocked(fetch)
  fetchMock.mockResolvedValueOnce(Response.json(actorA))
  fetchMock.mockResolvedValueOnce(Response.json(actorB))

  await act(async () => root.render(<AppLayout><Workspace /></AppLayout>))
  await settleSession()

  expect(container.textContent).toContain("Asia/Karachi")

  await act(async () => window.dispatchEvent(
    new StorageEvent("storage", { key: "smb-pos:session-change" })
  ))
  await settleSession()

  expect(container.textContent).toContain("America/New_York")
  expect(container.textContent).not.toContain("Asia/Karachi")
  expect(clear).toHaveBeenCalled()
})

it("rejects an invalid business timezone in the authenticated context", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(
    Response.json({ ...actorA, timezone: "Invalid/Zone" })
  )

  await act(async () => root.render(
    <AppLayout><p>Tenant content</p></AppLayout>
  ))
  await settleSession()

  expect(container.textContent).not.toContain("Tenant content")
  expect(replace).not.toHaveBeenCalled()
  expect(container.textContent).toContain("Retry session verification")
})

it("rejects a missing business timezone in the authenticated context", async () => {
  vi.mocked(fetch).mockResolvedValueOnce(
    Response.json({ ...actorA, timezone: null })
  )

  await act(async () => root.render(
    <AppLayout><p>Tenant content</p></AppLayout>
  ))
  await settleSession()

  expect(container.textContent).not.toContain("Tenant content")
  expect(replace).not.toHaveBeenCalled()
  expect(container.textContent).toContain("Retry session verification")
})
