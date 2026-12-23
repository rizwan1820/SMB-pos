"use client"

import { useWorkspaceIdentity } from "@/components/workspace-identity"
import { Feedback } from "@/components/ui/feedback"
import { CatalogPager } from "@/components/ui/catalog-pager"
import { DEFAULT_PAGE_SIZE, clampPage, type PageSize, type SortOrder } from "@/lib/pagination"
import type { ProductSortField } from "@/app/(app)/products/_lib/product-api"

import { useQuery, useQueryClient } from "@tanstack/react-query"
import { FormEvent, useEffect, useMemo, useRef, useState } from "react"
import { PackagePlus } from "lucide-react"
import { useRouter } from "next/navigation"

import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { ProductFilters } from "@/app/(app)/products/_components/product-filters"
import { ProductFormDialog } from "@/app/(app)/products/_components/product-form-dialog"
import { ProductTable } from "@/app/(app)/products/_components/product-table"
import {
  archiveCategory,
  archiveProduct,
  createCategory,
  resolveCatalogueAttributes,
  getProductsPage,
  productToForm,
  updateCategory,
  updateProduct,
} from "@/app/(app)/products/_lib/product-api"
import { CataloguePicker } from "@/app/(app)/products/_components/catalogue-picker"
import { validateProductPricing } from "@/app/(app)/products/_lib/product-validation"
import { CategoryManager } from "@/app/(app)/products/_components/category-manager"
import {
  Category,
  emptyProductForm,
  Product,
  ProductFormState,
} from "@/app/(app)/products/_lib/product-types"

export default function ProductsPage() {
  const router = useRouter()
  const identity = useWorkspaceIdentity()
  const queryClient = useQueryClient()
  const [search, setSearch] = useState("")
  const [page, setPage] = useState(0)
  const [pageSize, setPageSize] = useState<PageSize>(DEFAULT_PAGE_SIZE)
  const [sortBy, setSortBy] = useState<ProductSortField>("name")
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc")

  function handleSort(field: ProductSortField) {
    setPage(0)
    setSortOrder(field === sortBy && sortOrder === "asc" ? "desc" : "asc")
    setSortBy(field)
  }

  function handlePageSize(size: PageSize) {
    setPage(0)
    setPageSize(size)
  }
  const [debouncedSearch, setDebouncedSearch] = useState("")
  const [categoryId, setCategoryId] = useState("all")
  const [status, setStatus] = useState("active")
  const [saving, setSaving] = useState(false)
  const editInFlight = useRef(false)
  const [archivingId, setArchivingId] = useState<string | null>(null)
  const [categorySavingId, setCategorySavingId] = useState<string | null>(null)
  const [categoryCreating, setCategoryCreating] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const [formError, setFormError] = useState<string | null>(null)
  const [formOpen, setFormOpen] = useState(false)
  const [editingProduct, setEditingProduct] = useState<Product | null>(null)
  const [form, setForm] = useState<ProductFormState>(emptyProductForm)

  useEffect(() => {
    if (search === debouncedSearch) return
    const handle = window.setTimeout(() => {
      setPage(0)
      setDebouncedSearch(search)
    }, 250)

    return () => window.clearTimeout(handle)
  }, [search, debouncedSearch])

  const productsQuery = useQuery({
    queryKey: ["products", "paginated", identity.id, identity.business_id, identity.role_id, { search: debouncedSearch, page, pageSize, sortBy, sortOrder, categoryId, status }],
    queryFn: ({ signal }) => getProductsPage({ search: debouncedSearch, page, pageSize, sortBy, sortOrder, categoryId, status }, signal),
  })
  const categoryIds = [...new Set(
    (productsQuery.data?.items ?? [])
      .map(product => product.category_id)
      .filter((id): id is string => Boolean(id))
  )].sort()

  const categoriesQuery = useQuery({
    queryKey: ["categories", "product-page", identity.id,
      identity.business_id, categoryIds],
    queryFn: ({ signal }) =>
      resolveCatalogueAttributes("categories", categoryIds, signal),
    enabled: categoryIds.length > 0,
  })


  const permissions = productsQuery.isSuccess && !productsQuery.isFetching ? productsQuery.data.permissions ?? [] : []
  const canCreate = permissions.includes("products.create")
  const canUpdate = permissions.includes("products.update")
  const products = productsQuery.data?.items ?? []
  const total = productsQuery.data?.total

  if (
    total !== undefined &&
    productsQuery.isSuccess &&
    !productsQuery.isFetching &&
    !productsQuery.isPlaceholderData
  ) {
    const validPage = clampPage(page, total, pageSize)
    if (validPage !== page) {
      setPage(validPage)
    }
  }
  const categories = useMemo(
    () => Array.isArray(categoriesQuery.data) ? categoriesQuery.data : [],
    [categoriesQuery.data]
  )

  const error =
    actionError ??
    (productsQuery.error instanceof Error ? productsQuery.error.message : null) ??
    (categoriesQuery.error instanceof Error
      ? categoriesQuery.error.message
      : null)
  const categoryNameById = useMemo(
    () => new Map(categories.map((category) => [category.id, category.name])),
    [categories]
  )

  async function invalidateProductData() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["products"] }),
      queryClient.invalidateQueries({ queryKey: ["pos", "products"] }),
      queryClient.invalidateQueries({ queryKey: ["inventory", "products"] }),
      queryClient.invalidateQueries({ queryKey: ["orders", "products"] }),
      queryClient.invalidateQueries({ queryKey: ["returns", "products"] }),
      queryClient.invalidateQueries({ queryKey: ["dashboard"] }),
      queryClient.invalidateQueries({ queryKey: ["reports"] }),
    ])
  }

  function openAddForm() {
    if (!canCreate) return
    router.push("/products/new")
  }

  function openEditForm(product: Product) {
    if (!canUpdate) return
    setEditingProduct(product)
    setForm(productToForm(product))
    setFormError(null)
    setFormOpen(true)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (editInFlight.current || !editingProduct || !canUpdate) {
      return
    }

    const invalid = validateProductPricing(form)
    if (invalid) {
      setFormError(invalid)
      return
    }

    editInFlight.current = true
    setSaving(true)
    setFormError(null)

    try {
      await updateProduct(editingProduct.id, form)

      setFormOpen(false)
      await invalidateProductData()
    } catch (err) {
      setFormError(
        err instanceof Error ? err.message : "Unable to save product."
      )
    } finally {
      editInFlight.current = false
      setSaving(false)
    }
  }

  async function handleArchiveProduct(product: Product) {
    if (!canUpdate) return
    if (archivingId) {
      return
    }

    setArchivingId(product.id)
    setActionError(null)

    try {
      await archiveProduct(product.id)
      await invalidateProductData()
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to archive product."
      )
    } finally {
      setArchivingId(null)
    }
  }

  async function handleCreateCategory(name: string) {
    if (!canCreate || categoryCreating || categorySavingId) return false
    setCategoryCreating(true)
    setActionError(null)

    try {
      await createCategory(name)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["categories"] }),
        queryClient.invalidateQueries({ queryKey: ["catalogue", "categories"] }),
        queryClient.invalidateQueries({ queryKey: ["products"] }),
      ])
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to create category."
      )
      return false
    } finally {
      setCategoryCreating(false)
    }
    return true
  }

  async function handleUpdateCategory(category: Category, name: string) {
    if (!canUpdate || categoryCreating || categorySavingId) return false
    setCategorySavingId(category.id)
    setActionError(null)

    try {
      await updateCategory(category.id, name)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["categories"] }),
        queryClient.invalidateQueries({ queryKey: ["catalogue", "categories"] }),
        queryClient.invalidateQueries({ queryKey: ["products"] }),
      ])
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to update category."
      )
      return false
    } finally {
      setCategorySavingId(null)
    }
    return true
  }

  async function handleArchiveCategory(category: Category) {
    if (!canUpdate || categoryCreating || categorySavingId) return false
    setCategorySavingId(category.id)
    setActionError(null)

    try {
      await archiveCategory(category.id)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["categories"] }),
        queryClient.invalidateQueries({ queryKey: ["catalogue", "categories"] }),
        queryClient.invalidateQueries({ queryKey: ["products"] }),
      ])
    } catch (err) {
      setActionError(
        err instanceof Error ? err.message : "Unable to archive category."
      )
      return false
    } finally {
      setCategorySavingId(null)
    }
    return true
  }

  return (
    <main className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">Products</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Manage catalog pricing, categories, and selling status.
          </p>
        </div>
        {canCreate && (<Button onClick={openAddForm}>
          <PackagePlus aria-hidden="true" />
          Add Product
        </Button>)}
      </div>

      <Card className="rounded-lg">
        <CardHeader className="border-b">
          <CardTitle>Catalog</CardTitle>
          <CardDescription>
            Filter products by name, SKU, category, or status.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <ProductFilters
            search={search}
            status={status}
            onSearchChange={setSearch}
            onStatusChange={(value) => { setPage(0); setStatus(value) }}
          />
          <CataloguePicker
            resource="categories"
            label="Filter by category"
            value={categoryId === "all" ? "" : categoryId}
            canCreate={false}
            canUpdate={false}
            onChange={value => {
              setPage(0)
              setCategoryId(value || "all")
            }}
          />

          {error ? (
            <Feedback>{error}</Feedback>
          ) : null}

          <ProductTable
            products={products}
            categoryNameById={categoryNameById}
            loading={productsQuery.isLoading}
            sortBy={sortBy}
            sortOrder={sortOrder}
            onSort={handleSort}
            archivingId={archivingId}
            canEdit={canUpdate}
            onEdit={openEditForm}
            onArchive={handleArchiveProduct}
          />
          {!productsQuery.isError && (
            <CatalogPager
              page={page}
              total={total ?? 0}
              pageSize={pageSize}
              loading={productsQuery.isFetching}
              onPage={setPage}
              onPageSize={handlePageSize}
            />
          )}
        </CardContent>
      </Card>

      <Card className="rounded-lg">
        <CardHeader className="border-b">
          <CardTitle>Categories</CardTitle>
          <CardDescription>
            Manage product category names and archive unused categories.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <CategoryManager
            canCreate={canCreate}
            canUpdate={canUpdate}
            savingId={categorySavingId}
            creating={categoryCreating}
            onCreate={handleCreateCategory}
            onUpdate={handleUpdateCategory}
            onArchive={handleArchiveCategory}
          />
        </CardContent>
      </Card>

      {formOpen && editingProduct && canUpdate ? (
        <ProductFormDialog
          canCreateAttributes={canCreate}
          canUpdateAttributes={canUpdate}
          categories={categories}
          editingProduct={editingProduct}
          form={form}
          formError={formError}
          saving={saving}
          onFormChange={setForm}
          onClose={() => {
            if (!editInFlight.current) setFormOpen(false)
          }}
          onSubmit={handleSubmit}
        />
      ) : null}
    </main>
  )
}
