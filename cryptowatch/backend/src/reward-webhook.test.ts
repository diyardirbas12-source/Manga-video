import { describe, expect, it } from "vitest";
import { createHmac } from "node:crypto";
import { verifyProviderSignature } from "./webhook-signature.js";

describe("provider reward webhook signature", () => {
  const secret = "test-secret-with-at-least-32-characters";
  const timestamp = "1797072000";
  const provider = "demo_ads";
  const raw = Buffer.from('{"eventId":"evt_12345678","status":"completed"}');
  const signature = createHmac("sha256", secret).update(timestamp).update(".").update(provider).update(".").update(raw).digest("hex");
  const nowMs = Number(timestamp) * 1000;

  it("accepts a valid signature over the exact raw bytes", () => {
    expect(verifyProviderSignature(raw, provider, timestamp, signature, secret, 300, nowMs)).toBe(true);
  });

  it("rejects modified request bytes", () => {
    const altered = Buffer.from('{"eventId":"evt_12345678", "status":"completed"}');
    expect(verifyProviderSignature(altered, provider, timestamp, signature, secret, 300, nowMs)).toBe(false);
  });

  it("rejects stale timestamps and malformed provider IDs", () => {
    expect(verifyProviderSignature(raw, provider, timestamp, signature, secret, 300, nowMs + 600_000)).toBe(false);
    expect(verifyProviderSignature(raw, "Bad Provider", timestamp, signature, secret, 300, nowMs)).toBe(false);
  });
});
