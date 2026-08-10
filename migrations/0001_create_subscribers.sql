-- Launch-notification list, double opt-in.
--
-- Only token *hashes* are stored. The raw token exists in exactly one place,
-- the link in the subscriber's email, so a dump of this table does not let
-- anyone confirm or unsubscribe an address they do not control.

CREATE TABLE subscribers (
    email TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL,
    confirmed_at TEXT,
    unsubscribed_at TEXT,
    confirmation_token_hash TEXT,
    -- Cleared on use, so a confirmation link works exactly once.
    confirmation_sent_at TEXT,
    confirmation_expires_at TEXT,
    unsubscribe_token_hash TEXT,
    source TEXT,
    consent_version TEXT NOT NULL
);

CREATE INDEX idx_subscribers_status
ON subscribers(status);

-- Both token lookups are by hash, and both are on the request path.
CREATE UNIQUE INDEX idx_subscribers_confirmation_token
ON subscribers(confirmation_token_hash)
WHERE confirmation_token_hash IS NOT NULL;

CREATE UNIQUE INDEX idx_subscribers_unsubscribe_token
ON subscribers(unsubscribe_token_hash)
WHERE unsubscribe_token_hash IS NOT NULL;
