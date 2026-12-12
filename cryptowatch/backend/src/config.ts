import "dotenv/config";
import { z } from "zod";

const schema = z.object({
  NODE_ENV: z.enum(["development", "test", "production"]).default("development"),
  HOST: z.string().default("0.0.0.0"),
  PORT: z.coerce.number().int().positive().default(8080),
  TRUST_PROXY: z.string().default(""),
  DATABASE_URL: z.string().min(1),
  JWT_SECRET: z.string().min(32),
  WALLET_CHALLENGE_TTL_SECONDS: z.coerce.number().int().min(60).max(900).default(300),
  AD_WEBHOOK_SECRET: z.string().min(32).optional(),
  AD_WEBHOOK_MAX_SKEW_SECONDS: z.coerce.number().int().min(30).max(600).default(300),
  OFFERWALLAPI: z.object({
    API_KEY: z.string().min(1).max(128).optional().or(z.literal("")),
    BEARER_TOKEN: z.string().min(1).optional().or(z.literal("")),
    SECRET_KEY: z.string().min(1).optional().or(z.literal("")),
    CURRENCY_NAME: z.string().min(1).max(32).default("USDT"),
    USDT_PER_REWARD_UNIT: z.string().regex(/^\d+(?:\.\d{1,6})?$/).optional().or(z.literal(""))
  }).default({}),
  BSC_CHAIN_ID: z.coerce.number().int().default(56),
  USDT_BEP20_CONTRACT: z.string().optional(),
  WITHDRAWALS_ENABLED: z.string().default("false").transform(v => v === "true")
});

export const config = schema.parse({
  ...process.env,
  OFFERWALLAPI: {
    API_KEY: process.env.OFFERWALLAPI_API_KEY,
    BEARER_TOKEN: process.env.OFFERWALLAPI_BEARER_TOKEN,
    SECRET_KEY: process.env.OFFERWALLAPI_SECRET_KEY,
    CURRENCY_NAME: process.env.OFFERWALLAPI_CURRENCY_NAME ?? "USDT",
    USDT_PER_REWARD_UNIT: process.env.OFFERWALLAPI_USDT_PER_REWARD_UNIT
  }
});
