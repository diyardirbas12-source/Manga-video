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

const app = Fastify({ logger: true, trustProxy: false, bodyLimit: 16 * 1024 });
await app.register(helmet);
await app.register(sensible);
await app.register(rateLimit, { max: 60, timeWindow: "1 minute" });

app.get("/health", async () => ({ status: "ok", service: "cryptowatch-api" }));
await app.register(authRoutes, { prefix: "/v1/auth" });
await app.register(walletRoutes, { prefix: "/v1/wallet" });
await app.register(accountRoutes, { prefix: "/v1/me" });
await app.register(withdrawalRoutes, { prefix: "/v1/withdrawals" });

app.addHook("onClose", async () => prisma.$disconnect());

try {
  await app.listen({ host: config.HOST, port: config.PORT });
} catch (error) {
  app.log.error(error);
  await prisma.$disconnect();
  process.exit(1);
}
