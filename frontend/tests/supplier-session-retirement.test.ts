import { beforeEach, describe, expect, it, vi } from "vitest"
import { QueryClient } from "@tanstack/react-query"

import {
  currentSessionGeneration,
  notifySessionChange,
  retireCache,
} from "@/components/session-cache"

import {
  type RegistrationAttempt,
  synchronizeRegistrationRecovery,
  clearRegistrationRecovery,
  subscribeRegistrationRecovery,
  getRegistrationRecovery,
  beginRegistrationAttempt,
  finishRegistrationAttempt,
} from "@/app/(app)/suppliers/_lib/supplier-registration-recovery"

const scope = "actor-1:tenant-1:role-1"

function startAttempt(): RegistrationAttempt {
  synchronizeRegistrationRecovery(scope)

  const attempt: RegistrationAttempt = {
    key: crypto.randomUUID(),
    body: JSON.stringify({ name: "Synthetic Supplier" }),
    generation: currentSessionGeneration(),
    scope,
    hasCategory: false,
  }

  expect(beginRegistrationAttempt(attempt, false)).toBe(true)

  return attempt
}

beforeEach(() => {
  clearRegistrationRecovery()
})

describe("Supplier session retirement", () => {
  it("clears unresolved registration on session change", () => {
    const attempt = startAttempt()
    finishRegistrationAttempt(attempt, false)

    expect(getRegistrationRecovery(scope).attempt).toBe(attempt)

    const listener = vi.fn()
    const unsubscribe = subscribeRegistrationRecovery(listener)

    try {
      notifySessionChange()

      expect(listener).toHaveBeenCalledTimes(1)
      expect(getRegistrationRecovery(scope).attempt).toBeNull()
      expect(getRegistrationRecovery(scope).busy).toBe(false)
    } finally {
      unsubscribe()
    }
  })

  it("clears pending registration during cache retirement", async () => {
    startAttempt()

    const client = new QueryClient()
    const listener = vi.fn()
    const unsubscribe = subscribeRegistrationRecovery(listener)

    try {
      await retireCache(client)

      expect(listener).toHaveBeenCalledTimes(1)
      expect(getRegistrationRecovery(scope).attempt).toBeNull()
      expect(getRegistrationRecovery(scope).busy).toBe(false)
    } finally {
      unsubscribe()
      client.clear()
    }
  })

  it("rejects replay of a retired registration", () => {
    const attempt = startAttempt()
    finishRegistrationAttempt(attempt, false)

    notifySessionChange()
    synchronizeRegistrationRecovery(scope)

    expect(beginRegistrationAttempt(attempt, true)).toBe(false)
    expect(getRegistrationRecovery(scope).attempt).toBeNull()
  })

  it("prevents a retired response from modifying a new attempt", () => {
    const previous = startAttempt()

    notifySessionChange()

    const current = startAttempt()

    finishRegistrationAttempt(previous, true)
    finishRegistrationAttempt(previous, false)

    expect(getRegistrationRecovery(scope).attempt).toBe(current)
    expect(getRegistrationRecovery(scope).busy).toBe(true)

    finishRegistrationAttempt(current, true)

    expect(getRegistrationRecovery(scope).attempt).toBeNull()
    expect(getRegistrationRecovery(scope).busy).toBe(false)
  })
})
