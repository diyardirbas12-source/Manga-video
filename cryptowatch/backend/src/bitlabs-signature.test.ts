import { describe, expect, it } from "vitest";
import { createHmac } from "node:crypto";
import { currencyMicrosToUsdtMicros, decimalToMicros, verifyBitLabsCallback } from "./bitlabs-signature.js";

describe("BitLabs callback verification", () => {
  const base = "https://api.example.com/v1/integrations/bitlabs/callback";
  const secret = "bitlabs-app-secret-test-only";
  const query = "uid=user_123&tx=txn_123&val=12.500000&raw=0.25&activity_type=COMPLETE";
  const hash = createHmac("sha1", secret).update(base + "?" + query).digest("hex");
  const target = "/v1/integrations/bitlabs/callback?" + query + "&hash=" + hash;

  it("accepts a valid hash over the exact configured callback URL", () => {
    const params = verifyBitLabsCallback(target, base, secret);
    expect(params?.get("uid")).toBe("user_123");
    expect(params?.get("tx")).toBe("txn_123");
  });

  it("rejects tampering, duplicate hash values and path mismatch", () => {
    expect(verifyBitLabsCallback(target.replace("12.500000", "12.600000"), base, secret)).toBeNull();
    expect(verifyBitLabsCallback(target + "&hash=" + hash, base, secret)).toBeNull();
    expect(verifyBitLabsCallback(target.replace("/callback?", "/other?"), base, secret)).toBeNull();
  });

  it("rejects a non-HTTPS callback base", () => {
    expect(verifyBitLabsCallback(target, base.replace("https:", "http:"), secret)).toBeNull();
  });
});

describe("BitLabs currency conversion", () => {
  it("parses exact six-decimal values", () => {
    expect(decimalToMicros("12.345678")).toBe(12_345_678n);
    expect(decimalToMicros("-0.250000")).toBe(-250_000n);
    expect(decimalToMicros("0")).toBe(0n);
  });

  it("rejects malformed or over-precision values", () => {
    expect(decimalToMicros("1.0000001")).toBeNull();
    expect(decimalToMicros("NaN")).toBeNull();
    expect(decimalToMicros("1e3")).toBeNull();
  });

  it("converts provider currency units to integer USDT micro-units", () => {
    expect(currencyMicrosToUsdtMicros(12_500_000n, "0.001")).toBe(12_500n);
    expect(currencyMicrosToUsdtMicros(-12_500_000n, "0.001")).toBe(-12_500n);
    expect(currencyMicrosToUsdtMicros(1_000_000n, "0")).toBeNull();
  });
});
