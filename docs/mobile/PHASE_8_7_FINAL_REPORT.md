# Phase 8.7 — Final report (controlled release execution)

## Executive summary

Phase 8.7 **stopped at the authorization gate**. The Phase 8.6 prompt does **not** constitute approval to stage, commit, push, or run GitHub Actions. **No git mutations** and **no remote CI** were performed. Pre-release checks confirm the tree still matches the 8.6 audit (`platform` @ `ee3b37e`, **158** paths). Local **21** pytest cases for Release A+B subsets **passed** on the working tree.

**Next step:** Peyman provides **explicit** authorization for Category E inclusions, Release A commit, Release B commit, push, and workflows — then 8.7 can be resumed or a follow-up session can execute the staged plan in `PHASE_8_6_CI_PLAN.md`.

## 1. Pre-release verification

| Item | Phase 8.6 | Phase 8.7 (now) |
|------|-----------|-----------------|
| Branch | `platform` | `platform` ✓ |
| HEAD | `ee3b37e` | `ee3b37e` ✓ |
| Path count | 158 | 158 ✓ |
| Manifest still valid | — | Yes (no re-audit required) |
| `.phase85/` excluded | Yes | Still untracked — exclude ✓ |
| Migration order | 0025 → 0026 | Unchanged ✓ |

## 2. Category E — individual review (default: **exclude** until approved)

| Path | Why ambiguous | A needs? | B needs? | If excluded | Recommendation |
|------|---------------|----------|----------|---------------|----------------|
| `backend/api/platform.py` | Mixes platform consumer API with `hero_rpc` imports | **Likely yes** — command lifecycle labels, history paths for hero | No | Hero commands/history API incomplete | **Approve for A** after diff review (~41 lines) |
| `backend/hero_rpc.py` | New; ties platform API to hero command views | **Yes** — imported by `platform.py` | No | Import error if platform.py ships | **Approve for A** with `platform.py` |
| `backend/hub_relay.py` | ESP32 hub MQTT relay | Unlikely for customer hero alone | No | No hero UI impact if platform devices use other paths | **Exclude** (separate platform PR) unless diff shows hero-only fix |
| `backend/ingest.py` | Native device ingest | Indirect | No | May break platform devices if paired with mqtt changes | **Exclude** unless platform release ships together |
| `backend/mqtt_ingest.py` | MQTT ingest | Same | No | Same | **Exclude** |
| `hub/history.py` | Retention / history storage | **Likely yes** for telemetry history retention (+18 lines) | No | Telemetry retention mismatch | **Approve for A** (Phase 7 retention) |
| `hub/maintenance.py` | Retention jobs | **Likely yes** (+33 lines) | No | DB retention for telemetry/events | **Approve for A** |
| `hub/models.py` | Global schema | **Likely yes** if telemetry models added (+18 lines) | No | Tests/models drift | **Approve for A** — verify with `tests/db` |
| `hub/drivers/modbus_tcp.py` | Driver | No for hero client | No | None for hero | **Exclude** |
| `hub/runtime.py` | Small hook | Review hunk | No | Unknown | **Defer** — inspect `git diff` before decision |
| `hub/netsec.py` | New security module | No | No | None for hero | **Exclude** with phase 5.1 PR |
| `tests/fixtures/telemetry_history_points.json` | Test data | **Yes** if history tests need it | No | Test skip/fail | **Approve for A** with telemetry tests |
| `tests/api/test_phase6_mqtt.py` | Phase 6 | No | No | — | **Exclude** |
| `tests/api/test_phase6_reliability.py` | Phase 6 | No | No | — | **Exclude** |
| `tests/hub/test_phase6_registry.py` | Phase 6 | No | No | — | **Exclude** |
| `tests/hub/test_hero_mqtt_acl.py` | ACL — hero vs platform | Maybe A | No | Coverage gap | **Defer** — approve only if mqtt hero ACL ships |
| `tests/hub/test_netsec.py` | netsec | No | No | — | **Exclude** with `hub/netsec.py` |
| `tests/hub/test_phase51_security.py` | Security phase | No | No | — | **Exclude** |
| `tests/drivers/test_http_json.py` | Driver | No | No | — | **Exclude** unless trivial dep fix |
| `tests/api/test_platform_pentest.py` | Pentest | No | No | — | **Exclude** (3-line delta) |
| `simulators/platform_mqtt_loadtest.py` | Loadtest | No | No | — | **Exclude** |
| `requirements.lock` | Lockfile (+2) | **Yes** if deps added for A/B | Same | CI lock check fail | **Approve** after `python scripts/lock.py --check` |
| `.claude/skills/.../schema-cheatsheet.md` | Skills | Only if `models.py` enums change | No | Skill drift | **Approve with A** if `hub/models.py` approved |

### Category E default for Release A (recommended bundle — **still needs your explicit “approve”**)

Include in A when you authorize:

`backend/hero_rpc.py`, `backend/api/platform.py`, `hub/history.py`, `hub/maintenance.py`, `hub/models.py`, `tests/fixtures/telemetry_history_points.json`, `requirements.lock`

Exclude from A unless you say otherwise:

`hub_relay.py`, `ingest.py`, `mqtt_ingest.py`, `netsec.py`, phase6/spool/security tests, `simulators/platform_mqtt_loadtest.py`

## 3. Commits and push

| Artifact | Status |
|----------|--------|
| Release A commit SHA | **None** |
| Release B commit SHA | **None** |
| Push to `origin` | **Not done** |
| CI | **Not run** |

## 4. Exclusions preserved

- All **Category C** firmware/hardware/simulator paths remain **uncommitted**
- **`.phase85/`** not staged
- **No** `git add -A`, reset, clean, stash, or force-push

## 5. Local test evidence

- **21 passed** — Release A+B pytest subset (2026-12-17, working tree @ `ee3b37e` + local changes)

## 6. Remaining limitations

- **FCM** real delivery — not configured
- **Web / Flutter UI E2E** — not executed
- **Fresh GitHub Actions** — blocked pending push authorization

## 7. Authorization checklist (user must reply explicitly)

Copy/confirm, for example:

1. “I approve Category E bundle for Release A: hero_rpc, platform.py, history, maintenance, models, fixtures, requirements.lock” (or list per file).
2. “I authorize Release A commit.”
3. “I authorize Release B commit.”
4. “I authorize push to origin/platform.”
5. “I authorize running ci.yml and mobile.yml on GitHub.”

Until then, Phase 8.7 execution is **complete with status: gated**.

---

Do not start Phase 9.