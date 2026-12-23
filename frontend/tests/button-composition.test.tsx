import { readdirSync, readFileSync } from "node:fs"
import path from "node:path"
import { act } from "react"
import { createRoot } from "react-dom/client"
import { expect, it, vi } from "vitest"
import { Button, ButtonLink } from "../components/ui/button"

it("renders link-backed buttons as anchors without Base UI composition errors", async () => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  const errors = vi.spyOn(console, "error").mockImplementation(() => {})
  const container = document.createElement("div")
  document.body.append(container)
  const root = createRoot(container)
  try {
    await act(async () => root.render(<>
      <ButtonLink href="/settings/users">Users</ButtonLink>
      <Button disabled>Add User</Button>
    </>))
    expect(container.querySelector("a[href='/settings/users']")?.textContent).toBe("Users")
    expect(container.querySelector("button")?.hasAttribute("disabled")).toBe(true)
    expect(errors).not.toHaveBeenCalled()
  } finally {
    await act(async () => root.unmount())
    errors.mockRestore()
    vi.unstubAllGlobals()
    container.remove()
  }
})

it("keeps navigation links out of Base UI Button composition", () => {
  const files = (directory: string): string[] => readdirSync(directory, { withFileTypes: true })
    .flatMap((entry) => entry.isDirectory()
      ? files(path.join(directory, entry.name))
      : entry.name.endsWith(".tsx") ? [path.join(directory, entry.name)] : [])
  for (const file of ["../app", "../components"].flatMap((directory) => files(path.resolve(__dirname, directory)))) {
    const source = readFileSync(file, "utf8")
    expect(source, file).not.toMatch(/<Button\b[^>]*render=\{<Link\b/)
  }
})
