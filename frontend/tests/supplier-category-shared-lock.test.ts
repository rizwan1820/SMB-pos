import { beforeEach, describe, expect, it, vi } from "vitest"

vi.mock("@/components/session-cache", () => ({
  currentSessionGeneration: () => 1,
  subscribeSessionRetirement: vi.fn(),
}))

import {
  beginCategoryMutation,
  finishCategoryMutation,
  beginCategoryCreationAttempt,
  clearCategoryRecovery,
  synchronizeCategoryRecovery,
  getCategoryRecovery,
  setCategoryMutationRecovery,
} from "../app/(app)/suppliers/_lib/supplier-category-recovery"

import type { SupplierCategory } from "../app/(app)/suppliers/_lib/supplier-types"

const scope = "synthetic-workspace"

describe("Shared category mutation locking", () => {
  beforeEach(() => {
    clearCategoryRecovery()
    synchronizeCategoryRecovery(scope)
  })

  it("blocks simultaneous mutations", () => {
    const token = beginCategoryMutation(scope, 1)

    expect(token).not.toBeNull()
    expect(beginCategoryMutation(scope, 1)).toBeNull()
    expect(getCategoryRecovery(scope).busy).toBe(true)
  })

  it("blocks creation during another mutation", () => {
    beginCategoryMutation(scope, 1)

    expect(beginCategoryCreationAttempt({
      key: "synthetic-key",
      body: '{"name":"Electrical"}',
      generation: 1,
      scope,
      name: "Electrical",
    }, false)).toBe(false)
  })

  it("allows another mutation after release", () => {
    const token = beginCategoryMutation(scope, 1)!

    finishCategoryMutation(scope, 1, token)

    expect(getCategoryRecovery(scope).busy).toBe(false)
    expect(beginCategoryMutation(scope, 1)).not.toBeNull()
  })

  it("blocks writes during unresolved recovery", () => {
    const original = {
      id: "synthetic-category",
      name: "Electrical",
      status: "active",
      version: 1,
    } as SupplierCategory

    setCategoryMutationRecovery(scope, 1, {
      original,
      draftName: "Hardware",
      current: null,
    })

    expect(beginCategoryMutation(scope, 1)).toBeNull()
    expect(beginCategoryMutation(scope, 1, true)).not.toBeNull()
    expect(beginCategoryMutation(scope, 1, true)).toBeNull()
  })

  it("clears locks when recovery state is retired", () => {
    beginCategoryMutation(scope, 1)

    clearCategoryRecovery()
    synchronizeCategoryRecovery(scope)

    expect(getCategoryRecovery(scope).busy).toBe(false)
    expect(beginCategoryMutation(scope, 1)).not.toBeNull()
  })

  it("prevents an old token from releasing a newer lock", () => {
    const oldToken = beginCategoryMutation(scope, 1)!

    clearCategoryRecovery()
    synchronizeCategoryRecovery(scope)

    const newToken = beginCategoryMutation(scope, 1)!

    finishCategoryMutation(scope, 1, oldToken)

    expect(getCategoryRecovery(scope).busy).toBe(true)

    finishCategoryMutation(scope, 1, newToken)

    expect(getCategoryRecovery(scope).busy).toBe(false)
  })

  it("rejects incorrect workspace or generation", () => {
    expect(beginCategoryMutation("other-workspace", 1)).toBeNull()
    expect(beginCategoryMutation(scope, 2)).toBeNull()
  })
})
