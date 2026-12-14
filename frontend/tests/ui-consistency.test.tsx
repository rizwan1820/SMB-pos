import { act } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Feedback } from "@/components/ui/feedback"
import { LoadingState } from "@/components/ui/skeleton"

let host: HTMLDivElement
let root: ReturnType<typeof createRoot>

beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  host = document.createElement("div")
  document.body.append(host)
  root = createRoot(host)
})

afterEach(async () => {
  await act(async () => root.unmount())
  host.remove()
  vi.unstubAllGlobals()
})

it("disables pending actions and exposes their busy state", async () => {
  const onClick = vi.fn()

  await act(async () => {
    root.render(
      <Button loading loadingText="Saving..." onClick={onClick}>
        Save
      </Button>
    )
  })

  const button = host.querySelector("button")!

  expect(button.disabled).toBe(true)
  expect(button.getAttribute("aria-busy")).toBe("true")
  expect(button.textContent).toContain("Saving...")

  button.click()
  expect(onClick).not.toHaveBeenCalled()
})

it("associates native validation errors with the input", async () => {
  await act(async () => {
    root.render(<Input id="name" required />)
  })

  const input = host.querySelector("input")!

  await act(async () => {
    input.checkValidity()
  })

  expect(input.getAttribute("aria-invalid")).toBe("true")

  const errorId = input.getAttribute("aria-describedby")
  expect(errorId).toBeTruthy()
  expect(document.getElementById(errorId!)?.textContent).toBeTruthy()
})

it("distinguishes error feedback from successful feedback", async () => {
  await act(async () => {
    root.render(
      <>
        <Feedback>Request failed</Feedback>
        <Feedback variant="success">Record saved</Feedback>
      </>
    )
  })

  expect(host.querySelector('[role="alert"]')?.textContent)
    .toContain("Request failed")

  expect(host.querySelector('[role="status"]')?.textContent)
    .toContain("Record saved")
})

it("exposes one accessible loading status", async () => {
  await act(async () => {
    root.render(<LoadingState label="Loading products" />)
  })

  const statuses = host.querySelectorAll('[role="status"]')

  expect(statuses.length).toBe(1)
  expect(statuses[0].getAttribute("aria-label"))
    .toBe("Loading products")

  const skeletons = host.querySelectorAll('[data-slot="skeleton"]')

  expect(skeletons.length).toBeGreaterThan(0)
  skeletons.forEach(skeleton => {
    expect(skeleton.getAttribute("aria-hidden")).toBe("true")
  })
})
