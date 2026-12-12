import { describe, expect, it } from "vitest";
import { createHmac } from "node:crypto";
import { decimalToMicros, rewardToUsdtMicros, verifyOfferwallApiSignature } from "./offerwallapi-signature.js";

describe("OfferwallAPI S2S signature", () => {
  const secret = "test-only-offerwallapi-secret";
  const subId = "cm_test_user_123";
  const transId = "video:transaction-123";
  const reward = "12.345600";
  const signature = createHmac("sha256", secret).update(subId + transId + reward).digest("hex");

  it("accepts the documented HMAC-SHA256 signature", () => {
    expect(verifyOfferwallApiSignature(subId, transId, reward, signature, secret)).toBe(true);
  });

  it("rejects altered values, malformed signatures and mismatched users", () => {
    expect(verifyOfferwallApiSignature(subId, transId, "12.345601", signature, secret)).toBe(false);
    expect(verifyOfferwallApiSignature("another-user", transId, reward, signature, secret)).toBe(false);
    expect(verifyOfferwallApiSignature(subId, transId, reward, "bad", secret)).toBe(false);
  });
});

describe("video reward currency conversion", () => {
  it("parses exact six-decimal amounts and converts to USDT micros", () => {
    expect(decimalToMicros("12.345678")).toBe(12_345_678n);
    expect(rewardToUsdtMicros(12_500_000n, "0.001")).toBe(12_500n);
  });

  it("rejects invalid precision, scientific notation, zero rates and zero rewards", () => {
    expect(decimalToMicros("1.0000001")).toBeNull();
    expect(decimalToMicros("1e3")).toBeNull();
    expect(rewardToUsdtMicros(1_000_000n, "0")).toBeNull();
    expect(rewardToUsdtMicros(0n, "1")).toBeNull();
  });
});
