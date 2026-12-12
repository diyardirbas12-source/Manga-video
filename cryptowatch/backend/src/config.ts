import "dotenv/config";
import { z } from "zod";

const schema = z.object({
  NODE_ENV: z.enum(["development", "test", "production"]).default("development"),
  HOST: z.string().default("0.0.0.0"),
  PORT: z.coerce.number().int().positive().default(8080),
  DATABASE_URL: z.string().min(1),
  JWT_SECRET: z.string().min(32),
  WALLET_CHALLENGE_TTL_SECONDS: z.coerce.number().int().min(60).max(900).default(300),
  AD_WEBHOOK_SECRET: z.string().min(32).optional(),
  AD_WEBHOOK_MAX_SKEW_SECONDS: z.coerce.number().int().min(30).max(600).default(300),
  BITLABS_APP_TOKEN: z.string().min(1).optional().or(z.literal("")),
  BITLABS_APP_SECRET: z.string().min(1).optional().or(z.literal("")),
  BITLABS_CALLBACK_URL: z.string().url().optional().or(z.literal("")),
  BITLABS_USDT_PER_CURRENCY_UNIT: z.string().regex(/^\\d+(?:\\.\\d{1,6})?$/).optional().or(z.literal("")),
  BSC_CHAIN_ID: z.coerce.number().int().default(56),
  USDT_BEP20_CONTRACT: z.string().optional(),
  WITHDRAWALS_ENABLED: z.string().default("false").transform(v => v === "true")
});

export const config = schema.parse(process.env);
