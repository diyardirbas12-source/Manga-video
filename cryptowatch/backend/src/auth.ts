import type { FastifyRequest } from "fastify";
import { createHmac, timingSafeEqual } from "node:crypto";
import { config } from "./config.js";

export function requireUserId(request: FastifyRequest): string {
  const header = request.headers.authorization;
  if (!header?.startsWith("Bearer ")) throw Object.assign(new Error("Authentication required"), { statusCode: 401 });
  const token = header.slice(7);
  const parts = token.split(".");
  if (parts.length !== 2) throw Object.assign(new Error("Invalid token"), { statusCode: 401 });
  const [payload, signature] = parts as [string, string];
  const expected = createHmac("sha256", config.JWT_SECRET).update(payload).digest("base64url");
  const a = Buffer.from(signature);
  const b = Buffer.from(expected);
  if (a.length !== b.length || !timingSafeEqual(a, b)) throw Object.assign(new Error("Invalid token"), { statusCode: 401 });
  let data: { sub?: string; exp?: number };
  try { data = JSON.parse(Buffer.from(payload, "base64url").toString("utf8")); }
  catch { throw Object.assign(new Error("Invalid token"), { statusCode: 401 }); }
  if (!data.sub || !data.exp || data.exp < Math.floor(Date.now() / 1000)) {
    throw Object.assign(new Error("Expired token"), { statusCode: 401 });
  }
  return data.sub;
}
