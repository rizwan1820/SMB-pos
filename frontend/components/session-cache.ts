import type { QueryClient } from "@tanstack/react-query"

export type SessionActor = {
  id: string
  business_id: string
  role_id: string
}

const pendingReads = new Set<AbortController>()
export const PENDING_LOGOUT_KEY = "smb-pos:pending-logout"
const SESSION_CHANGE_KEY = "smb-pos:session-change"
const SESSION_TRANSITION_PREFIX = "smb-pos:session-transition:"
export const SESSION_CHANGE_EVENT = "smb-pos:session-change"
let sessionGeneration = 0

const retirementListeners = new Set<() => void>()

export function subscribeSessionRetirement(listener: () => void) {
  retirementListeners.add(listener)

  return () => {
    retirementListeners.delete(listener)
  }
}

function advanceSessionGeneration() {
  sessionGeneration++

  for (const listener of retirementListeners) {
    listener()
  }
}

function changedSession(): void {
  advanceSessionGeneration()
  abortPendingReads()
  if (typeof window !== "undefined") {
    window.dispatchEvent(new Event(SESSION_CHANGE_EVENT))
    try {
      window.localStorage.setItem(SESSION_CHANGE_KEY, String(Date.now()))
    } catch {
      // Storage may be disabled; same-tab retirement still applies.
    }
  }
}

export function notifySessionChange(): void {
  changedSession()
}

const COOKIE_GENERATION = "smb-pos:cookie-generation"
export function cookieGeneration(): string {
  return window.localStorage.getItem(COOKIE_GENERATION) || "initial"
}

export function markLoginAttempt(transition: string): void {
  window.localStorage.setItem(COOKIE_GENERATION, transition)
}

export async function withSessionCookieLock<T>(work: () => Promise<T>): Promise<T> {
  if (!navigator.locks) throw new Error("Session coordination requires HTTPS or localhost and a browser with Web Locks.")
  return navigator.locks.request("smb-pos:session-cookies", work)
}

export function beginSessionTransition(): string {
  const id = crypto.randomUUID()
  window.localStorage.setItem(`${SESSION_TRANSITION_PREFIX}${id}`, String(Date.now() + 5 * 60_000))
  changedSession()
  return id
}

export function endSessionTransition(id: string): void {
  window.localStorage.removeItem(`${SESSION_TRANSITION_PREFIX}${id}`)
  changedSession()
}

export function isSessionTransitionActive(): boolean {
  try {
    if (window.localStorage.getItem(PENDING_LOGOUT_KEY)) return true
    for (let index = 0; index < window.localStorage.length; index++) {
      const key = window.localStorage.key(index)
      if (!key?.startsWith(SESSION_TRANSITION_PREFIX)) continue
      const expiry = Number(window.localStorage.getItem(key))
      if (Number.isFinite(expiry) && expiry > Date.now()) return true
    }
    return false
  } catch {
    return false
  }
}

export function isSessionChangeStorageEvent(event: StorageEvent): boolean {
  return event.key === PENDING_LOGOUT_KEY || event.key === SESSION_CHANGE_KEY || Boolean(event.key?.startsWith(SESSION_TRANSITION_PREFIX))
}

export function currentSessionGeneration(): number {
  return sessionGeneration
}

export function assertCurrentSession(expectedGeneration: number): void {
  if (expectedGeneration !== sessionGeneration) {
    throw new DOMException("Session changed", "AbortError")
  }
}

function notifyInvalidSession(expectedGeneration: number): void {
  if (expectedGeneration === sessionGeneration) changedSession()
}

function guardResponse(response: Response, generation: number, controller: AbortController): Response {
  const bodyMethods = new Set(["json", "text", "blob", "arrayBuffer", "formData"])
  return new Proxy(response, {
    get(target, property) {
      if (typeof property === "string" && bodyMethods.has(property)) {
        return async () => {
          assertCurrentSession(generation)
          try {
            const value = await (target[property as keyof Response] as () => Promise<unknown>).call(target)
            assertCurrentSession(generation)
            return value
          } finally {
            pendingReads.delete(controller)
          }
        }
      }
      const value = Reflect.get(target, property, target)
      return typeof value === "function" ? value.bind(target) : value
    },
  })
}

export async function sessionFetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  const generation = sessionGeneration
  if ((init?.method ?? "GET").toUpperCase() !== "GET") {
    const response = await fetch(input, init)
    if (response.status === 401) notifyInvalidSession(generation)
    return response
  }
  const controller = new AbortController()
  pendingReads.add(controller)
  const abort = () => controller.abort()
  if (init?.signal) {
    if (init.signal.aborted) controller.abort()
    else init.signal.addEventListener("abort", abort, { once: true })
  }
  try {
    const response = await fetch(input, { ...init, signal: controller.signal })
    assertCurrentSession(generation)
    if (response.status === 401) notifyInvalidSession(generation)
    return guardResponse(response, generation, controller)
  } catch (error) {
    pendingReads.delete(controller)
    throw error
  } finally {
    init?.signal?.removeEventListener("abort", abort)
  }
}

export function abortPendingReads(): void {
  for (const controller of pendingReads) controller.abort()
  pendingReads.clear()
}

export function actorScope(actor: SessionActor): string {
  if (!actor.id || !actor.business_id || !actor.role_id) {
    throw new Error("Invalid session scope")
  }
  return `${actor.id}:${actor.business_id}:${actor.role_id}`
}

export async function retireCache(client: QueryClient): Promise<void> {
  advanceSessionGeneration()
  abortPendingReads()
  await client.cancelQueries()
  client.clear()
}
