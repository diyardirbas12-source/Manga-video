import type { FastifyInstance } from "fastify";
import { randomUUID } from "node:crypto";
import { z } from "zod";
import { prisma } from "./db.js";
import { requireUserId } from "./auth.js";

const startSchema = z.object({});

export async function taskRoutes(app: FastifyInstance) {
  app.get("/", async (request) => {
    const userId = requireUserId(request);
    const now = new Date();
    const tasks = await prisma.task.findMany({
      where: {
        active: true,
        AND: [
          { OR: [{ startsAt: null }, { startsAt: { lte: now } }] },
          { OR: [{ endsAt: null }, { endsAt: { gt: now } }] }
        ]
      },
      include: { userTasks: { where: { userId }, select: { id: true, status: true } } },
      orderBy: { createdAt: "desc" }
    });
    return tasks.map(task => ({
      id: task.id, title: task.title, description: task.description,
      rewardMicros: task.rewardMicros.toString(),
      status: task.userTasks[0]?.status ?? "AVAILABLE",
      userTaskId: task.userTasks[0]?.id ?? null
    }));
  });

  app.post("/:taskId/start", async (request, reply) => {
    const userId = requireUserId(request);
    const params = z.object({ taskId: z.string().min(1).max(128) }).safeParse(request.params);
    if (!params.success || !startSchema.safeParse(request.body ?? {}).success)
      return reply.code(400).send({ error: "Invalid request" });
    const now = new Date();
    const task = await prisma.task.findFirst({
      where: {
        id: params.data.taskId, active: true,
        AND: [
          { OR: [{ startsAt: null }, { startsAt: { lte: now } }] },
          { OR: [{ endsAt: null }, { endsAt: { gt: now } }] }
        ]
      }
    });
    if (!task) return reply.code(404).send({ error: "Task is unavailable" });
    const existing = await prisma.userTask.findUnique({
      where: { userId_taskId: { userId, taskId: task.id } }
    });
    if (existing) return { userTaskId: existing.id, providerReference: existing.providerReference, status: existing.status };
    try {
      const row = await prisma.userTask.create({
        data: { userId, taskId: task.id, providerReference: randomUUID() }
      });
      return reply.code(201).send({
        userTaskId: row.id, providerReference: row.providerReference,
        status: row.status, instructions: "Pass providerReference to the configured reward provider. Completion is credited only after a signed server callback."
      });
    } catch {
      const raced = await prisma.userTask.findUnique({
        where: { userId_taskId: { userId, taskId: task.id } }
      });
      if (raced) return { userTaskId: raced.id, providerReference: raced.providerReference, status: raced.status };
      return reply.code(500).send({ error: "Could not start task" });
    }
  });
}
