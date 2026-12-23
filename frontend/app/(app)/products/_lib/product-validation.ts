import type {
  ProductFormState,
  OpeningStockDraft,
  OpeningStockPayload,
} from "./product-types"

export function validDecimal(
  value: string,
  integerDigits: number,
  decimalPlaces: number,
  positive = false,
): boolean {
  const text = value.trim()

  if (!/^\d+(\.\d+)?$/.test(text)) return false

  const [whole, fraction = ""] = text.split(".")
  const integer = whole.replace(/^0+/, "") || "0"

  if (integer.length > integerDigits) return false
  if (fraction.length > decimalPlaces) return false
  if (positive && !/[1-9]/.test(text)) return false

  return true
}

export function validateProductPricing(
  form: ProductFormState,
): string | null {
  const fields = [
    ["Purchase price", form.cost_price.trim() || "0", 10, 2],
    ["Retail price", form.selling_price.trim() || "0", 10, 2],
    ["Tax rate", form.tax_rate, 3, 2],
    ["Low stock threshold", form.low_stock_threshold.trim() || "0", 11, 3],
  ] as const

  for (const [label, value, digits, places] of fields) {
    if (!validDecimal(value, digits, places)) {
      return `${label} must be non-negative with at most ${digits} integer digits and ${places} decimal places.`
    }
  }

  const wholesale = form.wholesale_price?.trim()

  if (wholesale && !validDecimal(wholesale, 10, 2)) {
    return "Wholesale price must be non-negative with at most 10 integer digits and 2 decimal places."
  }

  return null
}

export function businessToday(
  timezone: string,
  now = new Date(),
): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: timezone,
    calendar: "gregory",
    numberingSystem: "latn",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(now)

  const part = (type: string) =>
    parts.find(value => value.type === type)?.value

  return `${part("year")}-${part("month")}-${part("day")}`
}


export function buildOpeningStock(
  draft: OpeningStockDraft,
  timezone: string,
  now = new Date(),
): OpeningStockPayload | undefined {
  if (!draft.enabled) return undefined

  if (!validDecimal(draft.quantity, 11, 3, true)) {
    throw new Error(
      "Opening quantity must be positive with at most three decimal places."
    )
  }

  if (!validDecimal(draft.unitCost, 10, 2)) {
    throw new Error(
      "Enter an explicit non-negative opening unit cost with at most two decimal places."
    )
  }

  return {
    quantity: draft.quantity.trim(),
    opening_unit_cost: draft.unitCost.trim(),
    effective_date: businessToday(timezone, now),
  }
}
