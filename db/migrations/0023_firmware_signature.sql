-- 0023_firmware_signature: the manufacturer's Ed25519 signature of a firmware image.
-- Rollback: db/migrations/down/0023_firmware_signature.sql.
--
-- SHA-256 says the bytes were not damaged. The signature says they came from the key the
-- hub holds (HUB_FIRMWARE_SIGNING_KEY). NULL is an older release, uploaded before signing
-- was configured; a device that has the public key refuses those.

ALTER TABLE firmware_releases ADD COLUMN signature text
    CHECK (signature IS NULL OR signature ~ '^[0-9a-f]{128}$');

GRANT SELECT (signature) ON firmware_releases TO hub_tenant;
