import type { FastifyInstance } from "fastify";
import { createHmac, timingSafeEqual } from "node:crypto";
import { z } from "zod";
import { Prisma } from "@prisma/client";
import { prisma } from "./db.js";
import { config } from "./config.js";

const eventSchema = z.object({
  eventId: z.string().min(8).max(200),
  providerReference: z.string().uuid(),
  completionReference: z.string().min(1).max(200),
  status: z.literal("completed")
});

function validSignature(raw: Buffer, timestamp: string, signature: string, secret: string): boolean {
  if (!/^\d{10}$/.test(timestamp) || !/^[a-f0-9]{64}$/i.test(signature)) return false;
  const seconds = Number(timestamp);
  if (!Number.isSafeInteger(seconds) || Math.abs(Date.now() / 1000 - seconds) > config.AD_WEBHOOK_MAX_SKEW_SECONDS) return false;
  const expected = createHmac("sha256", secret).update(timestamp).update(".").update(raw).digest();
  const supplied = Buffer.from(signature, "hex");
  return supplied.length === expected.length && timingSafeEqual(supplied, expected);
}

export async function rewardWebhookRoutes(app: FastifyInstance) {
  app.post("/", async (request, reply) => {
    const secret = config.AD_WEBHOOK_SECRET;
    if (!secret) return reply.code(503).send({ error: "Reward provider integration is not configured" });
    const raw = request.rawBody;
    const timestamp = request.headers["x-cw-timestamp"];
    const signature = request.headers["x-cw-signature"];
    if (!raw || typeof timestamp !== "string" || typeof signature !== "string" ||
        !validSignature(raw, timestamp, signature, secret)) {
      return reply.code(401).send({ error: "Invalid webhook signature or timestamp" });
    }
    const parsed = eventSchema.safeParse(request.body);
    if (!parsed.success) return reply.code(400).send({ error: "Invalid reward event" });
    const event = parsed.data;
    try {
      const result = await prisma.$transaction(async tx => {
        const duplicate = await tx.rewardEvent.findUnique({ where: { providerEventId: event.eventId } });
        if (duplicate) return { duplicate: true, credited: false };
        const assignment = await tx.userTask.findUnique({
          where: { providerReference: event.providerReference },
          include: { task: true }
        });
        if (!assignment || !assignment.task.active) throw Object.assign(new Error("Unknown or inactive task assignment"), { statusCode: 404 });
        if (assignment.status === "COMPLETED" || assignment.providerCompletionRef)
          return { duplicate: true, credited: false };
        await tx.userTask.update({
          where: { id: assignment.id },
          data: { status: "COMPLETED", providerCompletionRef: event.completionReference, completedAt: new Date() }
        });
        await tx.rewardEvent.create({
          data: {
            providerEventId: event.eventId, userTaskId: assignment.id,
            userId: assignment.userId, amountMicros: assignment.task.rewardMicros
          }
        });
        await tx.ledgerEntry.create({
          data: {
            userId: assignment.userId, kind: "TASK_REWARD",
            amountMicros: assignment.task.rewardMicros,
            reference: "provider-reward:" + event.eventId,
            metadata: { providerEventId: event.eventId, taskId: assignment.taskId }
          }
        });
        return { duplicate: false, credited: true, amountMicros: assignment.task.rewardMicros.toString() };
      }, { isolationLevel: Prisma.TransactionIsolationLevel.Serializable });
      return reply.code(result.duplicate ? 200 : 201).send(result);
    } catch (error) {
      const e = error as Error & { statusCode?: number; code?: string };
      if (e.code === "P2002") return reply.code(200).send({ duplicate: true, credited: false });
      return reply.code(e.statusCode ?? 500).send({ error: e.statusCode ? e.message : "Could not process reward event" });
    }
  });
}
