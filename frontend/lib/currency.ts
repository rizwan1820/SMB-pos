export function formatMoney(
  value: number | string,
  currency: string,
): string {
  if (
    value == null ||
    (typeof value === "string" && value.trim() === "")
  ) {
    return "\u2014"
  }

  const amount = Number(value)

  if (!Number.isFinite(amount) || !/^[A-Z]{3}$/.test(currency)) {
    return "\u2014"
  }

  if (currency === "PKR") {
    const formatted = new Intl.NumberFormat("en-PK", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(Math.abs(amount))

    return `${amount < 0 ? "-" : ""}Rs. ${formatted}`
  }

  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
  }).format(amount)
}
