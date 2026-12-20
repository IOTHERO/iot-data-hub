-- 0026: Mobile/web push tokens, user preferences, and delivery log (Phase 8.4).
-- Rollback: db/migrations/down/0026_push_notifications.sql.

CREATE TABLE push_user_preferences (
    user_id     integer PRIMARY KEY REFERENCES users (user_id) ON DELETE CASCADE,
    preferences jsonb NOT NULL DEFAULT '{}'::jsonb,
    updated_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE push_device_tokens (
    token_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id       integer NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    platform      text NOT NULL CHECK (platform IN ('android', 'ios', 'web')),
    token_hash    text NOT NULL,
    token_sealed  text NOT NULL,
    device_label  text,
    preferences   jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now(),
    last_seen_at  timestamptz NOT NULL DEFAULT now(),
    revoked_at    timestamptz
);

CREATE UNIQUE INDEX push_device_tokens_active_hash
    ON push_device_tokens (user_id, token_hash)
    WHERE revoked_at IS NULL;

CREATE INDEX push_device_tokens_user_active
    ON push_device_tokens (user_id)
    WHERE revoked_at IS NULL;

CREATE TABLE push_delivery_log (
    delivery_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id     integer NOT NULL REFERENCES users (user_id) ON DELETE CASCADE,
    token_id    bigint REFERENCES push_device_tokens (token_id) ON DELETE SET NULL,
    category    text NOT NULL,
    dedupe_key  text,
    status      text NOT NULL CHECK (status IN (
        'queued', 'sent', 'failed', 'skipped', 'invalid_token', 'no_provider')),
    attempt     smallint NOT NULL DEFAULT 1 CHECK (attempt BETWEEN 1 AND 5),
    error       text,
    payload     jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX push_delivery_log_dedupe_sent
    ON push_delivery_log (dedupe_key)
    WHERE dedupe_key IS NOT NULL AND status = 'sent';

CREATE INDEX push_delivery_log_user_created
    ON push_delivery_log (user_id, created_at DESC);