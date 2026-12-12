import Fastify from "fastify";
import helmet from "@fastify/helmet";
import rateLimit from "@fastify/rate-limit";
import sensible from "@fastify/sensible";
import { config } from "./config.js";
import { prisma } from "./db.js";
import { authRoutes } from "./auth-routes.js";
import { walletRoutes } from "./wallet.js";
import { accountRoutes } from "./account.js";
import { withdrawalRoutes } from "./withdrawals.js";
import { taskRoutes } from "./tasks.js";
import { rewardWebhookRoutes } from "./reward-webhook.js";
import { bitLabsRoutes } from "./bitlabs.js";

declare module "fastify" {
  interface FastifyRequest {
    rawBody?: Buffer;
  }
}

const app = Fastify({ logger: true, trustProxy: false, bodyLimit: 16 * 1024 });
app.removeContentTypeParser("application/json");
app.addContentTypeParser("application/json", { parseAs: "buffer" }, (request, body, done) => {
  request.rawBody = Buffer.isBuffer(body) ? body : Buffer.from(body);
  try {
    done(null, JSON.parse(body.toString("utf8")));
  } catch {
    done(new Error("Invalid JSON body"));
  }
});
await app.register(helmet);
await app.register(sensible);
await app.register(rateLimit, { max: 60, timeWindow: "1 minute" });

app.get("/health", async () => ({ status: "ok", service: "cryptowatch-api" }));
await app.register(authRoutes, { prefix: "/v1/auth" });
await app.register(walletRoutes, { prefix: "/v1/wallet" });
await app.register(accountRoutes, { prefix: "/v1/me" });
await app.register(taskRoutes, { prefix: "/v1/tasks" });
await app.register(rewardWebhookRoutes, { prefix: "/v1/webhooks/rewards" });
await app.register(bitLabsRoutes, { prefix: "/v1/integrations/bitlabs" });
await app.register(withdrawalRoutes, { prefix: "/v1/withdrawals" });

app.addHook("onClose", async () => prisma.$disconnect());

try {
  await app.listen({ host: config.HOST, port: config.PORT });
} catch (error) {
  app.log.error(error);
  await prisma.$disconnect();
  process.exit(1);
}
