import type { FastifyInstance } from "fastify";
import { Prisma } from "@prisma/client";
import { prisma } from "./db.js";
import { config } from "./config.js";
import { requireUserId } from "./auth.js";
import { currencyMicrosToUsdtMicros, decimalToMicros, verifyBitLabsCallback } from "./bitlabs-signature.js";

export async function bitLabsRoutes(app: FastifyInstance) {
  app.get("/launch", async (request, reply) => {
    const userId = requireUserId(request);
    if (!config.BITLABS_APP_TOKEN) {
      return reply.code(503).send({ error: "BitLabs placement token is not configured" });
    }
    const user = await prisma.user.findUnique({ where: { id: userId }, select: { id: true } });
    if (!user) return reply.code(404).send({ error: "User not found" });
    if (user.id.length > 255 || /[%$*&\\#]/.test(user.id)) {
      return reply.code(409).send({ error: "Account ID is not compatible with provider UID requirements" });
    }
    const url = new URL("https://web.bitlabs.ai/");
    url.searchParams.set("uid", user.id);
    url.searchParams.set("token", config.BITLABS_APP_TOKEN);
    url.searchParams.set("in_app", "true");
    url.searchParams.set("os", "android");
    url.searchParams.set("theme", "DARK");
    url.searchParams.set("display_mode", "all");
    return { provider: "bitlabs", launchUrl: url.toString() };
  });

  app.get("/callback", async (request, reply) => {
    const secret = config.BITLABS_APP_SECRET;
    const callbackUrl = config.BITLABS_CALLBACK_URL;
    const conversionRate = config.BITLABS_USDT_PER_CURRENCY_UNIT;
    if (!secret || !callbackUrl || !conversionRate) {
      return reply.code(503).send({ error: "BitLabs server integration is not configured" });
    }
    const target = request.raw.url;
    if (!target) return reply.code(400).send({ error: "Missing callback request target" });
    const params = verifyBitLabsCallback(target, callbackUrl, secret);
    if (!params) return reply.code(401).send({ error: "Invalid BitLabs callback signature or parameters" });

    const uid = params.get("uid")!;
    const tx = params.get("tx")!;
    const rawValue = params.get("val")!;
    const activity = params.get("activity_type")!.toUpperCase();
    const currencyMicros = decimalToMicros(rawValue);
    if (currencyMicros === null) return reply.code(400).send({ error: "Invalid provider reward value" });
    const amountMicros = currencyMicrosToUsdtMicros(currencyMicros, conversionRate);
    if (amountMicros === null) return reply.code(503).send({ error: "Invalid provider conversion rate" });
    if (tx.length > 200 || !/^[a-zA-Z0-9._:-]{1,200}$/.test(tx)) {
      return reply.code(400).send({ error: "Invalid provider transaction ID" });
    }

    try {
      const result = await prisma.$transaction(async txDb => {
        const providerEventId = "bitlabs:" + tx;
        const duplicate = await txDb.rewardEvent.findUnique({ where: { providerEventId } });
        if (duplicate) return { duplicate: true, creditedMicros: "0" };

        if (activity === "COMPLETE") {
          if (amountMicros < 0n) throw Object.assign(new Error("Completed rewards cannot be negative"), { statusCode: 400 });
          const user = await txDb.user.findUnique({ where: { id: uid }, select: { id: true } });
          if (!user) throw Object.assign(new Error("Unknown provider user ID"), { statusCode: 404 });
          await txDb.rewardEvent.create({
            data: {
              providerEventId, userId: user.id, userTaskId: null,
              amountMicros, reversesProviderEventId: null
            }
          });
          if (amountMicros > 0n) {
            await txDb.ledgerEntry.create({
              data: {
                userId: user.id, kind: "TASK_REWARD", amountMicros,
                reference: "bitlabs-ledger:" + tx,
                metadata: { provider: "bitlabs", transactionId: tx, rawUsd: params.get("raw") ?? null }
              }
            });
          }
          return { duplicate: false, creditedMicros: amountMicros.toString() };
        }

        if (activity === "RECONCILIATION") {
          const ref = params.get("ref");
          if (!ref || ref.length > 200 || !/^[a-zA-Z0-9._:-]{1,200}$/.test(ref)) {
            throw Object.assign(new Error("Reconciliation is missing a valid original transaction reference"), { statusCode: 400 });
          }
          const originalId = "bitlabs:" + ref;
          const original = await txDb.rewardEvent.findUnique({ where: { providerEventId: originalId } });
          if (!original || original.amountMicros <= 0n) {
            throw Object.assign(new Error("Original rewarded transaction was not found"), { statusCode: 404 });
          }
          const previous = await txDb.rewardEvent.aggregate({
            where: { reversesProviderEventId: originalId },
            _sum: { amountMicros: true }
          });
          const cumulativeAdjustment = (previous._sum.amountMicros ?? 0n) + amountMicros;
          if (cumulativeAdjustment > 0n || cumulativeAdjustment < -original.amountMicros) {
            throw Object.assign(new Error("Reconciliation exceeds the original rewarded amount"), { statusCode: 409 });
          }
          await txDb.rewardEvent.create({
            data: {
              providerEventId, userId: original.userId, userTaskId: null,
              amountMicros, reversesProviderEventId: originalId
            }
          });
          if (amountMicros !== 0n) {
            await txDb.ledgerEntry.create({
              data: {
                userId: original.userId,
                kind: amountMicros < 0n ? "REWARD_REVERSAL" : "TASK_REWARD",
                amountMicros,
                reference: "bitlabs-ledger:" + tx,
                metadata: { provider: "bitlabs", transactionId: tx, reverses: ref, rawUsd: params.get("raw") ?? null }
              }
            });
          }
          return { duplicate: false, creditedMicros: amountMicros.toString(), reconciliation: true };
        }

        throw Object.assign(new Error("Unsupported BitLabs activity type"), { statusCode: 400 });
      }, { isolationLevel: Prisma.TransactionIsolationLevel.Serializable });
      return reply.code(200).send(result.duplicate ? "OK" : "OK");
    } catch (error) {
      const e = error as Error & { statusCode?: number; code?: string };
      if (e.code === "P2002") return reply.code(200).send("OK");
      if (e.code === "P2034") return reply.code(503).send({ error: "Concurrent callback; retry the postback" });
      return reply.code(e.statusCode ?? 500).send({ error: e.statusCode ? e.message : "Could not process BitLabs callback" });
    }
  });
}
