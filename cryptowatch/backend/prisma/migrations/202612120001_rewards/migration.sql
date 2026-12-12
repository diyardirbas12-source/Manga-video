CREATE TYPE "UserTaskStatus" AS ENUM ('STARTED', 'COMPLETED', 'REJECTED');

CREATE TABLE "Task" (
  "id" TEXT NOT NULL,
  "title" TEXT NOT NULL,
  "description" TEXT NOT NULL,
  "providerCode" TEXT NOT NULL,
  "rewardMicros" BIGINT NOT NULL,
  "active" BOOLEAN NOT NULL DEFAULT false,
  "startsAt" TIMESTAMP(3),
  "endsAt" TIMESTAMP(3),
  "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "updatedAt" TIMESTAMP(3) NOT NULL,
  CONSTRAINT "Task_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "UserTask" (
  "id" TEXT NOT NULL,
  "userId" TEXT NOT NULL,
  "taskId" TEXT NOT NULL,
  "status" "UserTaskStatus" NOT NULL DEFAULT 'STARTED',
  "providerReference" TEXT NOT NULL,
  "providerCompletionRef" TEXT,
  "startedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  "completedAt" TIMESTAMP(3),
  CONSTRAINT "UserTask_pkey" PRIMARY KEY ("id")
);

CREATE TABLE "RewardEvent" (
  "id" TEXT NOT NULL,
  "providerEventId" TEXT NOT NULL,
  "userTaskId" TEXT NOT NULL,
  "userId" TEXT NOT NULL,
  "amountMicros" BIGINT NOT NULL,
  "receivedAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT "RewardEvent_pkey" PRIMARY KEY ("id")
);

CREATE INDEX "Task_active_startsAt_endsAt_idx" ON "Task"("active", "startsAt", "endsAt");
CREATE UNIQUE INDEX "UserTask_providerReference_key" ON "UserTask"("providerReference");
CREATE UNIQUE INDEX "UserTask_providerCompletionRef_key" ON "UserTask"("providerCompletionRef");
CREATE UNIQUE INDEX "UserTask_userId_taskId_key" ON "UserTask"("userId", "taskId");
CREATE INDEX "UserTask_userId_status_idx" ON "UserTask"("userId", "status");
CREATE UNIQUE INDEX "RewardEvent_providerEventId_key" ON "RewardEvent"("providerEventId");
CREATE UNIQUE INDEX "RewardEvent_userTaskId_key" ON "RewardEvent"("userTaskId");
CREATE INDEX "RewardEvent_userId_receivedAt_idx" ON "RewardEvent"("userId", "receivedAt");

ALTER TABLE "UserTask" ADD CONSTRAINT "UserTask_userId_fkey"
FOREIGN KEY ("userId") REFERENCES "User"("id") ON DELETE RESTRICT ON UPDATE CASCADE;
ALTER TABLE "UserTask" ADD CONSTRAINT "UserTask_taskId_fkey"
FOREIGN KEY ("taskId") REFERENCES "Task"("id") ON DELETE RESTRICT ON UPDATE CASCADE;
ALTER TABLE "RewardEvent" ADD CONSTRAINT "RewardEvent_userTaskId_fkey"
FOREIGN KEY ("userTaskId") REFERENCES "UserTask"("id") ON DELETE RESTRICT ON UPDATE CASCADE;
ALTER TABLE "RewardEvent" ADD CONSTRAINT "RewardEvent_userId_fkey"
FOREIGN KEY ("userId") REFERENCES "User"("id") ON DELETE RESTRICT ON UPDATE CASCADE;
