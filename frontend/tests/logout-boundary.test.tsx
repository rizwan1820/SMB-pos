import { act } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, expect, it, vi } from "vitest"
import { LogoutBoundary, useLogout } from "../components/logout-boundary"
import { PENDING_LOGOUT_KEY, markLoginAttempt } from "../components/session-cache"

it.each([
  ["malformed JSON", () => new Response("not json", { status: 200 })],
  ["empty 200", () => new Response(null, { status: 200 })],
  ["empty 204", () => new Response(null, { status: 204 })],
  ["accepted 202", () => Response.json({ message: "Logged out successfully" }, { status: 202 })],
  ["null payload", () => Response.json(null)],
  ["missing message", () => Response.json({})],
  ["wrong message", () => Response.json({ message: "Pending" })],
  ["wrong message type", () => Response.json({ message: true })],
  ["array payload", () => Response.json([{ message: "Logged out successfully" }])],
  ["extra fields", () => Response.json({ message: "Logged out successfully", pending: true })],
] as const)("keeps quarantine for %s and permits a valid explicit retry", async (_label, response) => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("navigator", { locks: { request: async (_: string, work: () => Promise<void>) => work() } })
  const post = vi.fn().mockResolvedValueOnce(response())
    .mockResolvedValueOnce(Response.json({ message: "Logged out successfully" }))
  vi.stubGlobal("fetch", post)
  localStorage.setItem(PENDING_LOGOUT_KEY, "synthetic:initial")
  const node = document.createElement("div")
  const root = createRoot(node)
  try {
    await act(async () => root.render(<LogoutBoundary>Protected workspace</LogoutBoundary>))
    await act(async () => node.querySelector("button")!.click())
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBe("synthetic:initial")
    expect(node.textContent).toContain("could not be confirmed")
    expect(node.textContent).not.toContain("Protected workspace")
    expect(post).toHaveBeenCalledTimes(1)
    await act(async () => node.querySelector("button")!.click())
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBeNull()
    expect(post).toHaveBeenCalledTimes(2)
    expect(node.textContent).not.toContain("Protected workspace")
  } finally { await act(async () => root.unmount()) }
})

it.each(["generation", "intent"])("rejects a confirmation whose %s changes while reading its body", async change => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("navigator", { locks: { request: async (_: string, work: () => Promise<void>) => work() } })
  let finish!: (value: unknown) => void
  const response = Response.json({ message: "Logged out successfully" })
  const json = vi.spyOn(response, "json").mockImplementation(() => new Promise(resolve => { finish = resolve }))
  vi.stubGlobal("fetch", vi.fn().mockResolvedValue(response))
  localStorage.setItem(PENDING_LOGOUT_KEY, "synthetic:initial")
  const node = document.createElement("div")
  const root = createRoot(node)
  try {
    await act(async () => root.render(<LogoutBoundary>Protected workspace</LogoutBoundary>))
    await act(async () => node.querySelector("button")!.click())
    expect(json).toHaveBeenCalledOnce()
    await act(async () => {
      if (change === "generation") markLoginAttempt("new-login")
      else {
        localStorage.setItem(PENDING_LOGOUT_KEY, "replacement:initial")
        window.dispatchEvent(new StorageEvent("storage", { key: PENDING_LOGOUT_KEY }))
      }
      finish({ message: "Logged out successfully" })
    })
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBe(change === "generation" ? "synthetic:initial" : "replacement:initial")
    expect(node.textContent).not.toContain("Protected workspace")
    expect(node.querySelector("button")?.textContent).toContain("Retry sign-out")
  } finally { await act(async () => root.unmount()) }
})

afterEach(async () => {
  // The fallback intent is process-local. Deliver cleanup to a live subscriber
  // so one simulated browser session cannot leak its fallback into the next.
  const cleanup = createRoot(document.createElement("div"))
  await act(async () => cleanup.render(<LogoutBoundary>{null}</LogoutBoundary>))
  await act(async () => {
    localStorage.clear()
    window.dispatchEvent(new StorageEvent("storage", { key: PENDING_LOGOUT_KEY }))
  })
  await act(async () => cleanup.unmount())
  vi.unstubAllGlobals()
})

it("retires the workspace before the server responds and keeps retry separate from confirmed sign-out", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("navigator", { locks: { request: async (_: string, work: () => Promise<void>) => work() } })
  let complete!: (value: Response) => void
  const post = vi.fn(() => new Promise<Response>(resolve => { complete = resolve }))
  vi.stubGlobal("fetch", post)
  function Workspace() {
    const logout = useLogout()
    return <button onClick={() => logout("initial")}>Protected workspace</button>
  }
  const node = document.createElement("div")
  const root = createRoot(node)
  try {
    await act(async () => root.render(<LogoutBoundary><Workspace /></LogoutBoundary>))
    await act(async () => node.querySelector("button")!.click())
    expect(node.textContent).not.toContain("Protected workspace")
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBeTruthy()
    expect(post).toHaveBeenCalledTimes(1)
    await act(async () => complete(new Response("", { status: 503 })))
    expect(node.textContent).toContain("could not be confirmed")
    await act(async () => node.querySelector("button")!.click())
    await act(async () => complete(Response.json({ detail: "Missing authentication token" }, { status: 401 })))
    expect(node.textContent).not.toContain("Return to sign-in")
    expect(node.textContent).toContain("separate browser profile")
    expect(node.textContent).not.toContain("Protected workspace")
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBeTruthy()
  } finally {
    await act(async () => root.unmount())
  }
})

it("keeps quarantine after a delayed success for an obsolete cookie generation", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("navigator", { locks: { request: async (_: string, work: () => Promise<void>) => work() } })
  let complete!: (value: Response) => void
  vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>(resolve => { complete = resolve })))
  function Workspace() {
    const logout = useLogout()
    return <button onClick={() => logout("initial")}>Protected workspace</button>
  }
  const node = document.createElement("div")
  const root = createRoot(node)
  try {
    await act(async () => root.render(<LogoutBoundary><Workspace /></LogoutBoundary>))
    await act(async () => node.querySelector("button")!.click())
    const pending = localStorage.getItem(PENDING_LOGOUT_KEY)
    expect(pending).toBeTruthy()
    markLoginAttempt("new-login")
    await act(async () => complete(Response.json({ message: "Logged out successfully" })))
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBe(pending)
    expect(node.textContent).not.toContain("Protected workspace")
    await act(async () => node.querySelector("button")!.click())
    expect(fetch).toHaveBeenCalledTimes(1)
  } finally { await act(async () => root.unmount()) }
})

it("restores pending quarantine after remount and allows only explicit confirmed retry", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("navigator", { locks: { request: async (_: string, work: () => Promise<void>) => work() } })
  const post = vi.fn().mockRejectedValueOnce(new TypeError("offline"))
    .mockResolvedValueOnce(new Response("invalid body", { status: 401 }))
    .mockResolvedValueOnce(Response.json({ message: "Logged out successfully" }))
  vi.stubGlobal("fetch", post)
  localStorage.setItem(PENDING_LOGOUT_KEY, "synthetic:initial")
  const node = document.createElement("div")
  let root = createRoot(node)
  try {
    await act(async () => root.render(<LogoutBoundary>Protected workspace</LogoutBoundary>))
    expect(post).not.toHaveBeenCalled()
    await act(async () => node.querySelector("button")!.click())
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBe("synthetic:initial")
    await act(async () => root.unmount())
    root = createRoot(node)
    await act(async () => root.render(<LogoutBoundary>Protected workspace</LogoutBoundary>))
    expect(node.textContent).not.toContain("Protected workspace")
    await act(async () => node.querySelector("button")!.click())
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBe("synthetic:initial")
    expect(node.textContent).not.toContain("Return to sign-in")
    await act(async () => node.querySelector("button")!.click())
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBeNull()
    expect(post).toHaveBeenCalledTimes(3)
    expect(node.textContent).not.toContain("Protected workspace")
  } finally { await act(async () => root.unmount()) }
})

it("observes cross-tab quarantine and ignores a response belonging to a replaced intent", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  vi.stubGlobal("navigator", { locks: { request: async (_: string, work: () => Promise<void>) => work() } })
  let complete!: (value: Response) => void
  vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>(resolve => { complete = resolve })))
  const node = document.createElement("div")
  const root = createRoot(node)
  try {
    await act(async () => root.render(<LogoutBoundary>Protected workspace</LogoutBoundary>))
    await act(async () => {
      localStorage.setItem(PENDING_LOGOUT_KEY, "first:initial")
      window.dispatchEvent(new StorageEvent("storage", { key: PENDING_LOGOUT_KEY }))
    })
    expect(node.textContent).not.toContain("Protected workspace")
    await act(async () => node.querySelector("button")!.click())
    await act(async () => {
      localStorage.setItem(PENDING_LOGOUT_KEY, "second:initial")
      window.dispatchEvent(new StorageEvent("storage", { key: PENDING_LOGOUT_KEY }))
      complete(Response.json({ message: "Logged out successfully" }))
    })
    expect(localStorage.getItem(PENDING_LOGOUT_KEY)).toBe("second:initial")
    expect(node.textContent).not.toContain("Protected workspace")
  } finally { await act(async () => root.unmount()) }
})

it("does not post a queued logout after another login changes the cookie generation", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  let release!: () => Promise<void>
  vi.stubGlobal("navigator", { locks: { request: (_: string, work: () => Promise<void>) =>
    new Promise<void>(resolve => { release = async () => { await work(); resolve() } }) } })
  vi.stubGlobal("fetch", vi.fn())
  function Workspace() {
    const logout = useLogout()
    return <button onClick={() => logout("initial")}>Protected workspace</button>
  }
  const node = document.createElement("div")
  const root = createRoot(node)
  try {
    await act(async () => root.render(<LogoutBoundary><Workspace /></LogoutBoundary>))
    await act(async () => node.querySelector("button")!.click())
    markLoginAttempt("new-login")
    await act(async () => release())
    expect(fetch).not.toHaveBeenCalled()
    expect(node.textContent).toContain("previous sign-out could not be confirmed")
    expect(node.textContent).not.toContain("Protected workspace")
  } finally { await act(async () => root.unmount()) }
})
