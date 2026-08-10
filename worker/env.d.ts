/**
 * Bindings that `wrangler types` cannot see.
 *
 * Secrets are not declared in `wrangler.toml`, so the generated
 * `worker-configuration.d.ts` has no idea this one exists. Declaring it here
 * keeps the typecheck honest in CI without a `.dev.vars` file having to be
 * present — and makes a missing secret a build error rather than `undefined`
 * arriving at siteverify.
 */
declare global {
  interface Env {
    /** Turnstile secret. `wrangler secret put TURNSTILE_SECRET_KEY`. */
    TURNSTILE_SECRET_KEY: string;
  }
}

export {};
