import type { SupplierCategory } from "./supplier-types"
import {
  currentSessionGeneration,
  subscribeSessionRetirement,
} from "@/components/session-cache"

export type CategoryCreationAttempt = {
  key: string
  body: string
  generation: number
  scope: string
  name: string
}

export type CategoryMutationRecovery = {
  original: SupplierCategory
  draftName?: string
  current: SupplierCategory | null
}

type RecoveryState = {
  mutation: CategoryMutationRecovery | null
  attempt: CategoryCreationAttempt | null
  busy: boolean
}

const empty: RecoveryState = {
  mutation: null,
  attempt: null,
  busy: false,
}

let state: RecoveryState = empty
let activeScope: string | null = null
let generation = -1
let mutationToken: symbol | null = null

const listeners = new Set<() => void>()

export function beginCategoryMutation(
  scope: string,
  expectedGeneration: number,
  recovery = false,
): symbol | null {
  if (
    activeScope !== scope ||
    generation !== expectedGeneration ||
    generation !== currentSessionGeneration() ||
    state.busy ||
    state.attempt ||
    mutationToken ||
    Boolean(state.mutation) !== recovery
  ) return null

  const token = Symbol("category-mutation")
  mutationToken = token

  publish({ ...state, busy: true })

  return token
}

export function finishCategoryMutation(
  scope: string,
  expectedGeneration: number,
  token: symbol,
) {
  if (
    activeScope !== scope ||
    generation !== expectedGeneration ||
    generation !== currentSessionGeneration() ||
    mutationToken !== token
  ) return

  mutationToken = null

  publish({ ...state, busy: false })
}

function publish(next: RecoveryState) {
  state = next
  listeners.forEach(listener => listener())
}

export function synchronizeCategoryRecovery(scope: string) {
  const current = currentSessionGeneration()

  if (generation !== current || activeScope !== scope) {
    generation = current
activeScope = scope
mutationToken = null
publish(empty)
  }
}

export function clearCategoryRecovery() {
  generation = -1
  activeScope = null
  mutationToken = null
  publish(empty)
}

export function subscribeCategoryRecovery(listener: () => void) {
  listeners.add(listener)

  return () => {
    listeners.delete(listener)
  }
}

export function getCategoryRecovery(scope: string): RecoveryState {
  if (
    activeScope !== scope ||
    generation !== currentSessionGeneration()
  ) {
    return empty
  }

  return state
}

export function getEmptyCategoryRecovery(): RecoveryState {
  return empty
}

export function beginCategoryCreationAttempt(
  attempt: CategoryCreationAttempt,
  retry: boolean,
): boolean {
  if (
    attempt.scope !== activeScope ||
    attempt.generation !== generation ||
    generation !== currentSessionGeneration() ||
    state.busy || state.mutation
  ) return false

  if (retry) {
    if (state.attempt !== attempt) return false
  } else if (state.attempt) {
    return false
  }

  publish({
    ...state,
    attempt,
    busy: true,
  })

  return true
}

export function finishCategoryCreationAttempt(
  attempt: CategoryCreationAttempt,
  resolved: boolean,
) {
  if (
    state.attempt !== attempt ||
    activeScope !== attempt.scope ||
    generation !== attempt.generation ||
    generation !== currentSessionGeneration()
  ) return

  publish({
    ...state,
    attempt: resolved ? null : attempt,
    busy: false,
  })
}

subscribeSessionRetirement(clearCategoryRecovery)


export function setCategoryMutationRecovery(scope: string, expectedGeneration: number, mutation: CategoryMutationRecovery | null) {
  if (activeScope !== scope || generation !== expectedGeneration || generation !== currentSessionGeneration()) return
  publish({ ...state, mutation })
}
