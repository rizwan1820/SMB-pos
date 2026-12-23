import {
  clearCategoryRecovery,
} from "@/app/(app)/suppliers/_lib/supplier-category-recovery"

import { act, useLayoutEffect } from "react"
import { createRoot, type Root } from "react-dom/client"
import { QueryClient, QueryClientProvider } from "@tanstack/react-query"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"

import {
  useSupplierCategoryMutations,
} from "../app/(app)/suppliers/_lib/use-supplier-category-mutations"

import {
  createSupplierCategory,
  updateSupplierCategory,
  archiveSupplierCategory,
  SupplierRequestError,
  getSupplierCategoryProfile,
} from "../app/(app)/suppliers/_lib/supplier-api"

import type {
  SupplierCategory,
} from "../app/(app)/suppliers/_lib/supplier-types"

const session = vi.hoisted(() => ({ generation: 0 }))

vi.mock("@/components/workspace-identity", () => ({
  useWorkspaceIdentity: () => ({
    id: "actor",
    business_id: "tenant",
    role_id: "role",
  }),
}))

vi.mock("@/components/session-cache", () => ({
  subscribeSessionRetirement: () => () => undefined,
  currentSessionGeneration: () => session.generation,
  assertCurrentSession: (expected: number) => {
    if (expected !== session.generation) {
      throw new DOMException("Session changed", "AbortError")
    }
  },
}))

vi.mock("../app/(app)/suppliers/_lib/supplier-api", async (importOriginal) => {
  const actual = await importOriginal<
    typeof import("../app/(app)/suppliers/_lib/supplier-api")
  >()

  return {
    ...actual,
    createSupplierCategory: vi.fn(),
    updateSupplierCategory: vi.fn(),
    archiveSupplierCategory: vi.fn(),
    getSupplierCategoryProfile: vi.fn(),
  }
})

const create = vi.mocked(createSupplierCategory)
const update = vi.mocked(updateSupplierCategory)
const archive = vi.mocked(archiveSupplierCategory)

const category: SupplierCategory = {
  id: "category-1",
  name: "Electrical",
  status: "active",
  version: 4,
  created_at: "2026-12-17T00:00:00Z",
  updated_at: "2026-12-17T00:00:00Z",
}

function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((done) => {
    resolve = done
  })
  return { promise, resolve }
}

let root: Root
let container: HTMLDivElement
let client: QueryClient
let hook: ReturnType<typeof useSupplierCategoryMutations>

function Harness({ allowed }: { allowed: boolean }) {
  const value = useSupplierCategoryMutations(allowed)

  useLayoutEffect(() => {
    hook = value
  })

  return null
}

async function render(allowed = true) {
  await act(async () => {
    root.render(
      <QueryClientProvider client={client}>
        <Harness allowed={allowed} />
      </QueryClientProvider>,
    )
  })
}

beforeEach(async () => {
  clearCategoryRecovery()
  vi.resetAllMocks()
  session.generation = 0

  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)

  container = document.createElement("div")
  document.body.appendChild(container)
  root = createRoot(container)

  client = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
      mutations: { retry: false },
    },
  })

  await render()
})

afterEach(async () => {
  await act(async () => root.unmount())
  client.clear()
  container.remove()
  vi.unstubAllGlobals()
})

describe("Supplier category mutation recovery", () => {
  it("blocks all mutations without permission", async () => {
    await render(false)

    await act(async () => {
      expect(await hook.create("Electrical")).toBeNull()
      expect(await hook.update(category, "Sanitary")).toBeNull()
      expect(await hook.archive(category)).toBeNull()
    })

    expect(create).not.toHaveBeenCalled()
    expect(update).not.toHaveBeenCalled()
    expect(archive).not.toHaveBeenCalled()
  })

  it("prevents simultaneous duplicate submissions", async () => {
    const pending = deferred<SupplierCategory>()
    create.mockReturnValueOnce(pending.promise)

    let first!: Promise<SupplierCategory | null>

    await act(async () => {
      first = hook.create("Electrical")
      expect(await hook.create("Electrical")).toBeNull()
    })

    expect(create).toHaveBeenCalledTimes(1)
    expect(hook.busy).toBe(true)

    await act(async () => {
      pending.resolve(category)
      expect(await first).toEqual(category)
    })

    expect(hook.busy).toBe(false)
    expect(hook.unresolvedName).toBeNull()
  })

  it("reuses the original key and payload after a network failure", async () => {
    create.mockRejectedValueOnce(new Error("Network failure"))

    await act(async () => {
      expect(await hook.create("Electrical")).toBeNull()
    })

    expect(hook.unresolvedName).toBe("Electrical")

    create.mockResolvedValueOnce(category)

    await act(async () => {
      expect(await hook.create(" Electrical ")).toEqual(category)
    })

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
    expect(hook.unresolvedName).toBeNull()
  })

  it("blocks changed payloads and other mutations while creation is unresolved", async () => {
    create.mockRejectedValueOnce(new Error("Network failure"))

    await act(async () => {
      await hook.create("Electrical")
    })

    await act(async () => {
      expect(await hook.create("Sanitary")).toBeNull()
      expect(await hook.update(category, "Sanitary")).toBeNull()
      expect(await hook.archive(category)).toBeNull()
    })

    expect(create).toHaveBeenCalledTimes(1)
    expect(update).not.toHaveBeenCalled()
    expect(archive).not.toHaveBeenCalled()
    expect(hook.unresolvedName).toBe("Electrical")
  })

  it("releases a confirmed duplicate attempt and permits a new name", async () => {
    create.mockRejectedValueOnce(
      new SupplierRequestError(
        409,
        "Duplicate category",
        "duplicate_category_name",
      ),
    )

    await act(async () => {
      await hook.create("Electrical")
    })

    expect(hook.unresolvedName).toBeNull()
    expect(hook.error).toBe("Duplicate category")

    create.mockResolvedValueOnce({
      ...category,
      name: "Sanitary",
    })

    await act(async () => {
      await hook.create("Sanitary")
    })

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0][1]).not.toBe(create.mock.calls[1][1])
  })

  it("preserves unresolved attempts after generic conflicts", async () => {
    create.mockRejectedValueOnce(
      new SupplierRequestError(409, "Request conflict"),
    )

    await act(async () => {
      await hook.create("Electrical")
    })

    expect(hook.unresolvedName).toBe("Electrical")
    expect(hook.error).toContain("Retry the original request")

    create.mockResolvedValueOnce(category)

    await act(async () => {
      await hook.create("Electrical")
    })

    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
  })

  it("blocks repeat updates after a version conflict", async () => {
    update.mockRejectedValueOnce(
      new SupplierRequestError(409, "Version conflict"),
    )

    await act(async () => {
      await hook.update(category, "Sanitary")
    })

    expect(hook.conflict).toBe(true)

    await act(async () => {
      expect(await hook.update(category, "Sanitary")).toBeNull()
      expect(await hook.archive(category)).toBeNull()
    })

    expect(update).toHaveBeenCalledTimes(1)
    expect(archive).not.toHaveBeenCalled()
  })

  it("invalidates category queries after successful creation", async () => {
    const invalidate = vi.spyOn(client, "invalidateQueries")
    create.mockResolvedValueOnce(category)

    await act(async () => {
      await hook.create("Electrical")
    })

    expect(invalidate).toHaveBeenCalledWith({
      queryKey: ["supplier-categories"],
    }, { throwOnError: true })
  })

  it("suppresses pending results after permission revocation", async () => {
    const pending = deferred<SupplierCategory>()
    create.mockReturnValueOnce(pending.promise)

    let result!: Promise<SupplierCategory | null>

    await act(async () => {
      result = hook.create("Electrical")
    })

    await render(false)

    await act(async () => {
      pending.resolve(category)
      expect(await result).toBeNull()
    })

    expect(hook.busy).toBe(false)
  })

  it("suppresses old results even when permission is restored", async () => {
    const pending = deferred<SupplierCategory>()
    update.mockReturnValueOnce(pending.promise)

    let result!: Promise<SupplierCategory | null>

    await act(async () => {
      result = hook.update(category, "Sanitary")
    })

    await render(false)
    await render(true)

    await act(async () => {
      pending.resolve({ ...category, name: "Sanitary" })
      expect(await result).toBeNull()
    })
  })

  it("suppresses results belonging to a retired session", async () => {
    const pending = deferred<SupplierCategory>()
    create.mockReturnValueOnce(pending.promise)

    let result!: Promise<SupplierCategory | null>

    await act(async () => {
      result = hook.create("Electrical")
    })

    session.generation += 1

    await act(async () => {
      pending.resolve(category)
      expect(await result).toBeNull()
    })
  })

  it("never replays an unresolved request under a different session", async () => {
    create.mockRejectedValueOnce(new Error("Network failure"))

    await act(async () => {
      await hook.create("Electrical")
    })

    session.generation += 1

    await act(async () => {
      expect(await hook.create("Electrical")).toBeNull()
    })

    expect(create).toHaveBeenCalledTimes(1)
    expect(hook.error).toBeNull()
    expect(hook.unresolvedName).toBeNull()
    expect(hook.busy).toBe(false)

    await render()

    create.mockResolvedValueOnce(category)

    await act(async () => {
      expect(await hook.create("Electrical")).toEqual(category)
    })

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0][1]).not.toBe(
      create.mock.calls[1][1],
    )
    expect(hook.unresolvedName).toBeNull()
  })
})

describe("Shared category recovery across navigation", () => {
  async function remount() {
    await act(async () => root.unmount())
    root = createRoot(container)
    await render()
  }

  it("preserves the original request after navigation", async () => {
    create.mockRejectedValueOnce(new Error("Network failure"))

    await act(async () => {
      await hook.create("Electrical")
    })

    await remount()

    expect(hook.unresolvedName).toBe("Electrical")

    create.mockResolvedValueOnce(category)

    await act(async () => {
      expect(await hook.create("Electrical")).toEqual(category)
    })

    expect(create).toHaveBeenCalledTimes(2)
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
    expect(hook.unresolvedName).toBeNull()
  })

  it("blocks another creation while the original request is pending after navigation", async () => {
    const pending = deferred<SupplierCategory>()
    create.mockReturnValueOnce(pending.promise)

    let first!: Promise<SupplierCategory | null>

    await act(async () => {
      first = hook.create("Electrical")
    })

    await remount()

    expect(hook.busy).toBe(true)

    await act(async () => {
      expect(await hook.create("Sanitary")).toBeNull()
      expect(await hook.create("Electrical")).toBeNull()
    })

    expect(create).toHaveBeenCalledTimes(1)

    await act(async () => {
      pending.resolve(category)
      expect(await first).toBeNull()
    })

    expect(hook.busy).toBe(false)
    expect(hook.unresolvedName).toBeNull()
  })

  it("preserves recovery after a retry receives validation rejection", async () => {
    create.mockRejectedValueOnce(new Error("Network failure"))

    await act(async () => {
      await hook.create("Electrical")
    })

    create.mockRejectedValueOnce(
      new SupplierRequestError(422, "Invalid category"),
    )

    await act(async () => {
      await hook.create("Electrical")
    })

    expect(hook.unresolvedName).toBe("Electrical")
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])

    await act(async () => {
      expect(await hook.create("Sanitary")).toBeNull()
    })

    expect(create).toHaveBeenCalledTimes(2)
  })

  it("preserves recovery after a retry receives a duplicate response", async () => {
    create.mockRejectedValueOnce(new Error("Network failure"))

    await act(async () => {
      await hook.create("Electrical")
    })

    create.mockRejectedValueOnce(
      new SupplierRequestError(
        409,
        "Duplicate category",
        "duplicate_category_name",
      ),
    )

    await act(async () => {
      await hook.create("Electrical")
    })

    expect(hook.unresolvedName).toBe("Electrical")
    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
  })

  it("retains recovery after an invalid success response", async () => {
    create.mockResolvedValueOnce({
      ...category,
      id: "",
    })

    await act(async () => {
      expect(await hook.create("Electrical")).toBeNull()
    })

    expect(hook.unresolvedName).toBe("Electrical")
    expect(hook.busy).toBe(false)

    create.mockResolvedValueOnce(category)

    await act(async () => {
      expect(await hook.create("Electrical")).toEqual(category)
    })

    expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
    expect(hook.unresolvedName).toBeNull()
  })
})

describe("Cross-component category recovery", () => {
  it("shares pending creation across independent components", async () => {
    const pending = deferred<SupplierCategory>()
    create.mockReturnValueOnce(pending.promise)

    const secondContainer = document.createElement("div")
    document.body.appendChild(secondContainer)
    const secondRoot = createRoot(secondContainer)

    const firstHook = hook
    let secondHook!: ReturnType<typeof useSupplierCategoryMutations>

    function SecondHarness() {
      const value = useSupplierCategoryMutations(true)

      useLayoutEffect(() => {
        secondHook = value
      })

      return null
    }

    try {
      await act(async () => {
        secondRoot.render(
          <QueryClientProvider client={client}>
            <SecondHarness />
          </QueryClientProvider>,
        )
      })

      let first!: Promise<SupplierCategory | null>

      await act(async () => {
        first = firstHook.create("Electrical")
      })

      expect(secondHook.busy).toBe(true)
      expect(secondHook.unresolvedName).toBe("Electrical")

      await act(async () => {
        expect(await secondHook.create("Electrical")).toBeNull()
        expect(await secondHook.create("Sanitary")).toBeNull()
        expect(await secondHook.update(category, "Sanitary")).toBeNull()
        expect(await secondHook.archive(category)).toBeNull()
      })

      expect(create).toHaveBeenCalledTimes(1)
      expect(update).not.toHaveBeenCalled()
      expect(archive).not.toHaveBeenCalled()

      await act(async () => {
        pending.resolve(category)
        expect(await first).toEqual(category)
      })

      expect(secondHook.busy).toBe(false)
      expect(secondHook.unresolvedName).toBeNull()
    } finally {
      await act(async () => secondRoot.unmount())
      secondContainer.remove()
    }
  })

  it("allows another component to retry the original unresolved request", async () => {
    create.mockRejectedValueOnce(new Error("Network failure"))

    await act(async () => {
      await hook.create("Electrical")
    })

    const secondContainer = document.createElement("div")
    document.body.appendChild(secondContainer)
    const secondRoot = createRoot(secondContainer)

    let secondHook!: ReturnType<typeof useSupplierCategoryMutations>

    function SecondHarness() {
      const value = useSupplierCategoryMutations(true)

      useLayoutEffect(() => {
        secondHook = value
      })

      return null
    }

    try {
      await act(async () => {
        secondRoot.render(
          <QueryClientProvider client={client}>
            <SecondHarness />
          </QueryClientProvider>,
        )
      })

      expect(secondHook.unresolvedName).toBe("Electrical")

      create.mockResolvedValueOnce(category)

      await act(async () => {
        expect(await secondHook.create("Electrical")).toEqual(category)
      })

      expect(create).toHaveBeenCalledTimes(2)
      expect(create.mock.calls[0]).toEqual(create.mock.calls[1])
      expect(secondHook.unresolvedName).toBeNull()
      expect(hook.unresolvedName).toBeNull()
    } finally {
      await act(async () => secondRoot.unmount())
      secondContainer.remove()
    }
  })
})


describe("Uncertain category mutation recovery", () => {
  it("blocks all writes, verifies by GET only and requires explicit review", async () => {
    update.mockRejectedValueOnce(new TypeError("Network interrupted"))
    await act(async () => { expect(await hook.update(category, "Paint")).toBeNull() })
    expect(hook.uncertain?.original).toEqual(category)
    await act(async () => {
      expect(await hook.create("Other")).toBeNull()
      expect(await hook.update(category, "Paint")).toBeNull()
      expect(await hook.archive(category)).toBeNull()
      expect(hook.acknowledgeRecovery()).toBe(false)
    })
    expect(update).toHaveBeenCalledTimes(1)
    expect(create).not.toHaveBeenCalled()
    expect(archive).not.toHaveBeenCalled()
    vi.mocked(getSupplierCategoryProfile).mockRejectedValueOnce(new Error("Offline"))
    await act(async () => { await hook.verifyCurrent() })
    expect(hook.error).toContain("Verification failed")
    expect(hook.uncertain).not.toBeNull()
    vi.mocked(getSupplierCategoryProfile).mockResolvedValueOnce({ ...category, name: "Paint", version: 5 })
    await act(async () => { await hook.verifyCurrent() })
    expect(hook.uncertain?.current?.version).toBe(5)
    expect(hook.error).toContain("earlier operation remains unconfirmed")
    expect(update).toHaveBeenCalledTimes(1)
    expect(getSupplierCategoryProfile).toHaveBeenCalledTimes(2)
    await act(async () => { expect(hook.acknowledgeRecovery()).toBe(true) })
    expect(hook.uncertain).toBeNull()
  })

  it("rejects wrong or regressed recovery snapshots", async () => {
    archive.mockRejectedValueOnce(new Error("Unconfirmed"))
    await act(async () => { await hook.archive(category) })
    for (const row of [{ ...category, id: "wrong" }, { ...category, version: 3 }, {}]) {
      vi.mocked(getSupplierCategoryProfile).mockResolvedValueOnce(row as SupplierCategory)
      await act(async () => { await hook.verifyCurrent() })
      expect(hook.uncertain?.current).toBeNull()
    }
    expect(archive).toHaveBeenCalledTimes(1)
  })

  it("ignores recovery arriving after session retirement", async () => {
    update.mockRejectedValueOnce(new Error("Unconfirmed"))
    await act(async () => { await hook.update(category, "Paint") })
    const pending = deferred<SupplierCategory>()
    vi.mocked(getSupplierCategoryProfile).mockReturnValueOnce(pending.promise)
    let result!: Promise<void>
    await act(async () => { result = hook.verifyCurrent() })
    session.generation++
    await act(async () => { pending.resolve(category); await result })
    expect(hook.uncertain?.current).not.toEqual(category)
  })

  it("does not turn confirmed writes into failed writes on refresh failure", async () => {
    update.mockResolvedValueOnce({ ...category, name: "Paint", version: 5 })
    vi.spyOn(client, "invalidateQueries").mockRejectedValueOnce(new Error("Refresh failed"))
    await act(async () => { expect(await hook.update(category, "Paint")).toMatchObject({ version: 5 }) })
    expect(hook.error).toContain("Operation confirmed")
    expect(hook.uncertain).toBeNull()
  })
})

describe("Shared category mutation concurrency", () => {
  let secondRoot: Root
  let secondContainer: HTMLDivElement
  let secondHook: ReturnType<typeof useSupplierCategoryMutations>

  function SecondHarness() {
    const value = useSupplierCategoryMutations(true)

    useLayoutEffect(() => {
      secondHook = value
    })

    return null
  }

  beforeEach(async () => {
    secondContainer = document.createElement("div")
    document.body.appendChild(secondContainer)
    secondRoot = createRoot(secondContainer)

    await act(async () => {
      secondRoot.render(
        <QueryClientProvider client={client}>
          <SecondHarness />
        </QueryClientProvider>,
      )
    })
  })

  afterEach(async () => {
    await act(async () => secondRoot.unmount())
    secondContainer.remove()
  })

  it("blocks competing writes during a pending update", async () => {
    const pending = deferred<SupplierCategory>()
    const updated = { ...category, name: "Paint", version: 5 }

    update.mockReturnValueOnce(pending.promise)

    let first!: Promise<SupplierCategory | null>

    await act(async () => {
      first = hook.update(category, "Paint")

      expect(await secondHook.create("Other")).toBeNull()
      expect(await secondHook.update(category, "Other")).toBeNull()
      expect(await secondHook.archive(category)).toBeNull()
    })

    expect(secondHook.busy).toBe(true)
    expect(update).toHaveBeenCalledTimes(1)
    expect(create).not.toHaveBeenCalled()
    expect(archive).not.toHaveBeenCalled()

    await act(async () => {
      pending.resolve(updated)
      expect(await first).toEqual(updated)
    })

    expect(secondHook.busy).toBe(false)

    create.mockResolvedValueOnce(category)

    await act(async () => {
      expect(await secondHook.create("Electrical")).toEqual(category)
    })

    expect(create).toHaveBeenCalledTimes(1)
  })

  it("blocks competing writes during a pending archive", async () => {
    const pending = deferred<SupplierCategory>()

    const archived: SupplierCategory = {
      ...category,
      status: "archived",
      version: 5,
    }

    archive.mockReturnValueOnce(pending.promise)

    let first!: Promise<SupplierCategory | null>

    await act(async () => {
      first = hook.archive(category)

      expect(await secondHook.create("Other")).toBeNull()
      expect(await secondHook.update(category, "Paint")).toBeNull()
      expect(await secondHook.archive(category)).toBeNull()
    })

    expect(secondHook.busy).toBe(true)
    expect(archive).toHaveBeenCalledTimes(1)
    expect(create).not.toHaveBeenCalled()
    expect(update).not.toHaveBeenCalled()

    await act(async () => {
      pending.resolve(archived)
      expect(await first).toEqual(archived)
    })

    expect(secondHook.busy).toBe(false)
  })

  it("serializes recovery verification and blocks premature acknowledgement", async () => {
    update.mockRejectedValueOnce(new Error("Network interrupted"))

    await act(async () => {
      expect(await hook.update(category, "Paint")).toBeNull()
    })

    expect(secondHook.uncertain).not.toBeNull()

    const verified = {
      ...category,
      name: "Paint",
      version: 5,
    }

    const read = vi.mocked(getSupplierCategoryProfile)

    read.mockResolvedValueOnce(verified)

    await act(async () => {
      await hook.verifyCurrent()
    })

    expect(secondHook.uncertain?.current).toEqual(verified)

    const pending = deferred<SupplierCategory>()
    read.mockReturnValueOnce(pending.promise)

    let first!: Promise<void>

    await act(async () => {
      first = hook.verifyCurrent()

      await secondHook.verifyCurrent()

      expect(secondHook.acknowledgeRecovery()).toBe(false)
      expect(await secondHook.create("Other")).toBeNull()
      expect(await secondHook.update(category, "Other")).toBeNull()
      expect(await secondHook.archive(category)).toBeNull()
    })

    expect(secondHook.busy).toBe(true)
    expect(read).toHaveBeenCalledTimes(2)
    expect(update).toHaveBeenCalledTimes(1)
    expect(create).not.toHaveBeenCalled()
    expect(archive).not.toHaveBeenCalled()

    await act(async () => {
      pending.resolve(verified)
      await first
    })

    expect(secondHook.busy).toBe(false)
    expect(secondHook.uncertain?.current).toEqual(verified)

    await act(async () => {
      expect(secondHook.acknowledgeRecovery()).toBe(true)
    })

    expect(hook.uncertain).toBeNull()
    expect(secondHook.uncertain).toBeNull()
  })
})
