import assert from "node:assert/strict"
import test from "node:test"
import { QueryClient } from "@tanstack/react-query"
import {
  actorScope,
  currentSessionGeneration,
  isSessionChangeStorageEvent,
  retireCache,
  sessionFetch,
} from "../components/session-cache.ts"

test("scope changes with user, business and role", () => {
  const first = actorScope({ id: "user-a", business_id: "tenant-a", role_id: "role-a" })
  assert.notEqual(first, actorScope({ id: "user-b", business_id: "tenant-a", role_id: "role-a" }))
  assert.notEqual(first, actorScope({ id: "user-a", business_id: "tenant-b", role_id: "role-a" }))
  assert.notEqual(first, actorScope({ id: "user-a", business_id: "tenant-a", role_id: "role-b" }))
  assert.throws(() => actorScope({ id: "", business_id: "tenant-a", role_id: "role-a" }))
})

test("session switch cancels pending query and removes prior tenant data", async () => {
  const oldClient = new QueryClient()
  const controller = new AbortController()
  let resolveLate
  const pending = new Promise((resolve) => { resolveLate = resolve })
  oldClient.setQueryData(["dashboard"], { tenant: "A" })
  const oldFetch = oldClient.fetchQuery({
    queryKey: ["products"],
    queryFn: ({ signal }) => {
      signal.addEventListener("abort", () => controller.abort())
      return pending
    },
  })
  await retireCache(oldClient)
  assert.equal(controller.signal.aborted, true)
  assert.equal(oldClient.getQueryData(["dashboard"]), undefined)
  resolveLate({ tenant: "A" })
  await oldFetch.catch(() => {})
  assert.equal(oldClient.getQueryData(["products"]), undefined)
  const newClient = new QueryClient()
  newClient.setQueryData(["dashboard"], { tenant: "B" })
  assert.deepEqual(newClient.getQueryData(["dashboard"]), { tenant: "B" })
})

test("session retirement aborts pending GET but leaves POST handling to its caller", async () => {
  const originalFetch = globalThis.fetch
  let getAborted = false
  let postAborted = false
  globalThis.fetch = (_input, init) => new Promise((_resolve, reject) => {
    init.signal?.addEventListener("abort", () => {
      if (init.method === "POST") postAborted = true
      else getAborted = true
      reject(new DOMException("Aborted", "AbortError"))
    })
  })
  try {
    const pendingGet = sessionFetch("https://example.invalid/read", { method: "GET" })
    const pendingPost = sessionFetch("https://example.invalid/write", { method: "POST" })
    await retireCache(new QueryClient())
    await assert.rejects(pendingGet, { name: "AbortError" })
    assert.equal(getAborted, true)
    assert.equal(postAborted, false)
    void pendingPost
  } finally {
    globalThis.fetch = originalFetch
  }
})

test("old response body cannot be consumed after session change", async () => {
  const originalFetch = globalThis.fetch
  globalThis.fetch = async () => new Response("synthetic old-tenant PDF")
  try {
    const response = await sessionFetch("https://example.invalid/invoice.pdf")
    await retireCache(new QueryClient())
    await assert.rejects(response.blob(), { name: "AbortError" })
  } finally {
    globalThis.fetch = originalFetch
  }
})

test("401 retires the current generation and storage signal is scoped", async () => {
  const originalFetch = globalThis.fetch
  globalThis.fetch = async () => new Response("expired", { status: 401 })
  try {
    const before = currentSessionGeneration()
    await sessionFetch("https://example.invalid/private")
    assert.ok(currentSessionGeneration() > before)
    assert.equal(isSessionChangeStorageEvent({ key: "smb-pos:session-change" }), true)
    assert.equal(isSessionChangeStorageEvent({ key: "unrelated" }), false)
  } finally {
    globalThis.fetch = originalFetch
  }
})
