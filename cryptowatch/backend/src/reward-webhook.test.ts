import { describe, expect, it } from "vitest";
import { createHmac } from "node:crypto";

describe("reward webhook signature contract", () => {
  it("uses timestamp + dot + exact raw request bytes", () => {
    const secret = "test-secret-with-at-least-32-characters";
    const timestamp = "1797072000";
    const raw = Buffer.from('{"eventId":"evt_12345678","status":"completed"}');
    const signature = createHmac("sha256", secret).update(timestamp).update(".").update(raw).digest("hex");
    const altered = Buffer.from('{"eventId":"evt_12345678", "status":"completed"}');
    const alteredSignature = createHmac("sha256", secret).update(timestamp).update(".").update(altered).digest("hex");
    expect(signature).toHaveLength(64);
    expect(signature).not.toBe(alteredSignature);
  });
});
