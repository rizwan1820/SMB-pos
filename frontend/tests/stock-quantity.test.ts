import { expect, it } from "vitest"
import { stockThousandths } from "@/components/stock-quantity"

it("preserves exact stock units and rejects nonrepresentable quantities", () => {
  expect(stockThousandths("99999999999.999")).toBe(99999999999999)
  expect(stockThousandths("1.230000")).toBe(1230)
  expect(stockThousandths("1e-3")).toBe(1)
  for (const value of ["", "0", "-1", "100000000000", "0.0004", "1.00000000000000001", "NaN"]) {
    expect(stockThousandths(value)).toBeNull()
  }
})
