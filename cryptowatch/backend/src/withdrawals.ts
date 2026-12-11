import type { FastifyInstance } from "fastify";
import { Prisma } from "@prisma/client";
import { isAddress } from "viem";
import { z } from "zod";
import { prisma } from "./db.js";
import { config } from "./config.js";
import { requireUserId } from "./auth.js";

const requestSchema = z.object({
  amountMicros: z.string().regex(/^[1-9][0-9]{0,17}$/),
  destination: z.string().refine(isAddress, "Invalid EVM address"),
  idempotencyKey: z.string().min(16).max(128)
});

export async function withdrawalRoutes(app: FastifyInstance) {
  app.post("/", async (request, reply) => {
    if (!config.WITHDRAWALS_ENABLED) return reply.code(503).send({ error: "Withdrawals are disabled until payout operations and compliance checks are deployed." });
    const userId = requireUserId(request);
    const parsed = requestSchema.safeParse(request.body);
    if (!parsed.success) return reply.code(400).send({ error: "Invalid request", details: parsed.error.flatten() });
    const { amountMicros, destination, idempotencyKey } = parsed.data;
    const amount = BigInt(amountMicros);
    if (amount < 1_000_000n) return reply.code(400).send({ error: "Minimum withdrawal is 1 USDT." });
    try {
      const withdrawal = await prisma.$transaction(async tx => {
        const user = await tx.user.findUnique({ where: { id: userId } });
        if (!user?.walletAddress || !user.walletVerifiedAt) throw Object.assign(new Error("Verify a wallet first"), { statusCode: 400 });
        if (user.walletAddress.toLowerCase() !== destination.toLowerCase()) throw Object.assign(new Error("Destination must match the verified wallet"), { statusCode: 400 });
        const existing = await tx.withdrawal.findUnique({ where: { userId_idempotencyKey: { userId, idempotencyKey } } });
        if (existing) return existing;
        const entries = await tx.ledgerEntry.findMany({ where: { userId }, select: { amountMicros: true } });
        const balance = entries.reduce((sum, entry) => sum + entry.amountMicros, 0n);
        if (balance < amount) throw Object.assign(new Error("Insufficient available balance"), { statusCode: 400 });
        const row = await tx.withdrawal.create({
          data: { userId, amountMicros: amount, destination, chainId: config.BSC_CHAIN_ID, idempotencyKey }
        });
        await tx.ledgerEntry.create({
          data: {
            userId, kind: "WITHDRAWAL_HOLD", amountMicros: -amount,
            reference: `withdrawal-hold:${row.id}`,
            metadata: { withdrawalId: row.id }
          }
        });
        return row;
      }, { isolationLevel: Prisma.TransactionIsolationLevel.Serializable });
      return reply.code(202).send({ withdrawalId: withdrawal.id, status: withdrawal.status, message: "Request queued for manual review; no blockchain transfer has occurred." });
    } catch (error) {
      const e = error as Error & { statusCode?: number };
      return reply.code(e.statusCode ?? 500).send({ error: e.statusCode ? e.message : "Could not create withdrawal" });
    }
  });

  app.get("/", async (request) => {
    const userId = requireUserId(request);
    const rows = await prisma.withdrawal.findMany({
      where: { userId },
      orderBy: { createdAt: "desc" },
      take: 50
    });
    return rows.map(row => ({
      id: row.id, amountMicros: row.amountMicros.toString(), destination: row.destination,
      chainId: row.chainId, status: row.status, txHash: row.txHash, createdAt: row.createdAt
    }));
  });
}
