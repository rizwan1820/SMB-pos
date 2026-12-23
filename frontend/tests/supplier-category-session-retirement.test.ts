import { beforeEach, describe, expect, it, vi } from "vitest"
import { QueryClient } from "@tanstack/react-query"

import {
  currentSessionGeneration,
  notifySessionChange,
  retireCache,
} from "@/components/session-cache"

import {
  type CategoryCreationAttempt,
  synchronizeCategoryRecovery,
  clearCategoryRecovery,
  subscribeCategoryRecovery,
  getCategoryRecovery,
  beginCategoryCreationAttempt,
  finishCategoryCreationAttempt,
} from "@/app/(app)/suppliers/_lib/supplier-category-recovery"

const scope = "actor-1:tenant-1:role-1"

function startAttempt(
  currentScope = scope,
): CategoryCreationAttempt {
  synchronizeCategoryRecovery(currentScope)

  const attempt: CategoryCreationAttempt = {
    key: crypto.randomUUID(),
    body: JSON.stringify({ name: "Electrical" }),
    name: "Electrical",
    generation: currentSessionGeneration(),
    scope: currentScope,
  }

  expect(beginCategoryCreationAttempt(attempt, false)).toBe(true)

  return attempt
}

beforeEach(() => {
  clearCategoryRecovery()
})

describe("Category recovery session isolation", () => {
  it("immediately clears recovery on session change", () => {
    const attempt = startAttempt()
    finishCategoryCreationAttempt(attempt, false)

    const listener = vi.fn()
    const unsubscribe = subscribeCategoryRecovery(listener)

    try {
      notifySessionChange()

      expect(listener).toHaveBeenCalledTimes(1)
      expect(getCategoryRecovery(scope).attempt).toBeNull()
      expect(getCategoryRecovery(scope).busy).toBe(false)
    } finally {
      unsubscribe()
    }
  })

  it("clears pending recovery on cache retirement", async () => {
    startAttempt()

    const client = new QueryClient()
    const listener = vi.fn()
    const unsubscribe = subscribeCategoryRecovery(listener)

    try {
      await retireCache(client)

      expect(listener).toHaveBeenCalledTimes(1)
      expect(getCategoryRecovery(scope).attempt).toBeNull()
      expect(getCategoryRecovery(scope).busy).toBe(false)
    } finally {
      unsubscribe()
      client.clear()
    }
  })

  it("rejects retired attempts and late responses", () => {
    const previous = startAttempt()

    notifySessionChange()

    const current = startAttempt()

    expect(beginCategoryCreationAttempt(previous, true)).toBe(false)

    finishCategoryCreationAttempt(previous, true)
    finishCategoryCreationAttempt(previous, false)

    expect(getCategoryRecovery(scope).attempt).toBe(current)
    expect(getCategoryRecovery(scope).busy).toBe(true)
  })

  it.each([
    "actor-2:tenant-1:role-1",
    "actor-1:tenant-2:role-1",
    "actor-1:tenant-1:role-2",
  ])("isolates recovery from another identity: %s", otherScope => {
    const previous = startAttempt()

    expect(getCategoryRecovery(otherScope).attempt).toBeNull()

    const current = startAttempt(otherScope)

    finishCategoryCreationAttempt(previous, false)

    expect(getCategoryRecovery(otherScope).attempt).toBe(current)
    expect(getCategoryRecovery(scope).attempt).toBeNull()
    expect(beginCategoryCreationAttempt(previous, true)).toBe(false)
  })
})
