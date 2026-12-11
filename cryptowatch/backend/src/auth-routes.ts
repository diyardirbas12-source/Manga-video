import type { FastifyInstance } from "fastify";
import { createHmac } from "node:crypto";
import { config } from "./config.js";
import { prisma } from "./db.js";

function issueToken(userId: string): string {
  const payload = Buffer.from(JSON.stringify({
    sub: userId,
    exp: Math.floor(Date.now() / 1000) + 60 * 60 * 24
  })).toString("base64url");
  const signature = createHmac("sha256", config.JWT_SECRET).update(payload).digest("base64url");
  return `${payload}.${signature}`;
}

export async function authRoutes(app: FastifyInstance) {
  app.post("/dev-session", async (_request, reply) => {
    if (config.NODE_ENV === "production") {
      return reply.code(404).send({ error: "Not found" });
    }
    const user = await prisma.user.create({ data: {} });
    return {
      accessToken: issueToken(user.id),
      tokenType: "Bearer",
      expiresIn: 86400,
      warning: "Development-only session. Replace with a verified identity provider before production."
    };
  });
}
