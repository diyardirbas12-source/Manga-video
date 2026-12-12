import type { FastifyInstance } from "fastify";
import { isIP } from "node:net";
import { Prisma } from "@prisma/client";
import { z } from "zod";
import { prisma } from "./db.js";
import { config } from "./config.js";
import { requireUserId } from "./auth.js";
import { decimalToMicros, rewardToUsdtMicros, verifyOfferwallApiSignature } from "./offerwallapi-signature.js";

const videoSchema = z.object({
  id: z.string().min(1).max(128),
  title: z.string().min(1).max(300),
  description: z.string().max(2000).default(""),
  duration: z.union([z.string(), z.number()]).transform(String).refine(v => /^\d{1,5}$/.test(v)),
  reward: z.string().regex(/^\d+(?:\.\d{1,6})?$/),
  currency_name: z.string().min(1).max(32),
  url: z.string().url(),
  ad_type: z.enum(["Iframe", "Window"])
});

function parseFormBody(raw: Buffer): URLSearchParams | null {
  const params = new URLSearchParams(raw.toString("utf8"));
  const seen = new Set<string>();
  for (const [key] of params) {
    if (seen.has(key)) return null;
    seen.add(key);
  }
  return params;
}

function providerIp(ip: string): string | null {
  const normalized = ip.startsWith("::ffff:") ? ip.slice(7) : ip;
  return isIP(normalized) === 4 ? normalized : null;
}

export async function offerwallApiRoutes(app: FastifyInstance) {
  app.get("/videos", async (request, reply) => {
    const userId = requireUserId(request);
    const { ENABLED, API_KEY, BEARER_TOKEN, USDT_PER_REWARD_UNIT, CURRENCY_NAME } = config.OFFERWALLAPI;
    if (!ENABLED) return reply.code(503).send({ error: "Video rewards are disabled pending publisher approval and policy review" });
    if (!API_KEY || !BEARER_TOKEN || !USDT_PER_REWARD_UNIT || !CURRENCY_NAME) {
      return reply.code(503).send({ error: "Video provider is not configured" });
    }
    const ip = providerIp(request.ip);
    if (!ip) return reply.code(503).send({
      error: "The video provider requires a verified IPv4 address. Configure a trusted proxy before enabling video inventory."
    });
    if (userId.length > 64) return reply.code(409).send({ error: "Account ID exceeds provider limit" });

    const endpoint = [
      "https://offerwallapi.com/video-api",
      encodeURIComponent(API_KEY),
      encodeURIComponent(userId),
      encodeURIComponent(ip)
    ].join("/");
    let response: Response;
    try {
      response = await fetch(endpoint, {
        method: "GET",
        headers: { Authorization: "Bearer " + BEARER_TOKEN, Accept: "application/json" },
        signal: AbortSignal.timeout(10_000)
      });
    } catch {
      return reply.code(502).send({ error: "Video provider is temporarily unreachable" });
    }
    if (!response.ok) return reply.code(502).send({ error: "Video provider request failed" });

    let payload: unknown;
    try { payload = await response.json(); } catch {
      return reply.code(502).send({ error: "Video provider returned invalid JSON" });
    }
    const envelope = z.object({
      status: z.union([z.string(), z.number()]).transform(String),
      message: z.string().optional(),
      data: z.array(z.unknown())
    }).safeParse(payload);
    if (!envelope.success || envelope.data.status !== "200") {
      return reply.code(502).send({ error: "Video inventory is unavailable" });
    }

    const videos = [];
    for (const candidate of envelope.data.data) {
      const parsed = videoSchema.safeParse(candidate);
      if (!parsed.success) continue;
      const video = parsed.data;
      let url: URL;
      try { url = new URL(video.url); } catch { continue; }
      const pathParts = url.pathname.split("/").filter(Boolean);
      if (url.protocol !== "https:" || url.hostname !== "offerwallapi.com" ||
          pathParts.length !== 3 || pathParts[0] !== "ptc-view" ||
          pathParts[1] !== API_KEY || pathParts[2] !== userId ||
          url.searchParams.get("type") !== "VIDEO" ||
          url.searchParams.get("cid") !== video.id || video.currency_name !== CURRENCY_NAME) continue;
      const amount = decimalToMicros(video.reward);
      if (amount === null) continue;
      const rewardMicros = rewardToUsdtMicros(amount, USDT_PER_REWARD_UNIT);
      if (rewardMicros === null) continue;
      videos.push({
        id: video.id,
        title: video.title,
        description: video.description,
        durationSeconds: Number(video.duration),
        estimatedRewardMicros: rewardMicros.toString(),
        asset: "USDT",
        adType: video.ad_type,
        watchUrl: url.toString()
      });
    }
    return { provider: "offerwallapi", category: "video", videos };
  });

  app.post("/postback", async (request, reply) => {
    const { ENABLED, SECRET_KEY, USDT_PER_REWARD_UNIT, CURRENCY_NAME } = config.OFFERWALLAPI;
    if (!ENABLED) return reply.code(503).send("video rewards disabled");
    if (!SECRET_KEY || !USDT_PER_REWARD_UNIT || !CURRENCY_NAME) {
      return reply.code(503).send("provider not configured");
    }
    if (!request.rawBody) return reply.code(400).send("missing body");
    const params = parseFormBody(request.rawBody);
    if (!params) return reply.code(400).send("invalid parameters");

    const subId = params.get("subId") ?? "";
    const transId = params.get("transId") ?? "";
    const reward = params.get("reward") ?? "";
    const signature = params.get("signature2") ?? "";
    const status = params.get("status") ?? "";
    const offerType = (params.get("offer_type") ?? "").toLowerCase();
    const rewardName = params.get("reward_name") ?? "";

    if (!verifyOfferwallApiSignature(subId, transId, reward, signature, SECRET_KEY)) {
      return reply.code(401).send("invalid signature");
    }
    if (params.get("debug") === "1") return reply.code(200).send("ok");
    if (offerType !== "video" || rewardName !== CURRENCY_NAME) {
      return reply.code(400).send("video category and configured reward currency required");
    }
    if (status !== "1" && status !== "2") return reply.code(400).send("invalid status");
    if (!/^[A-Za-z0-9._:-]{1,200}$/.test(transId)) return reply.code(400).send("invalid transaction ID");
    const rewardMicros = decimalToMicros(reward);
    if (rewardMicros === null || rewardMicros <= 0n) return reply.code(400).send("invalid reward amount");
    const amountMicros = rewardToUsdtMicros(rewardMicros, USDT_PER_REWARD_UNIT);
    if (amountMicros === null) return reply.code(400).send("invalid reward conversion");

    try {
      await prisma.$transaction(async tx => {
        const user = await tx.user.findUnique({ where: { id: subId }, select: { id: true } });
        if (!user) throw Object.assign(new Error("Unknown exact user ID"), { statusCode: 404 });

        const creditEventId = "offerwallapi:" + transId + ":credit";
        if (status === "1") {
          const duplicate = await tx.rewardEvent.findUnique({ where: { providerEventId: creditEventId } });
          if (duplicate) return;
          await tx.rewardEvent.create({
            data: {
              providerEventId: creditEventId,
              userId: user.id,
              userTaskId: null,
              amountMicros,
              reversesProviderEventId: null
            }
          });
          await tx.ledgerEntry.create({
            data: {
              userId: user.id,
              kind: "TASK_REWARD",
              amountMicros,
              reference: "offerwallapi-ledger:" + transId + ":credit",
              metadata: { provider: "offerwallapi", category: "video", transactionId: transId }
            }
          });
          return;
        }

        const original = await tx.rewardEvent.findUnique({ where: { providerEventId: creditEventId } });
        if (!original || original.userId !== user.id || original.amountMicros <= 0n) {
          throw Object.assign(new Error("Original video reward not found for chargeback"), { statusCode: 409 });
        }
        const reversalEventId = "offerwallapi:" + transId + ":chargeback";
        const duplicateReversal = await tx.rewardEvent.findUnique({ where: { providerEventId: reversalEventId } });
        if (duplicateReversal) return;
        const previous = await tx.rewardEvent.aggregate({
          where: { reversesProviderEventId: creditEventId },
          _sum: { amountMicros: true }
        });
        const newTotal = (previous._sum.amountMicros ?? 0n) - amountMicros;
        if (newTotal < -original.amountMicros) {
          throw Object.assign(new Error("Chargeback exceeds the original credited reward"), { statusCode: 409 });
        }
        await tx.rewardEvent.create({
          data: {
            providerEventId: reversalEventId,
            userId: user.id,
            userTaskId: null,
            amountMicros: -amountMicros,
            reversesProviderEventId: creditEventId
          }
        });
        await tx.ledgerEntry.create({
          data: {
            userId: user.id,
            kind: "REWARD_REVERSAL",
            amountMicros: -amountMicros,
            reference: "offerwallapi-ledger:" + transId + ":chargeback",
            metadata: { provider: "offerwallapi", category: "video", transactionId: transId, reverses: creditEventId }
          }
        });
      }, { isolationLevel: Prisma.TransactionIsolationLevel.Serializable });
      return reply.code(200).send("ok");
    } catch (error) {
      const e = error as Error & { statusCode?: number; code?: string };
      if (e.code === "P2002") return reply.code(200).send("ok");
      if (e.code === "P2034") return reply.code(503).send("retry");
      return reply.code(e.statusCode ?? 500).send(e.statusCode ? e.message : "processing failed");
    }
  });
}
