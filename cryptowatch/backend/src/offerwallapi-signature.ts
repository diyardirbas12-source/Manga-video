import { createHmac, timingSafeEqual } from "node:crypto";

export function verifyOfferwallApiSignature(
  subId: string,
  transId: string,
  reward: string,
  signature: string,
  secret: string
): boolean {
  if (!subId || subId.length > 64 || !transId || transId.length > 200 ||
      !/^[a-f0-9]{64}$/i.test(signature)) return false;
  const expected = createHmac("sha256", secret)
    .update(subId + transId + reward, "utf8")
    .digest();
  const supplied = Buffer.from(signature, "hex");
  return supplied.length === expected.length && timingSafeEqual(supplied, expected);
}

export function decimalToMicros(value: string): bigint | null {
  if (value.length > 24 || !/^\d+(?:\.\d{1,6})?$/.test(value)) return null;
  const [whole, fraction = ""] = value.split(".");
  if (!whole) return null;
  try {
    const amount = BigInt(whole) * 1_000_000n + BigInt((fraction + "000000").slice(0, 6));
    return amount <= 9_000_000_000_000_000_000n ? amount : null;
  } catch {
    return null;
  }
}

export function rewardToUsdtMicros(rewardMicros: bigint, rate: string): bigint | null {
  const rateMicros = decimalToMicros(rate);
  if (rateMicros === null || rateMicros <= 0n) return null;
  const converted = rewardMicros * rateMicros / 1_000_000n;
  const max = 9_000_000_000_000_000_000n;
  return converted > 0n && converted <= max ? converted : null;
}
