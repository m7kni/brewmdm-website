/**
 * D1 access for the launch-notification list.
 *
 * Everything here is parameterised; no caller-supplied value is ever
 * concatenated into SQL.
 */

export type SubscriberStatus = "pending" | "confirmed" | "unsubscribed";

export interface Subscriber {
  email: string;
  status: SubscriberStatus;
  created_at: string | null;
  confirmed_at: string | null;
  unsubscribed_at: string | null;
  confirmation_token_hash: string | null;
  confirmation_sent_at: string | null;
  confirmation_expires_at: string | null;
  unsubscribe_token_hash: string | null;
  source: string | null;
  consent_version: string | null;
}

export const CONFIRMATION_TTL_MS = 7 * 24 * 60 * 60 * 1000;

/**
 * Floor on how often one address can be made to receive a confirmation email.
 * Turnstile and the per-IP limit both key on the sender; this one keys on the
 * victim, which is the only thing that stops the endpoint being used to
 * mailbomb a single inbox from many clients.
 */
export const RESEND_COOLDOWN_MS = 5 * 60 * 1000;

export async function findByEmail(db: D1Database, email: string): Promise<Subscriber | null> {
  return db.prepare("SELECT * FROM subscribers WHERE email = ?").bind(email).first<Subscriber>();
}

export async function findByConfirmationToken(
  db: D1Database,
  tokenHash: string,
): Promise<Subscriber | null> {
  return db
    .prepare("SELECT * FROM subscribers WHERE confirmation_token_hash = ?")
    .bind(tokenHash)
    .first<Subscriber>();
}

export async function findByUnsubscribeToken(
  db: D1Database,
  tokenHash: string,
): Promise<Subscriber | null> {
  return db
    .prepare("SELECT * FROM subscribers WHERE unsubscribe_token_hash = ?")
    .bind(tokenHash)
    .first<Subscriber>();
}

export interface PendingSignup {
  email: string;
  confirmationTokenHash: string;
  unsubscribeTokenHash: string;
  source: string;
  consentVersion: string;
  now: Date;
}

/**
 * Create or re-arm a pending signup.
 *
 * An address that already exists is reset to pending with fresh tokens, which
 * is what lets someone who unsubscribed come back — and it invalidates any
 * confirmation link from a previous attempt, so only the newest email works.
 * `created_at` is preserved, because it records first contact; a suppression
 * record has none, so it is set here.
 *
 * `unsubscribed_at` is deliberately left alone: until the fresh confirmation is
 * clicked, the suppression record still stands, and `deleteExpired` returns
 * the row to a bare suppression record if the link expires unused.
 */
export async function upsertPending(db: D1Database, signup: PendingSignup): Promise<void> {
  const timestamp = signup.now.toISOString();
  const expiresAt = new Date(signup.now.getTime() + CONFIRMATION_TTL_MS).toISOString();

  await db
    .prepare(
      `INSERT INTO subscribers (
         email, status, created_at, confirmation_token_hash, confirmation_sent_at,
         confirmation_expires_at, unsubscribe_token_hash, source, consent_version
       ) VALUES (?, 'pending', ?, ?, ?, ?, ?, ?, ?)
       ON CONFLICT(email) DO UPDATE SET
         status = 'pending',
         created_at = COALESCE(subscribers.created_at, excluded.created_at),
         confirmation_token_hash = excluded.confirmation_token_hash,
         confirmation_sent_at = excluded.confirmation_sent_at,
         confirmation_expires_at = excluded.confirmation_expires_at,
         unsubscribe_token_hash = excluded.unsubscribe_token_hash,
         source = excluded.source,
         consent_version = excluded.consent_version`,
    )
    .bind(
      signup.email,
      timestamp,
      signup.confirmationTokenHash,
      timestamp,
      expiresAt,
      signup.unsubscribeTokenHash,
      signup.source,
      signup.consentVersion,
    )
    .run();
}

/**
 * Release the resend cooldown after a failed send. Matching on the token hash
 * written by that attempt means a concurrent attempt that minted a newer token
 * is never cleared.
 */
export async function clearConfirmationSent(
  db: D1Database,
  email: string,
  tokenHash: string,
): Promise<void> {
  await db
    .prepare(
      `UPDATE subscribers SET confirmation_sent_at = NULL
        WHERE email = ? AND confirmation_token_hash = ?`,
    )
    .bind(email, tokenHash)
    .run();
}

/**
 * Burn the confirmation token as part of the same statement that confirms, so
 * two clicks racing each other cannot both succeed. `unsubscribed_at` is
 * cleared because a resubscribe that reaches this point has re-consented.
 */
export async function confirm(db: D1Database, tokenHash: string, now: Date): Promise<boolean> {
  const result = await db
    .prepare(
      `UPDATE subscribers
          SET status = 'confirmed',
              confirmed_at = ?,
              unsubscribed_at = NULL,
              confirmation_token_hash = NULL,
              confirmation_expires_at = NULL
        WHERE confirmation_token_hash = ?
          AND confirmation_expires_at > ?`,
    )
    .bind(now.toISOString(), tokenHash, now.toISOString())
    .run();

  return (result.meta.changes ?? 0) > 0;
}

/**
 * Reduce the row to a suppression record: the address and when it unsubscribed,
 * and nothing else. Every other column is nulled in the same statement that
 * matches the token, which is therefore gone afterwards, so a retry of the same
 * link finds nothing. The record exists so the address is not re-added or
 * re-mailed; `upsertPending` is the only way back, and it needs a fresh
 * confirmation.
 */
const SCRUB_TO_SUPPRESSION = `status = 'unsubscribed',
              created_at = NULL,
              confirmed_at = NULL,
              confirmation_token_hash = NULL,
              confirmation_sent_at = NULL,
              confirmation_expires_at = NULL,
              unsubscribe_token_hash = NULL,
              source = NULL,
              consent_version = NULL`;

export async function unsubscribe(db: D1Database, tokenHash: string, now: Date): Promise<boolean> {
  const result = await db
    .prepare(
      `UPDATE subscribers
          SET ${SCRUB_TO_SUPPRESSION},
              unsubscribed_at = ?
        WHERE unsubscribe_token_hash = ?`,
    )
    .bind(now.toISOString(), tokenHash)
    .run();

  return (result.meta.changes ?? 0) > 0;
}

/**
 * Expire unconfirmed signups whose confirmation link has run out, which is what
 * the privacy policy promises. A pending row with no prior unsubscribe is
 * deleted; one that was re-armed from a suppression record goes back to that
 * bare record instead, so the address stays suppressed. Returns how many rows
 * were deleted. ISO strings compare correctly as text, which the confirm query
 * already relies on.
 */
export async function deleteExpired(db: D1Database, now: Date): Promise<number> {
  const cutoff = now.toISOString();
  const [deleted] = await db.batch([
    db
      .prepare(
        `DELETE FROM subscribers
          WHERE status = 'pending'
            AND unsubscribed_at IS NULL
            AND confirmation_expires_at <= ?`,
      )
      .bind(cutoff),
    db
      .prepare(
        `UPDATE subscribers
            SET ${SCRUB_TO_SUPPRESSION}
          WHERE status = 'pending'
            AND unsubscribed_at IS NOT NULL
            AND confirmation_expires_at <= ?`,
      )
      .bind(cutoff),
  ]);

  return deleted?.meta.changes ?? 0;
}

/** True when this address was last emailed recently enough to skip a resend. */
export function isWithinResendCooldown(subscriber: Subscriber, now: Date): boolean {
  if (!subscriber.confirmation_sent_at) return false;
  const sentAt = Date.parse(subscriber.confirmation_sent_at);
  if (Number.isNaN(sentAt)) return false;
  return now.getTime() - sentAt < RESEND_COOLDOWN_MS;
}
