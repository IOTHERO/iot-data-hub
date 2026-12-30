-- 0025: Phase 7 telemetry thresholds, lifecycle alarms, device events, state history,
-- persistent telemetry msg_id dedup. Rollback: db/migrations/down/0025_telemetry_alarms_events.sql.

CREATE TABLE device_telemetry_config (
    device_id          text PRIMARY KEY REFERENCES devices (device_id) ON UPDATE CASCADE,
    report_interval_s  integer CHECK (report_interval_s IS NULL OR report_interval_s >= 1),
    threshold_legacy   jsonb,
    updated_at         timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE telemetry_thresholds (
    threshold_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id          text NOT NULL REFERENCES devices (device_id) ON UPDATE CASCADE,
    parameter_key      text NOT NULL CHECK (parameter_key ~ '^[a-z][a-z0-9_]{0,63}$'),
    enabled            boolean NOT NULL DEFAULT true,
    priority           smallint NOT NULL DEFAULT 100 CHECK (priority BETWEEN 0 AND 999),
    condition_type     text NOT NULL CHECK (condition_type IN (
        'upper', 'lower', 'equals', 'greater', 'less', 'in_range', 'out_range', 'digital')),
    upper_bound        double precision,
    lower_bound        double precision,
    digital_equals     boolean,
    duration_s         integer NOT NULL DEFAULT 0 CHECK (duration_s >= 0),
    hysteresis         double precision NOT NULL DEFAULT 0 CHECK (hysteresis >= 0),
    severity           text NOT NULL DEFAULT 'warning'
                       CHECK (severity IN ('info', 'warning', 'major', 'critical')),
    description        text,
    metadata           jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at         timestamptz NOT NULL DEFAULT now(),
    updated_at         timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX telemetry_thresholds_device_idx ON telemetry_thresholds (device_id, parameter_key);

CREATE TABLE telemetry_alarms (
    alarm_id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id          text NOT NULL REFERENCES devices (device_id) ON UPDATE CASCADE,
    parameter_key      text NOT NULL,
    threshold_id       bigint REFERENCES telemetry_thresholds (threshold_id) ON DELETE SET NULL,
    alarm_type         text NOT NULL,
    severity           text NOT NULL CHECK (severity IN ('info', 'warning', 'major', 'critical')),
    state              text NOT NULL CHECK (state IN ('ACTIVE', 'ACKNOWLEDGED', 'RESOLVED', 'CLOSED')),
    triggering_value   text,
    threshold_value    text,
    triggered_at       timestamptz NOT NULL,
    acknowledged_at    timestamptz,
    acknowledged_by    integer REFERENCES users (user_id),
    resolved_at        timestamptz,
    closed_at          timestamptz,
    description        text,
    metadata           jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE UNIQUE INDEX telemetry_alarms_open_uq ON telemetry_alarms (device_id, parameter_key, threshold_id)
    WHERE state IN ('ACTIVE', 'ACKNOWLEDGED');
CREATE INDEX telemetry_alarms_device_ts_idx ON telemetry_alarms (device_id, triggered_at DESC);
CREATE INDEX telemetry_alarms_state_idx ON telemetry_alarms (state, triggered_at DESC);

CREATE TABLE device_events (
    event_id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_type         text NOT NULL,
    device_id          text REFERENCES devices (device_id) ON UPDATE CASCADE,
    hub_id             text,
    ts                 timestamptz NOT NULL DEFAULT now(),
    source             text NOT NULL DEFAULT 'hub',
    severity           text NOT NULL DEFAULT 'info'
                       CHECK (severity IN ('info', 'warning', 'major', 'critical')),
    description        text NOT NULL,
    metadata           jsonb NOT NULL DEFAULT '{}'::jsonb,
    correlation_id     text
);
CREATE INDEX device_events_ts_idx ON device_events (ts DESC);
CREATE INDEX device_events_device_ts_idx ON device_events (device_id, ts DESC)
    WHERE device_id IS NOT NULL;
CREATE INDEX device_events_type_ts_idx ON device_events (event_type, ts DESC);

CREATE TABLE device_state_history (
    id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    device_id          text NOT NULL REFERENCES devices (device_id) ON UPDATE CASCADE,
    state_kind         text NOT NULL CHECK (state_kind IN (
        'online', 'input', 'relay', 'config', 'communication')),
    parameter_key      text,
    old_value          text,
    new_value          text,
    ts                 timestamptz NOT NULL DEFAULT now(),
    metadata           jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX device_state_history_device_ts_idx ON device_state_history (device_id, ts DESC);

CREATE TABLE telemetry_msg_dedup (
    device_id          text NOT NULL REFERENCES devices (device_id) ON UPDATE CASCADE,
    msg_id             text NOT NULL CHECK (length(msg_id) BETWEEN 1 AND 128),
    seen_at            timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (device_id, msg_id)
);
CREATE INDEX telemetry_msg_dedup_seen_idx ON telemetry_msg_dedup (seen_at);

ALTER TABLE auth_audit DROP CONSTRAINT auth_audit_event_check;
ALTER TABLE auth_audit ADD CONSTRAINT auth_audit_event_check CHECK (event IN (
    'login_ok', 'login_failed', 'login_throttled', 'logout', 'locked', 'unlocked',
    'password_changed', 'password_expired', 'user_created', 'user_updated', 'user_disabled',
    'role_granted', 'role_revoked', 'session_revoked', 'session_expired', 'alarm_acked',
    'alarm_shelved', 'alarm_unshelved', 'write_confirmed', 'write_rejected', 'config_changed',
    'schedule_created', 'schedule_updated', 'schedule_deleted', 'opcua_login', 'mfa_enabled',
    'mfa_disabled', 'mfa_failed', 'mfa_reset', 'network_denied', 'roles_synced',
    'directory_unavailable', 'config_restored', 'maintenance_recorded',
    'organization_created', 'organization_updated', 'product_saved', 'product_version_saved',
    'product_version_published', 'devices_registered', 'platform_device_updated',
    'account_signup', 'email_verified', 'password_reset_requested', 'password_reset',
    'invitation_created', 'invitation_accepted', 'invitation_revoked', 'member_removed',
    'device_shared', 'device_share_revoked', 'account_throttled',
    'claim_codes_issued', 'device_claimed', 'claim_failed', 'device_released',
    'device_transfer_started', 'device_reset', 'child_device_added', 'child_device_removed',
    'device_auth_failed', 'automation_saved', 'automation_deleted', 'scene_saved',
    'scene_deleted', 'scene_run', 'holiday_saved', 'holiday_deleted',
    'devices_upgraded', 'firmware_released',
    'firmware_withdrawn', 'firmware_rollout',
    'account_deleted', 'home_created', 'home_updated', 'ticket_opened', 'ticket_updated',
    'plan_changed', 'branding_saved', 'sms_settings_saved', 'group_saved',
    'contact_saved', 'contact_deleted', 'sms_pin_set', 'sms_command', 'sms_command_refused',
    'level_saved', 'level_deleted', 'member_role_changed',
    'local_keys_fetched', 'local_key_rotated', 'local_commands_reported',
    'security_alert_seen', 'security_alerts_cleared', 'rf_remote_saved', 'rf_remote_deleted',
    'rf_key_learnt',
    'security_mode_changed', 'member_phone_set',
    'threshold_created', 'threshold_updated', 'threshold_deleted',
    'telemetry_alarm_acknowledged', 'telemetry_alarm_resolved', 'telemetry_alarm_closed'));