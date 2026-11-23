-- An unsubscribe now keeps only the address and when it unsubscribed, as a
-- suppression record, so created_at and consent_version must be able to be NULL.
-- SQLite cannot drop a NOT NULL constraint in place, so the table is rebuilt.

CREATE TABLE subscribers_new (
    email TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT,
    confirmed_at TEXT,
    unsubscribed_at TEXT,
    confirmation_token_hash TEXT,
    confirmation_sent_at TEXT,
    confirmation_expires_at TEXT,
    unsubscribe_token_hash TEXT,
    source TEXT,
    consent_version TEXT
);

INSERT INTO subscribers_new
SELECT
    email, status, created_at, confirmed_at, unsubscribed_at,
    confirmation_token_hash, confirmation_sent_at, confirmation_expires_at,
    unsubscribe_token_hash, source, consent_version
FROM subscribers;

-- An address that unsubscribed before this migration still carries the full
-- record the old unsubscribe kept. Reduce it to the same suppression record a
-- new unsubscribe leaves; the daily purge only looks at pending rows, so
-- nothing else would ever scrub these.
UPDATE subscribers_new
SET created_at = NULL,
    confirmed_at = NULL,
    confirmation_token_hash = NULL,
    confirmation_sent_at = NULL,
    confirmation_expires_at = NULL,
    unsubscribe_token_hash = NULL,
    source = NULL,
    consent_version = NULL
WHERE status = 'unsubscribed';

DROP TABLE subscribers;

ALTER TABLE subscribers_new RENAME TO subscribers;

CREATE INDEX idx_subscribers_status
ON subscribers(status);

CREATE UNIQUE INDEX idx_subscribers_confirmation_token
ON subscribers(confirmation_token_hash)
WHERE confirmation_token_hash IS NOT NULL;

CREATE UNIQUE INDEX idx_subscribers_unsubscribe_token
ON subscribers(unsubscribe_token_hash)
WHERE unsubscribe_token_hash IS NOT NULL;
