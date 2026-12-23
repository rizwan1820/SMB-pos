import { act } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, expect, it, vi } from "vitest"
import AcceptInvitePage from "../app/accept-invite/page"

const replace = vi.fn()
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }))
vi.mock("next/link", () => ({ default: ({ children }: { children: React.ReactNode }) => <>{children}</> }))

afterEach(() => {
  window.history.replaceState(null, "", "/")
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

it("drops invite tokens from the URL and supports safe completion after reload", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  const invitationId = "11111111-1111-4111-8111-111111111111"
  window.history.replaceState(null, "", `/accept-invite?invite=${invitationId}#access_token=synthetic-access&refresh_token=synthetic-refresh&type=invite`)
  const container = document.createElement("div")
  document.body.append(container)
  const root = createRoot(container)
  try {
    await act(async () => root.render(<AcceptInvitePage />))
    expect(window.location.hash).toBe("")
    expect(window.location.search).toBe(`?invite=${invitationId}`)
    expect(container.textContent).toContain("Set password")
    await act(async () => root.unmount())
    const reloaded = createRoot(container)
    try {
      await act(async () => reloaded.render(<AcceptInvitePage />))
      expect(container.textContent).toContain("Verify password and finish")
      expect(window.location.hash).toBe("")
    } finally {
      await act(async () => reloaded.unmount())
    }
  } finally {
    container.remove()
  }
})
