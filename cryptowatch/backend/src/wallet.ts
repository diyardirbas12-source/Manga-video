import type { FastifyInstance } from "fastify";
import { randomBytes } from "node:crypto";
import { recoverMessageAddress, isAddress } from "viem";
import { z } from "zod";
import { prisma } from "./db.js";
import { config } from "./config.js";
import { requireUserId } from "./auth.js";

const verifySchema = z.object({
  challengeId: z.string().min(1),
  address: z.string().refine(isAddress, "Invalid EVM address"),
  signature: z.string().regex(/^0x[0-9a-fA-F]{130}$/)
});

export async function walletRoutes(app: FastifyInstance) {
  app.post("/challenge", async (request, reply) => {
    const userId = requireUserId(request);
    const user = await prisma.user.findUnique({ where: { id: userId } });
    if (!user) return reply.code(404).send({ error: "User not found" });
    const nonce = randomBytes(24).toString("hex");
    const expiresAt = new Date(Date.now() + config.WALLET_CHALLENGE_TTL_SECONDS * 1000);
    const message = [
      "CryptoWatch wallet ownership verification",
      `User: ${userId}`,
      `Nonce: ${nonce}`,
      `Chain ID: ${config.BSC_CHAIN_ID}`,
      `Expires: ${expiresAt.toISOString()}`,
      "This signature does not authorize a token transfer."
    ].join("\n");
    const challenge = await prisma.walletChallenge.create({
      data: { userId, nonce, message, expiresAt }
    });
    return { challengeId: challenge.id, message, expiresAt };
  });

  app.post("/verify", async (request, reply) => {
    const userId = requireUserId(request);
    const parsed = verifySchema.safeParse(request.body);
    if (!parsed.success) return reply.code(400).send({ error: "Invalid request", details: parsed.error.flatten() });
    const { challengeId, address, signature } = parsed.data;
    const challenge = await prisma.walletChallenge.findFirst({
      where: { id: challengeId, userId, consumedAt: null, expiresAt: { gt: new Date() } }
    });
    if (!challenge) return reply.code(410).send({ error: "Challenge expired or already used" });
    let recovered: string;
    try { recovered = await recoverMessageAddress({ message: challenge.message, signature: signature as `0x${string}` }); }
    catch { return reply.code(400).send({ error: "Signature verification failed" }); }
    if (recovered.toLowerCase() !== address.toLowerCase()) {
      return reply.code(400).send({ error: "Signature does not match wallet address" });
    }
    await prisma.$transaction(async tx => {
      const consumed = await tx.walletChallenge.updateMany({
        where: { id: challenge.id, consumedAt: null, expiresAt: { gt: new Date() } },
        data: { consumedAt: new Date() }
      });
      if (consumed.count !== 1) throw Object.assign(new Error("Challenge already consumed"), { statusCode: 409 });
      await tx.user.update({
        where: { id: userId },
        data: { walletAddress: address, walletChainId: config.BSC_CHAIN_ID, walletVerifiedAt: new Date() }
      });
    });
    return { verified: true, address, chainId: config.BSC_CHAIN_ID };
  });
}
