ALTER TYPE "LedgerKind" ADD VALUE 'REWARD_REVERSAL';

ALTER TABLE "RewardEvent" ALTER COLUMN "userTaskId" DROP NOT NULL;
ALTER TABLE "RewardEvent" ADD COLUMN "reversesProviderEventId" TEXT;
CREATE INDEX "RewardEvent_reversesProviderEventId_idx" ON "RewardEvent"("reversesProviderEventId");
