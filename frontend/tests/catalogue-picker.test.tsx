import { act, useState } from "react"
import { createRoot } from "react-dom/client"
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest"
import { CataloguePicker } from "@/app/(app)/products/_components/catalogue-picker"
import { ProductForm } from "@/app/(app)/products/_components/product-form"
import { emptyProductForm } from "@/app/(app)/products/_lib/product-types"
import {
  createCatalogueAttribute,
  updateCatalogueAttribute,
  archiveCatalogueAttribute,
} from "@/app/(app)/products/_lib/product-api"

const item = {
  id: "brand-1",
  name: "Porta",
  status: "active",
}

const cache = vi.hoisted(() => ({
  invalidateQueries: vi.fn(),
}))

const pagination = vi.hoisted(() => ({
  hasNextPage: false,
  fetchNextPage: vi.fn(),
}))

vi.mock("@tanstack/react-query", () => ({
  useQueryClient: () => cache,
  useInfiniteQuery: () => ({
    data: {
      pages: [{
        items: [item],
        total: 1,
        limit: 25,
        offset: 0,
      }],
    },
    isFetching: false,
    isFetchingNextPage: false,
    isError: false,
    hasNextPage: pagination.hasNextPage,
    fetchNextPage: pagination.fetchNextPage,
  }),
  useQuery: () => ({
    data: {
      items: [item],
      total: 1,
      limit: 25,
      offset: 0,
    },
    isFetching: false,
    isError: false,
  }),
}))

vi.mock("@/app/(app)/products/_lib/product-api", () => ({
  getCataloguePage: vi.fn(),
  createCatalogueAttribute: vi.fn(),
  updateCatalogueAttribute: vi.fn(),
  archiveCatalogueAttribute: vi.fn(),
}))

let host: HTMLDivElement
let root: ReturnType<typeof createRoot>

beforeEach(() => {
  vi.clearAllMocks()
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true)
  host = document.createElement("div")
  document.body.append(host)
  root = createRoot(host)
})

afterEach(async () => {
  await act(async () => root.unmount())
  host.remove()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

function button(name: string) {
  const result = [...document.body.querySelectorAll("button")].find(
    element => element.getAttribute("aria-label") === name ||
      element.textContent?.trim() === name
  )
  if (!result) throw new Error(`Missing button: ${name}`)
  return result
}

async function click(name: string) {
  await act(async () => button(name).click())
}

async function input(label: string, value: string) {
  const element = host.querySelector<HTMLInputElement>(
    `input[aria-label="${label}"]`
  )
  if (!element) throw new Error(`Missing input: ${label}`)

  await act(async () => {
    Object.getOwnPropertyDescriptor(
      HTMLInputElement.prototype, "value"
    )!.set!.call(element, value)

    element.dispatchEvent(new Event("input", { bubbles: true }))
  })
}

async function setup(canCreate = true, canUpdate = true, initial = "") {
  const onChange = vi.fn()
  const onMutationBusy = vi.fn()

  function Harness() {
    const [value, setValue] = useState(initial)

    return (
      <CataloguePicker
        resource="brands"
        label="Brand"
        value={value}
        initialName={initial ? item.name : undefined}
        canCreate={canCreate}
        canUpdate={canUpdate}
        onChange={next => {
          onChange(next)
          setValue(next)
        }}
        onMutationBusy={onMutationBusy}
      />
    )
  }

  await act(async () => root.render(<Harness />))
  await click(initial ? item.name : "Select brand")

  return { onChange, onMutationBusy }
}

describe("Catalogue picker", () => {
  it("selects an existing attribute", async () => {
    const { onChange } = await setup()
    await click("Porta")
    expect(onChange).toHaveBeenCalledWith(item.id)
  })

  it("hides unauthorized mutation actions", async () => {
    await setup(false, false)

    expect(host.textContent).not.toContain("+ Add brand")
    expect(host.querySelector('[aria-label="Rename Porta"]')).toBeNull()
    expect(host.querySelector('[aria-label="Archive Porta"]')).toBeNull()
  })

  it("creates and selects an attribute", async () => {
    vi.mocked(createCatalogueAttribute).mockResolvedValue({
      id: "brand-2", name: "Master", status: "active",
    })

    const { onChange, onMutationBusy } = await setup()

    await click("+ Add brand")
    await input("New brand name", "Master")
    await click("Add")

    expect(createCatalogueAttribute).toHaveBeenCalledWith("brands", "Master")
    expect(onChange).toHaveBeenCalledWith("brand-2")
    expect(onMutationBusy.mock.calls).toEqual([[true], [false]])
  })

  it("preserves the name after rejected creation", async () => {
    vi.mocked(createCatalogueAttribute).mockRejectedValue(
      new Error("Name already exists")
    )

    const { onChange } = await setup()

    await click("+ Add brand")
    await input("New brand name", "Porta")
    await click("Add")

    expect(host.textContent).toContain("Name already exists")
    expect(host.querySelector<HTMLInputElement>(
      '[aria-label="New brand name"]'
    )?.value).toBe("Porta")

    expect(onChange).not.toHaveBeenCalled()
  })

  it("renames an existing attribute", async () => {
    vi.mocked(updateCatalogueAttribute).mockResolvedValue({
      ...item, name: "Porta Updated",
    })

    await setup()

    await click("Rename Porta")
    await input("Rename Porta", "Porta Updated")
    await click("Save name")

    expect(updateCatalogueAttribute).toHaveBeenCalledWith(
      "brands", item.id, "Porta Updated"
    )
  })

  it("archives only after confirmation", async () => {

    vi.mocked(archiveCatalogueAttribute).mockResolvedValue({
      ...item, status: "archived",
    })

    await setup()

    await click("Archive Porta")
    expect(archiveCatalogueAttribute).not.toHaveBeenCalled()

    expect(document.body.querySelector('[role="alertdialog"]')).not.toBeNull()
    await click("Cancel")
    expect(archiveCatalogueAttribute).not.toHaveBeenCalled()

    await click("Archive Porta")
    await click("Archive brand")

    expect(archiveCatalogueAttribute).toHaveBeenCalledWith(
      "brands", item.id
    )
  })

  it("preserves an existing association when archived", async () => {

    vi.mocked(archiveCatalogueAttribute).mockResolvedValue({
      ...item, status: "archived",
    })

    const { onChange } = await setup(true, true, item.id)

    await click("Archive Porta")
    await click("Archive brand")

    expect(onChange).not.toHaveBeenCalled()
    expect(host.textContent).toContain("Porta (archived)")
  })

  it("blocks product submission while catalogue creation is pending", async () => {
    let resolve!: (value: typeof item) => void

    vi.mocked(createCatalogueAttribute).mockImplementation(
      () => new Promise(done => { resolve = done })
    )

    const onSubmit = vi.fn()

    function Harness() {
      const [form, setForm] = useState({
        ...emptyProductForm,
        name: "Synthetic product",
      })

      return (
        <ProductForm
          categories={[]}
          editingProduct={null}
          form={form}
          formError={null}
          saving={false}
          canCreateAttributes
          canUpdateAttributes
          onFormChange={setForm}
          onClose={() => {}}
          onSubmit={onSubmit}
        />
      )
    }

    await act(async () => root.render(<Harness />))
    await click("Select brand")
    await click("+ Add brand")
    await input("New brand name", "Master")
    await click("Add")

    expect(button("Save").disabled).toBe(true)
    expect(button("Back").disabled).toBe(true)
    expect(host.querySelector<HTMLInputElement>("#name")?.disabled).toBe(true)

    const form = host.querySelector("form")!

    await act(async () => {
      form.dispatchEvent(new Event("submit", {
        bubbles: true, cancelable: true,
      }))
    })

    expect(onSubmit).not.toHaveBeenCalled()

    await act(async () => {
      resolve({ id: "brand-2", name: "Master", status: "active" })
    })

    expect(button("Save").disabled).toBe(false)
    expect(host.querySelector<HTMLInputElement>("#name")?.value)
      .toBe("Synthetic product")

    expect(host.querySelector("#picker-brands")?.textContent)
      .toContain("Master")

    await act(async () => {
      form.dispatchEvent(new Event("submit", {
        bubbles: true, cancelable: true,
      }))
    })

    expect(onSubmit).toHaveBeenCalledTimes(1)
  })
})


it("D6.2.3 progressive loading requests the next page", async () => {
  pagination.hasNextPage = true
  pagination.fetchNextPage.mockClear()

  try {
    await act(async () => {
      root.render(
        <CataloguePicker
          resource="brands"
          label="Brand"
          value=""
          onChange={vi.fn()}
          canCreate={false}
          canUpdate={false}
        />
      )
    })

    await click("Select brand")
    expect(document.body.textContent).toContain("Load more")
    expect(document.body.textContent).not.toContain("Page 1")

    await click("Load more")
    expect(pagination.fetchNextPage).toHaveBeenCalledTimes(1)
  } finally {
    pagination.hasNextPage = false
  }
})
