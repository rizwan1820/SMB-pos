import { act } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import LoginPage from "../app/login/page"
import { isSessionTransitionActive } from "../components/session-cache"

const push = vi.fn()
const client = { cancelQueries: vi.fn(async () => undefined), clear: vi.fn() }
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }))
vi.mock("@tanstack/react-query", () => ({ useQueryClient: () => client }))

beforeEach(() => {
  vi.stubGlobal("navigator", { locks: { request: async (_: string, work: () => Promise<void>) => work() } })
})

afterEach(() => {
  window.localStorage.clear()
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

it.each([
  [401, "Invalid email or password"],
  [403, "account is unavailable"],
  [429, "Too many sign-in attempts"],
  [503, "temporarily unavailable"],
  [500, "unexpected server error"],
  [400, "unexpected server error"],
])("shows a safe message for HTTP %s without leaking response text", async (status, message) => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("SENSITIVE_PROVIDER_SQL", { status })))
  const container = document.createElement("div")
  const root = createRoot(container)
  try {
    await act(async () => root.render(<LoginPage />))
    await act(async () => container.querySelector("form")!.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true })))
    expect(container.textContent).toContain(message)
    expect(container.textContent).not.toContain("SENSITIVE")
    expect(container.querySelector("button")!.disabled).toBe(false)
    expect(push).not.toHaveBeenCalled()
    expect(fetch).toHaveBeenCalledTimes(1)
    expect(isSessionTransitionActive()).toBe(false)
  } finally { await act(async () => root.unmount()) }
})

it.each([
  [new TypeError("SENSITIVE"), "Check your network"],
  [new DOMException("SENSITIVE", "TimeoutError"), "Sign-in timed out"],
  [new Error("SENSITIVE"), "Please try again later"],
])("recovers loading after %s and allows a manual retry", async (error, message) => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("fetch", vi.fn().mockRejectedValueOnce(error).mockResolvedValue(new Response("{}")))
  const container = document.createElement("div"); const root = createRoot(container)
  const submit = () => container.querySelector("form")!.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
  try {
    await act(async () => root.render(<LoginPage />))
    await act(async () => { submit() })
    expect(container.textContent).toContain(message)
    expect(container.querySelector("button")!.disabled).toBe(false)
    expect(fetch).toHaveBeenCalledTimes(1)
    await act(async () => { submit() })
    expect(fetch).toHaveBeenCalledTimes(2)
    expect(push).toHaveBeenCalledWith("/dashboard")
  } finally { await act(async () => root.unmount()) }
})

it("rejects simultaneous submissions before React updates loading", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  let complete!: (response: Response) => void
  vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise(resolve => { complete = resolve })))
  const container = document.createElement("div"); const root = createRoot(container)
  try {
    await act(async () => root.render(<LoginPage />))
    await act(async () => {
      const form = container.querySelector("form")!
      form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
      form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }))
    })
    expect(fetch).toHaveBeenCalledTimes(1)
    await act(async () => complete(new Response("{}")))
  } finally { await act(async () => root.unmount()) }
})

it("performs only login POST then leaves actor verification to the guarded layout", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ message: "Login successful" }), { status: 200 })))
  const container = document.createElement("div")
  document.body.append(container)
  const root = createRoot(container)
  try {
    await act(async () => root.render(<LoginPage />))
    await act(async () => container.querySelector("form")!.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true })))
    expect(fetch).toHaveBeenCalledTimes(1)
    expect(vi.mocked(fetch).mock.calls[0][1]?.method).toBe("POST")
    expect(push).toHaveBeenCalledWith("/dashboard")
    expect(isSessionTransitionActive()).toBe(false)
    expect(client.clear).toHaveBeenCalled()
  } finally {
    await act(async () => root.unmount())
    container.remove()
  }
})

it("does not navigate after failed login and releases the cross-tab transition", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("", { status: 401 })))
  const container = document.createElement("div")
  document.body.append(container)
  const root = createRoot(container)
  try {
    await act(async () => root.render(<LoginPage />))
    await act(async () => container.querySelector("form")!.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true })))
    expect(push).not.toHaveBeenCalled()
    expect(isSessionTransitionActive()).toBe(false)
    expect(container.textContent).toContain("Invalid email or password")
  } finally {
    await act(async () => root.unmount())
    container.remove()
  }
})
