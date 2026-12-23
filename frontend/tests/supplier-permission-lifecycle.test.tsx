import { useEffect } from "react"
import { act } from "react"
import { createRoot, type Root } from "react-dom/client"
import {
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query"
import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from "vitest"

import {
  useSupplierPermissions,
} from "@/app/(app)/suppliers/_lib/use-supplier-permissions"

import {
  notifySessionChange,
  retireCache,
} from "@/components/session-cache"

const state = vi.hoisted(() => ({
  actor: "actor-1",
  tenant: "tenant-1",
  role: "role-1",
  fetchPermissions: vi.fn(),
}))

vi.mock("@/components/workspace-identity", () => ({
  useWorkspaceIdentity: () => ({
    id: state.actor,
    business_id: state.tenant,
    role_id: state.role,
  }),
}))

vi.mock("@/app/(app)/suppliers/_lib/supplier-api", () => ({
  getSupplierPermissions: state.fetchPermissions,
}))

const grants = ["suppliers.read", "suppliers.create"]

let client: QueryClient
let host: HTMLDivElement
let root: Root
let latest: ReturnType<typeof useSupplierPermissions>

function Probe() {
  const permissions = useSupplierPermissions()

  useEffect(() => {
    latest = permissions
  }, [permissions])

  return null
}

function key() {
  return [
    "workspace-permissions",
    state.actor,
    state.tenant,
    state.role,
  ]
}

async function render(show = true) {
  await act(async () => {
    root.render(
      <QueryClientProvider client={client}>
        {show ? <Probe /> : null}
      </QueryClientProvider>,
    )
  })
}

async function waitFor(check: () => void) {
  await vi.waitFor(async () => {
    await act(async () => {
      await new Promise<void>(resolve => setTimeout(resolve, 10))
    })
    check()
  }, { interval: 0 })
}

async function ready() {
  state.fetchPermissions.mockResolvedValue(grants)
  await render()
  await waitFor(() => {
    expect(latest.mutationsReady).toBe(true)
  })
}

function deferred() {
  let resolve!: (value: string[]) => void
  const promise = new Promise<string[]>(done => {
    resolve = done
  })
  return { promise, resolve }
}

beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)

  state.actor = "actor-1"
  state.tenant = "tenant-1"
  state.role = "role-1"
  state.fetchPermissions.mockReset()

  client = new QueryClient({
    defaultOptions: {
      queries: { retry: false, gcTime: Infinity },
    },
  })

  host = document.createElement("div")
  document.body.appendChild(host)
  root = createRoot(host)
})

afterEach(async () => {
  await act(async () => root.unmount())
  await client.cancelQueries()
  client.clear()
  host.remove()
  vi.unstubAllGlobals()
})

describe("Real supplier permission query lifecycle", () => {
  it("denies access while initial verification is pending", async () => {
    const request = deferred()
    state.fetchPermissions.mockReturnValue(request.promise)

    await render()

    expect(latest.verified).toBe(false)
    expect(latest.canRead).toBe(false)
    expect(latest.mutationsReady).toBe(false)
    expect(latest.canDispatchMutation("suppliers.create")).toBe(false)

    await act(async () => request.resolve(grants))

    await waitFor(() => {
      expect(latest.verified).toBe(true)
      expect(latest.canRead).toBe(true)
      expect(latest.mutationsReady).toBe(true)
    })
  })

  it("reuses fresh permissions when the hook remounts", async () => {
    await ready()
    expect(state.fetchPermissions).toHaveBeenCalledTimes(1)

    await render(false)
    await render()

    expect(latest.canRead).toBe(true)
    expect(latest.mutationsReady).toBe(true)
    expect(state.fetchPermissions).toHaveBeenCalledTimes(1)
  })

  it("refreshes expired permissions on remount", async () => {
    await ready()
    await render(false)

    await act(async () => {
      client.setQueryData(key(), grants, {
        updatedAt: Date.now() - 31_000,
      })
    })

    await render()

    await waitFor(() => {
      expect(state.fetchPermissions).toHaveBeenCalledTimes(2)
      expect(latest.mutationsReady).toBe(true)
    })
  })

  it("preserves verified grants but blocks live mutations during refresh", async () => {
    await ready()

    const previousGuard = latest.canDispatchMutation
    const request = deferred()
    state.fetchPermissions.mockReturnValueOnce(request.promise)

    let refresh!: Promise<unknown>

    await act(async () => {
      refresh = latest.refetch()

      expect(previousGuard("suppliers.create")).toBe(false)
    })

    await waitFor(() => {
      expect(latest.canRead).toBe(true)
      expect(latest.verified).toBe(true)
      expect(latest.isRefreshing).toBe(true)
      expect(latest.mutationsReady).toBe(false)
    })

    await act(async () => {
      request.resolve(grants)
      await refresh
    })

    await waitFor(() => {
      expect(latest.mutationsReady).toBe(true)
      expect(previousGuard("suppliers.create")).toBe(true)
    })
  })

  it("rejects revoked permissions after successful refresh", async () => {
    await ready()
    const previousGuard = latest.canDispatchMutation

    state.fetchPermissions.mockResolvedValueOnce(["suppliers.read"])

    await act(async () => {
      await latest.refetch()
    })

    await waitFor(() => {
      expect(latest.canRead).toBe(true)
      expect(latest.canCreate).toBe(false)
      expect(previousGuard("suppliers.create")).toBe(false)
      expect(previousGuard("suppliers.read")).toBe(true)
    })
  })

  it("fails closed after permission verification failure", async () => {
    await ready()

    state.fetchPermissions.mockRejectedValueOnce(
      new Error("Synthetic verification failure"),
    )

    await act(async () => {
      await latest.refetch()
    })

    await waitFor(() => {
      expect(latest.isError).toBe(true)
      expect(latest.verified).toBe(false)
      expect(latest.canRead).toBe(false)
      expect(latest.mutationsReady).toBe(false)
      expect(latest.canDispatchMutation("suppliers.create")).toBe(false)
    })
  })

  it.each(["actor", "tenant", "role"] as const)(
    "does not reuse another %s permission cache",
    async field => {
      await ready()

      const request = deferred()
      state.fetchPermissions.mockReturnValueOnce(request.promise)
      state[field] = "different-" + field

      await render()

      expect(latest.canRead).toBe(false)
      expect(latest.mutationsReady).toBe(false)
      expect(latest.canDispatchMutation("suppliers.create")).toBe(false)

      await act(async () => request.resolve([]))

      await waitFor(() => {
        expect(latest.verified).toBe(true)
        expect(latest.canRead).toBe(false)
        expect(latest.canCreate).toBe(false)
      })
    },
  )

  it("rejects a previously captured guard after session retirement", async () => {
    await ready()

    const previousGuard = latest.canDispatchMutation

    expect(previousGuard("suppliers.create")).toBe(true)

    notifySessionChange()

    expect(previousGuard("suppliers.create")).toBe(false)
  })

  it("removes cached permissions during session cache retirement", async () => {
    await ready()

    const previousGuard = latest.canDispatchMutation
    const previousKey = key()

    await render(false)
    await retireCache(client)

    expect(client.getQueryState(previousKey)).toBeUndefined()
    expect(previousGuard("suppliers.create")).toBe(false)
  })
})
