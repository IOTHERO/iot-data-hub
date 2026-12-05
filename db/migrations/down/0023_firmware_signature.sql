-- Undo 0023_firmware_signature.
-- Refused while firmware releases exist (restore the backup instead).
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM firmware_releases) THEN
        RAISE EXCEPTION 'firmware releases exist; restore the pre-upgrade backup instead';
    END IF;
END $$;
ALTER TABLE firmware_releases DROP COLUMN signature;
