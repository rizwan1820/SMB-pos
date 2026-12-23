import { act, StrictMode, useEffect } from "react"
import { createRoot, type Root } from "react-dom/client"
import { useQueryClient, type QueryClient } from "@tanstack/react-query"
import { beforeEach, afterEach, expect, it, vi } from "vitest"
import AppLayout from "../app/(app)/layout"
import { QueryProvider } from "../components/query-provider"
import { beginSessionTransition, currentSessionGeneration } from "../components/session-cache"
import { WorkspaceIdentity } from "../components/workspace-identity"
import { useSupplierPermissions } from "../app/(app)/suppliers/_lib/use-supplier-permissions"

const router = { replace: vi.fn() }
vi.mock("next/navigation", () => ({ useRouter: () => router, usePathname: () => "/suppliers" }))
vi.mock("../components/ui/app-sidebar", () => ({ AppSidebar: () => null }))
vi.mock("../components/ui/app-header", () => ({ AppHeader: () => null }))
const actorA = { id: "actor-a", business_id: "tenant-a", role_id: "role-a", currency: "PKR", timezone: "Asia/Karachi", name: "Synthetic A", is_platform_admin: false }
const actorB = { ...actorA, id: "actor-b", business_id: "tenant-b", role_id: "role-b" }
let actor = actorA
let root: Root, container: HTMLDivElement
const clients: QueryClient[] = []
function Workspace() {
  const client = useQueryClient()
  const permissions = useSupplierPermissions()
  useEffect(() => {
    clients.push(client)
    client.setQueryData(["suppliers", actor.business_id], "PRIVATE_TENANT_DATA")
  }, [client])
  return <p>{permissions.isLoading ? "Loading permissions" : permissions.canRead ? "Supplier allowed" : "Supplier denied"}</p>
}
async function settle() {
  for (let i = 0; i < 4; i++) await act(async () => { await new Promise(resolve => setTimeout(resolve, 15)) })
}
beforeEach(async () => {
  actor = actorA; clients.length = 0
  window.localStorage.clear()
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubEnv("NEXT_PUBLIC_API_URL", "http://localhost:8000")
  vi.stubGlobal("fetch", vi.fn(async (url: string | URL | Request) => new Response(JSON.stringify(
    String(url).endsWith("/me/permissions") ? { permissions: actor.id === actorA.id ? ["suppliers.read"] : [] } :
      String(url).includes("include_permissions=true") ? { ...actor, permissions: actor.id === actorA.id ? ["suppliers.read"] : [] } : actor,
  ))))
  container = document.createElement("div"); document.body.append(container); root = createRoot(container)
  await act(async () => root.render(<StrictMode><QueryProvider><AppLayout><Workspace /></AppLayout></QueryProvider></StrictMode>))
  await settle()
})
afterEach(async () => {
  await act(async () => root.unmount()); container.remove()
  for (const client of clients) client.clear()
  window.localStorage.clear(); vi.unstubAllGlobals(); vi.unstubAllEnvs(); vi.clearAllMocks()
})
it("StrictMode retains the actual workspace client and finishes permissions loading", () => {
  expect(container.textContent).toContain("Supplier allowed")
  expect(clients.at(-1)?.getQueryData(["workspace-permissions", actorA.id, actorA.business_id, actorA.role_id])).toEqual(["suppliers.read"])
})

it("uses verified initial permissions without a separate permission request", () => {
  expect(container.textContent).toContain("Supplier allowed")
  expect(vi.mocked(fetch).mock.calls.some(([url]) => String(url).endsWith("/me/permissions"))).toBe(false)
  expect(vi.mocked(fetch).mock.calls.some(([url]) => String(url).endsWith("/me?include_permissions=true"))).toBe(true)
})

it.each(["expired", "retired"])("does not treat a %s permission seed as fresh authority", async state => {
  vi.mocked(fetch).mockResolvedValue(new Response(JSON.stringify({ permissions: [] })))
  await act(async () => root.render(
    <WorkspaceIdentity.Provider value={actorA}>
      <QueryProvider initialPermissions={{
        actorId: actorA.id, businessId: actorA.business_id, roleId: actorA.role_id,
        permissions: ["suppliers.read"],
        generation: currentSessionGeneration() - (state === "retired" ? 1 : 0),
        verifiedAt: Date.now() - (state === "expired" ? 31_000 : 0),
      }}><Workspace /></QueryProvider>
    </WorkspaceIdentity.Provider>,
  ))
  await settle()
  expect(container.textContent).toContain("Supplier denied")
  expect(vi.mocked(fetch).mock.calls.some(([url]) => String(url).endsWith("/me/permissions"))).toBe(true)
})

it("falls back to permission verification when the initial payload has invalid permissions", async () => {
  vi.mocked(fetch).mockImplementation(async (url) => new Response(JSON.stringify(
    String(url).endsWith("/me/permissions") ? { permissions: [] } : { ...actorB, permissions: [123] },
  )))
  await act(async () => window.dispatchEvent(new StorageEvent("storage", { key: "smb-pos:session-change" })))
  await settle()
  expect(container.textContent).toContain("Supplier denied")
  expect(vi.mocked(fetch).mock.calls.some(([url]) => String(url).endsWith("/me/permissions"))).toBe(true)
})

it("cannot restore old permission seeds from a delayed cross-tab verification", async () => {
  let finish!: (response: Response) => void
  vi.mocked(fetch).mockImplementationOnce(() => new Promise(resolve => { finish = resolve }))
  await act(async () => window.dispatchEvent(new StorageEvent("storage", { key: "smb-pos:session-change" })))
  actor = actorB
  await act(async () => window.dispatchEvent(new StorageEvent("storage", { key: "smb-pos:session-change" })))
  await settle()
  expect(container.textContent).toContain("Supplier denied")
  await act(async () => finish(new Response(JSON.stringify({ ...actorA, permissions: ["suppliers.read"] }))))
  await settle()
  expect(container.textContent).toContain("Supplier denied")
  expect(clients.at(-1)?.getQueryData(["workspace-permissions", actorA.id, actorA.business_id, actorA.role_id])).toBeUndefined()
})

it("a verification outage clears actual workspace data and permissions until retry", async () => {
  const previous = clients.at(-1)!
  vi.mocked(fetch).mockResolvedValueOnce(new Response("{}", { status: 503 }))
  await act(async () => window.dispatchEvent(new Event("focus")))
  await settle()
  expect(container.textContent).toContain("temporarily unavailable")
  expect(container.textContent).not.toContain("Supplier allowed")
  expect(previous.getQueryCache().getAll()).toHaveLength(0)
  expect(router.replace).not.toHaveBeenCalled()
  await act(async () => container.querySelector("button")!.click())
  await settle()
  expect(container.textContent).toContain("Supplier allowed")
  expect(clients.at(-1)).not.toBe(previous)
})
it("logout transition retires the nested client, including delayed queries", async () => {
  const previous = clients.at(-1)!
  let finish!: (value: string) => void
  const pending = previous.fetchQuery({ queryKey: ["suppliers", "delayed"], queryFn: () => new Promise<string>(resolve => { finish = resolve }) }).catch(() => undefined)
  await act(async () => { beginSessionTransition() })
  expect(container.textContent).not.toContain("Supplier allowed")
  expect(previous.getQueryCache().getAll()).toHaveLength(0)
  await act(async () => { finish("PRIVATE_TENANT_DATA"); await pending })
  expect(previous.getQueryCache().getAll()).toHaveLength(0)
})
it("a cross-tab identity change cannot reuse tenant data or permissions", async () => {
  const previous = clients.at(-1)!
  actor = actorB
  await act(async () => window.dispatchEvent(new StorageEvent("storage", { key: "smb-pos:session-change" })))
  await settle()
  const current = clients.at(-1)!
  expect(current).not.toBe(previous)
  expect(previous.getQueryCache().getAll()).toHaveLength(0)
  expect(current.getQueryData(["suppliers", actorA.business_id])).toBeUndefined()
  expect(current.getQueryData(["workspace-permissions", actorA.id, actorA.business_id, actorA.role_id])).toBeUndefined()
  expect(container.textContent).toContain("Supplier denied")
  expect(container.textContent).not.toContain("Loading permissions")
})
