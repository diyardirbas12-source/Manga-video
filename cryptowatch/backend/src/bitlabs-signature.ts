import { createHmac, timingSafeEqual } from "node:crypto";

export function verifyBitLabsCallback(
  rawRequestTarget: string,
  callbackUrl: string,
  appSecret: string
): URLSearchParams | null {
  let configured: URL;
  try {
    configured = new URL(callbackUrl);
  } catch {
    return null;
  }
  if (configured.protocol !== "https:" || configured.search || configured.hash) return null;

  const question = rawRequestTarget.indexOf("?");
  if (question < 0) return null;
  const path = rawRequestTarget.slice(0, question);
  const rawQuery = rawRequestTarget.slice(question + 1);
  if (path !== configured.pathname || !rawQuery) return null;

  const segments = rawQuery.split("&");
  const hashSegments = segments.filter(segment => segment.startsWith("hash="));
  const finalSegment = segments.at(-1);
  if (hashSegments.length !== 1 || !finalSegment?.startsWith("hash=")) return null;
  const suppliedHex = finalSegment.slice("hash=".length);
  if (!/^[a-f0-9]{40}$/i.test(suppliedHex)) return null;

  const signedQuery = segments.slice(0, -1).join("&");
  if (!signedQuery) return null;
  const signedUrl = configured.origin + configured.pathname + "?" + signedQuery;
  const expected = createHmac("sha1", appSecret).update(signedUrl, "utf8").digest();
  const supplied = Buffer.from(suppliedHex, "hex");
  if (supplied.length !== expected.length || !timingSafeEqual(supplied, expected)) return null;

  const params = new URLSearchParams(signedQuery);
  const required = ["uid", "tx", "val", "activity_type"];
  for (const key of required) {
    if (params.getAll(key).length !== 1 || !params.get(key)) return null;
  }
  for (const key of ["raw", "ref"]) {
    if (params.getAll(key).length > 1) return null;
  }
  return params;
}

export function decimalToMicros(value: string): bigint | null {
  if (value.length > 20 || !/^-?\d+(?:\.\d{1,6})?$/.test(value)) return null;
  const negative = value.startsWith("-");
  const unsigned = negative ? value.slice(1) : value;
  const parts = unsigned.split(".");
  const whole = parts[0];
  const fraction = parts[1] ?? "";
  if (!whole) return null;
  try {
    const micros = BigInt(whole) * 1_000_000n + BigInt((fraction + "000000").slice(0, 6));
    return negative ? -micros : micros;
  } catch {
    return null;
  }
}

export function currencyMicrosToUsdtMicros(currencyMicros: bigint, rate: string): bigint | null {
  const rateMicros = decimalToMicros(rate);
  if (rateMicros === null || rateMicros <= 0n) return null;
  const converted = currencyMicros * rateMicros / 1_000_000n;
  const maxDatabaseBigInt = 9_000_000_000_000_000_000n;
  if (converted > maxDatabaseBigInt || converted < -maxDatabaseBigInt) return null;
  return converted;
}
