import { applyD1Migrations, reset } from "cloudflare:test";
import { env } from "cloudflare:workers";
import { beforeEach } from "vitest";

// `reset()` empties every attached binding, schema included, so the migrations
// have to be re-applied behind it. Doing both per test is what stops one test's
// subscriber row from tripping the next test's resend cooldown.
beforeEach(async () => {
  await reset();
  await applyD1Migrations(env.DB, env.TEST_MIGRATIONS);
});
