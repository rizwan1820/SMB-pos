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
  vi.unstubAllGlobals()
  vi.clearAllMocks()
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
