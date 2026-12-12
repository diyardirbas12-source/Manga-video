import { createHmac, timingSafeEqual } from "node:crypto";

export function verifyProviderSignature(
  raw: Buffer,
  provider: string,
  timestamp: string,
  signature: string,
  secret: string,
  maxSkewSeconds: number,
  nowMs = Date.now()
): boolean {
  if (!/^[a-z0-9_-]{2,40}$/.test(provider) || !/^\\d{10}$/.test(timestamp) || !/^[a-f0-9]{64}$/i.test(signature)) return false;
  const seconds = Number(timestamp);
  if (!Number.isSafeInteger(seconds) || Math.abs(nowMs / 1000 - seconds) > maxSkewSeconds) return false;
  const expected = createHmac("sha256", secret).update(timestamp).update(".").update(provider).update(".").update(raw).digest();
  const supplied = Buffer.from(signature, "hex");
  return supplied.length === expected.length && timingSafeEqual(supplied, expected);
}
