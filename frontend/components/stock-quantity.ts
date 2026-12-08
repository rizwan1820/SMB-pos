export const quantityMessage =
  "Enter a positive quantity up to 99999999999.999 with at most three decimal places."

// Parse the original text. Converting to Number first loses excess digits near the limit.
export function stockThousandths(value: string | number): number | null {
  const match = /^\+?(\d*)(?:\.(\d*))?(?:e([+-]?\d+))?$/i.exec(String(value).trim())
  if (!match) return null
  const fraction = match[2] ?? ""
  const digits = (match[1] + fraction).replace(/^0+/, "")
  if (!digits) return null
  const coefficient = digits.replace(/0+$/, "")
  const shift = Number(match[3] ?? 0) - fraction.length + digits.length - coefficient.length + 3
  if (shift < 0 || coefficient.length + shift > 14) return null
  return Number(coefficient) * 10 ** shift
}
