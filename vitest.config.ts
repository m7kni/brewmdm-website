import path from "node:path";
import { fileURLToPath } from "node:url";

import { cloudflareTest, readD1Migrations } from "@cloudflare/vitest-pool-workers";
import { defineConfig } from "vitest/config";

const root = path.dirname(fileURLToPath(import.meta.url));

// Tests run against the real schema, applied from the same migration files the
// deploy applies. A schema drift between the two shows up as a failing test
// rather than a broken production insert.
const migrations = await readD1Migrations(path.join(root, "migrations"));

export default defineConfig({
  plugins: [
    cloudflareTest({
      wrangler: { configPath: "./wrangler.toml" },
      miniflare: {
        // An empty OTLP endpoint turns trace export off under test: the local Secrets Store has
        // no OTLP_EXPORT_AUTHORIZATION. test/telemetry.spec.ts supplies its own endpoint and store.
        bindings: { TEST_MIGRATIONS: migrations, OTLP_EXPORT_ENDPOINT: "" },
      },
    }),
  ],
  test: {
    setupFiles: ["./test/apply-migrations.ts"],
  },
});
