import { Button } from "./button"

export function CatalogPager({ page, count, onPage }: { page: number; count: number; onPage: (page: number) => void }) {
  return <div className="flex items-center gap-2">
    <Button type="button" variant="outline" disabled={!page} onClick={() => onPage(page - 1)}>Previous</Button>
    <span>Page {page + 1}</span>
    <Button type="button" variant="outline" disabled={count < 25} onClick={() => onPage(page + 1)}>Next</Button>
  </div>
}
