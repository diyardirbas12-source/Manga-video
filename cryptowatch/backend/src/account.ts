import type { FastifyInstance } from "fastify";
import { prisma } from "./db.js";
import { requireUserId } from "./auth.js";

export async function accountRoutes(app: FastifyInstance) {
  app.get("/", async (request, reply) => {
    const userId = requireUserId(request);
    const user = await prisma.user.findUnique({
      where: { id: userId },
      select: { id: true, walletAddress: true, walletChainId: true, walletVerifiedAt: true }
    });
    if (!user) return reply.code(404).send({ error: "User not found" });
    const entries = await prisma.ledgerEntry.findMany({
      where: { userId },
      select: { amountMicros: true },
    });
    const balanceMicros = entries.reduce((sum, entry) => sum + entry.amountMicros, 0n);
    return {
      user,
      balance: { asset: "USDT", chainId: 56, decimals: 6, availableMicros: balanceMicros.toString() },
      note: "Balance is derived from the server ledger; no client-supplied balance is accepted."
    };
  });
}
