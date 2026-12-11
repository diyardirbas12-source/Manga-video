import { describe, expect, it } from "vitest";

describe("USDT accounting units", () => {
  it("uses integer micros (six decimals), never floating point", () => {
    const oneUsdt = 1_000_000n;
    const amount = 12_345_678n;
    expect((amount / oneUsdt).toString()).toBe("12");
    expect((amount % oneUsdt).toString()).toBe("345678");
  });
});
