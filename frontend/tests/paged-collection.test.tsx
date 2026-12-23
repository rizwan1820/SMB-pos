import { act, useEffect, useState } from "react"
import { createRoot } from "react-dom/client"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { usePagedCollection } from "@/components/ui/paged-collection"
import { validatePage } from "@/lib/pagination"

const request = vi.fn()
vi.mock("@/components/session-cache", () => ({ sessionFetch: (...args: unknown[]) => request(...args) }))
let host: HTMLDivElement
let root: ReturnType<typeof createRoot>
let client: QueryClient
let collection: ReturnType<typeof usePagedCollection<{ id: string }>>
function Harness() {
  const [page, setPage] = useState(0)
  const current = usePagedCollection<{ id: string }>({ path: "/orders", queryKey: ["orders"], page, setPage })

  useEffect(() => {
    collection = current
  }, [current])

  return <>{current.items.map(row => <span key={row.id}>{row.id}</span>)}{current.pager}</>
}
async function settle() { await act(async () => { await new Promise(resolve => setTimeout(resolve, 15)) }) }
async function mount() {
  await act(async () => root.render(<QueryClientProvider client={client}><Harness /></QueryClientProvider>))
  await settle()
}
function response(url: string, total = 51) {
  const params = new URL(url).searchParams
  const offset = Number(params.get("offset")), limit = Number(params.get("limit"))
  return { ok: true, json: async () => ({ items: offset < total ? [{ id: `row-${offset}` }] : [], total, limit, offset }) }
}
beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubEnv("NEXT_PUBLIC_API_URL", "http://synthetic.invalid")
  host = document.createElement("div"); document.body.append(host); root = createRoot(host)
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } })
  request.mockReset().mockImplementation(async url => response(url))
})
afterEach(async () => {
  await act(async () => root.unmount()); client.clear(); host.remove(); vi.unstubAllEnvs(); vi.unstubAllGlobals()
})
it("makes one initial request and one request per page, preserving totals", async () => {
  await mount()
  expect(request).toHaveBeenCalledTimes(1)
  await act(async () => host.querySelector<HTMLButtonElement>('[aria-label="Last page"]')!.click())
  await settle()
  expect(request).toHaveBeenCalledTimes(2)
  expect(host.textContent).toContain("row-50")
  expect(host.textContent).toContain("Page 3 of 3")
})
it("debounces search, resets pages and cancels a superseded request", async () => {
  await mount()
  let signal: AbortSignal | undefined
  request.mockImplementationOnce((_url, init) => { signal = init.signal; return new Promise(() => {}) })
  await act(async () => host.querySelector<HTMLButtonElement>('[aria-label="Next page"]')!.click())
  await act(async () => { collection.setSearch("alpha"); collection.setSearch("beta") })
  await act(async () => { await new Promise(resolve => setTimeout(resolve, 280)) }); await settle()
  expect(signal?.aborted).toBe(true)
  const url = new URL(request.mock.calls.at(-1)![0])
  expect(url.searchParams.get("search")).toBe("beta")
  expect(url.searchParams.get("offset")).toBe("0")
  expect(request).toHaveBeenCalledTimes(3)
})
it("recovers an emptied final page after collection invalidation", async () => {
  await mount()
  await act(async () => host.querySelector<HTMLButtonElement>('[aria-label="Last page"]')!.click()); await settle()
  request.mockImplementation(async url => response(url, 25))
  await act(async () => { await client.invalidateQueries({ queryKey: ["orders"] }) }); await settle(); await settle()
  expect(host.textContent).toContain("Page 1 of 1")
  expect(host.textContent).toContain("row-0")
})
it("does not display a late response from the previous page", async () => {
  let resolveOld!: (value: unknown) => void
  request.mockImplementationOnce(() => new Promise(resolve => { resolveOld = resolve }))
  await mount()
  await act(async () => collection.setSort("total_amount")); await settle()
  await act(async () => resolveOld({ ok: true, json: async () => ({ items: [{ id: "stale" }], total: 1, limit: 25, offset: 0 }) }))
  await settle()
  expect(host.textContent).not.toContain("stale")
})
it.each([null, [], { items: [], total: -1, limit: 25, offset: 0 },
  { items: [], total: 2, limit: 10, offset: 0 }, { items: Array(26).fill({}), total: 26, limit: 25, offset: 0 }])(
  "rejects malformed pagination metadata: %j", data => {
    expect(() => validatePage(data, 25, 0)).toThrow("Invalid pagination response")
  })
