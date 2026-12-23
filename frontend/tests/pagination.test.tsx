import { act } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { CatalogPager } from "@/components/ui/catalog-pager"
import {
  getPageCount,
  getPageRange,
  clampPage,
} from "@/lib/pagination"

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

function button(label: string) {
  return host.querySelector<HTMLButtonElement>(
    `button[aria-label="${label}"]`
  )!
}

it("calculates total pages correctly", () => {
  expect(getPageCount(3000, 25)).toBe(120)
  expect(getPageCount(32, 25)).toBe(2)
  expect(getPageCount(0, 25)).toBe(1)
})

it("calculates first, middle and last record ranges", () => {
  expect(getPageRange(0, 57, 25)).toEqual({ start: 1, end: 25 })
  expect(getPageRange(1, 57, 25)).toEqual({ start: 26, end: 50 })
  expect(getPageRange(2, 57, 25)).toEqual({ start: 51, end: 57 })
})

it("handles empty and out-of-range pages", () => {
  expect(getPageRange(0, 0, 25)).toEqual({ start: 0, end: 0 })
  expect(getPageRange(5, 32, 25)).toEqual({ start: 0, end: 0 })
  expect(clampPage(5, 32, 25)).toBe(1)
  expect(clampPage(5, 0, 25)).toBe(0)
  expect(clampPage(-1, 32, 25)).toBe(0)
})

it("displays totals and disables backward navigation on the first page", async () => {
  await act(async () => {
    root.render(
      <CatalogPager page={0} total={57} pageSize={25}
        onPage={vi.fn()} onPageSize={vi.fn()} />
    )
  })

  expect(host.textContent).toContain("Showing 1-25 of 57 records")
  expect(host.textContent).toContain("Page 1 of 3")
  expect(button("First page").disabled).toBe(true)
  expect(button("Previous page").disabled).toBe(true)
  expect(button("Next page").disabled).toBe(false)
  expect(button("Last page").disabled).toBe(false)
})

it("navigates to the requested pages", async () => {
  const onPage = vi.fn()

  await act(async () => {
    root.render(
      <CatalogPager page={2} total={125} pageSize={25}
        onPage={onPage} onPageSize={vi.fn()} />
    )
  })

  await act(async () => {
    button("First page").click()
    button("Previous page").click()
    button("Next page").click()
    button("Last page").click()
  })

  expect(onPage.mock.calls).toEqual([[0], [1], [3], [4]])
})

it("disables forward navigation on the last page", async () => {
  await act(async () => {
    root.render(
      <CatalogPager page={2} total={57} pageSize={25}
        onPage={vi.fn()} onPageSize={vi.fn()} />
    )
  })

  expect(host.textContent).toContain("Showing 51-57 of 57 records")
  expect(button("Next page").disabled).toBe(true)
  expect(button("Last page").disabled).toBe(true)
})

it("exposes supported page sizes and reports changes", async () => {
  const onPageSize = vi.fn()

  await act(async () => {
    root.render(
      <CatalogPager page={0} total={125} pageSize={25}
        onPage={vi.fn()} onPageSize={onPageSize} />
    )
  })

  const select = host.querySelector("select")!

  expect(Array.from(select.options).map(o => o.value))
    .toEqual(["10", "25", "50", "100"])

  await act(async () => {
    select.value = "50"
    select.dispatchEvent(new Event("change", { bubbles: true }))
  })

  expect(onPageSize).toHaveBeenCalledWith(50)
})

it("disables all controls while loading", async () => {
  await act(async () => {
    root.render(
      <CatalogPager page={1} total={125} pageSize={25}
        loading onPage={vi.fn()} onPageSize={vi.fn()} />
    )
  })

  expect(host.querySelector("nav")?.getAttribute("aria-busy"))
    .toBe("true")

  expect(host.textContent).toContain("Loading records...")
  expect(host.querySelector("select")?.disabled).toBe(true)

  host.querySelectorAll("button").forEach(control => {
    expect(control.disabled).toBe(true)
  })
})

it("handles empty results", async () => {
  await act(async () => {
    root.render(
      <CatalogPager page={0} total={0} pageSize={25}
        onPage={vi.fn()} onPageSize={vi.fn()} />
    )
  })

  expect(host.textContent).toContain("No records")

  host.querySelectorAll("button").forEach(control => {
    expect(control.disabled).toBe(true)
  })
})

it("preserves the legacy pagination contract", async () => {
  const onPage = vi.fn()

  await act(async () => {
    root.render(
      <CatalogPager page={0} count={25} onPage={onPage} />
    )
  })

  const controls = host.querySelectorAll("button")

  expect(controls.length).toBe(2)
  expect(controls[0].disabled).toBe(true)
  expect(controls[1].disabled).toBe(false)

  await act(async () => controls[1].click())

  expect(onPage).toHaveBeenCalledWith(1)
})
