import type { FastifyInstance } from "fastify";
import { createHmac, timingSafeEqual } from "node:crypto";
import { z } from "zod";
import { Prisma } from "@prisma/client";
import { prisma } from "./db.js";
import { config } from "./config.js";
import { verifyProviderSignature } from "./webhook-signature.js";

const eventSchema = z.object({
  eventId: z.string().min(8).max(200),
  providerReference: z.string().uuid(),
  completionReference: z.string().min(1).max(200),
  status: z.literal("completed")
});



export async function rewardWebhookRoutes(app: FastifyInstance) {
  app.post("/", async (request, reply) => {
    const secret = config.AD_WEBHOOK_SECRET;
    if (!secret) return reply.code(503).send({ error: "Reward provider integration is not configured" });
    const raw = request.rawBody;
    const timestamp = request.headers["x-cw-timestamp"];
    const signature = request.headers["x-cw-signature"];
    const provider = request.headers["x-cw-provider"];
    if (!raw || typeof timestamp !== "string" || typeof signature !== "string" || typeof provider !== "string" ||
        !verifyProviderSignature(raw, provider, timestamp, signature, secret, config.AD_WEBHOOK_MAX_SKEW_SECONDS)) {
      return reply.code(401).send({ error: "Invalid webhook signature, provider or timestamp" });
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
        if (!assignment || assignment.task.providerCode !== provider)
          throw Object.assign(new Error("Unknown task assignment or mismatched provider"), { statusCode: 404 });
        if (assignment.task.rewardMicros <= 0n)
          throw Object.assign(new Error("Task reward is not configured"), { statusCode: 409 });
        if (assignment.status === "COMPLETED" || assignment.providerCompletionRef)
          return { duplicate: true, credited: false };
        if (assignment.status !== "STARTED")
          throw Object.assign(new Error("Task assignment is not eligible for completion"), { statusCode: 409 });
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
            metadata: { providerEventId: event.eventId, taskId: assignment.taskId, provider }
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
