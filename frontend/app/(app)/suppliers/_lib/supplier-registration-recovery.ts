import {
  currentSessionGeneration,
  subscribeSessionRetirement,
} from "@/components/session-cache"

export type RegistrationAttempt = {
  key: string
  body: string
  generation: number
  scope: string
  hasCategory: boolean
}

type RecoveryState = {
  attempt: RegistrationAttempt | null
  busy: boolean
}

const empty: RecoveryState = {
  attempt: null,
  busy: false,
}

let state: RecoveryState = empty
let activeScope: string | null = null
let generation = -1

const listeners = new Set<() => void>()

function publish(next: RecoveryState) {
  state = next
  listeners.forEach(listener => listener())
}

export function synchronizeRegistrationRecovery(scope: string) {
  const current = currentSessionGeneration()

  if (generation !== current || activeScope !== scope) {
    generation = current
    activeScope = scope
    publish(empty)
  }
}

export function clearRegistrationRecovery() {
  generation = -1
  activeScope = null
  publish(empty)
}

export function subscribeRegistrationRecovery(listener: () => void) {
  listeners.add(listener)

  return () => {
    listeners.delete(listener)
  }
}

export function getRegistrationRecovery(scope: string): RecoveryState {
  if (
    activeScope !== scope ||
    generation !== currentSessionGeneration()
  ) {
    return empty
  }

  return state
}

export function getEmptyRegistrationRecovery(): RecoveryState {
  return empty
}

export function beginRegistrationAttempt(
  attempt: RegistrationAttempt,
  retry: boolean,
): boolean {
  if (
    attempt.scope !== activeScope ||
    attempt.generation !== generation ||
    generation !== currentSessionGeneration() ||
    state.busy
  ) return false

  if (retry) {
    if (state.attempt !== attempt) return false
  } else if (state.attempt) {
    return false
  }

  publish({
    attempt,
    busy: true,
  })

  return true
}

export function finishRegistrationAttempt(
  attempt: RegistrationAttempt,
  resolved: boolean,
) {
  if (
    state.attempt !== attempt ||
    activeScope !== attempt.scope ||
    generation !== attempt.generation ||
    generation !== currentSessionGeneration()
  ) return

  publish({
    attempt: resolved ? null : attempt,
    busy: false,
  })
}

subscribeSessionRetirement(clearRegistrationRecovery)
