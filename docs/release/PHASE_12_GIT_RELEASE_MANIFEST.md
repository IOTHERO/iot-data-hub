# Phase 12 — Git Release Manifest

**Candidate:** `RC-12-2026-12-19` (successor to `RC-11-2026-12-19-platform-dirty`)  
**Base SHA:** `a4f380022519e3895035f943a873fc0e9c659d3c`  
**Branch:** `platform`  
**Push target:** `origin` → `https://github.com/cmuiran/iot-data-hub.git` branch **`platform`**  
**Final SHA:** `22ca775514304b836ef3cad6e78c8e40d954d803` (tip)  
**Baseline SHA:** `94ae9434b1cdc607cf082afc493a09e54fccb9dc`  
**Status:** **PUSHED** 2026-12-19

---

## 1. Delta vs Phase 11 inventory

| Metric | Phase 11 | Phase 12 (now) |
|--------|----------|----------------|
| Porcelain lines | 158 | **159** |
| Modified tracked | 111 | **113** (+`.gitignore`, +`ci.yml`) |
| Untracked paths | 47 | **46** top-level (+ expanded `docs/firmware/*` listing) |
| Diff stat | +3424/−535 | **+3429/−538** |

**Post–Phase 11 changes:** None to product logic; inventory reconciled; Phase 12 docs added after this manifest baseline.

---

## 2. Excluded paths (never `git add`)

| Category | Paths / patterns |
|----------|------------------|
| Local SAT / DB | `.phase85/`, `.phase811/` (gitignored) |
| Secrets | `.env`, `.env.*`, `**/google-services.json`, `*.jks`, `*.keystore`, `deploy/.env`, `deploy/ca/` |
| Artifacts | `**/*.apk`, `/release/*.zip`, `.pio/`, `mobile/build/` |
| Runtime | `pki/`, `backups/`, `spool/`, `.sim/`, `.venv/` |

**.phase85** and **.phase811** do not appear in `git status` — ignore rules **verified**.

---

## 3. Proposed inclusion (complete list)

### 3.1 Modified tracked (**113** files)

All paths from `git status` with prefix ` M ` (see stabilization report §2 or run `git diff --name-only HEAD`).

Notable groups: `firmware/esp32-hub/broker.cpp` (A1), `backend/services.py` (PushRouter hook), `mobile/` (FCM, AGP), `hub/spool.py`, `simulators/esp_hub.py`, `tests/api/conftest.py` (Modbus pool), `.gitignore`, `.github/workflows/ci.yml`.

### 3.2 Untracked — required product (**46** roots + nested docs)

| Class | Paths |
|-------|-------|
| Backend / hub | `backend/push_router.py`, `hub/firmware_cmd_queue.py`, `hub/netsec.py` |
| Customer web | `app/js/push_settings.js` |
| Mobile | `mobile/lib/core/fcm.dart`, `fcm_message.dart`, `push_navigation.dart`, `screens/push_settings.dart`, `test/fcm_message_test.dart`, `google-services.json.example` |
| Tests | `tests/api/test_modbus_connection_pool.py`, `test_phase6_*.py`, `test_push_router.py`, `tests/frontend/test_push_settings.py`, `tests/hub/test_*` (command, ACL, RPC, netsec, spool, phase51, phase6, rate limit), `tests/platform/test_esp_hub_cmd_inflight.py` |
| Sim / scripts | `simulators/platform_mqtt_loadtest.py`, `scripts/phase97_live_acceptance.py`, `phase102b_*.py`, `pytest_prefix.py` |
| Docs firmware | `docs/firmware/*.md` (12 files) |
| Docs mobile | `docs/mobile/FIREBASE_STAGING.md`, `PHASE_9_*.md`, `PHASE_10_*.md` |
| Docs release | `docs/release/*.md` (**21** files at P12 start; +Phase 12 deliverables) |

### 3.3 Operator review (low risk, include unless you object)

| Path | Note |
|------|------|
| `.claude/skills/add-device/references/schema-cheatsheet.md` | Skill reference; small M |

### 3.4 Uncertain — none blocking

No unrelated large binary or secret files detected in the proposed set.

---

## 4. Proposed staging strategy

**Recommended:** one release commit (squash) for traceability.

```powershell
# RUN ONLY AFTER EXPLICIT OPERATOR APPROVAL — from repo root
Set-Location "d:\Peyman Project\1405\Yaser Mahdiyan - IOT\0. OPC Server"

git add -u
git add app/js/push_settings.js backend/push_router.py hub/firmware_cmd_queue.py hub/netsec.py
git add docs/firmware docs/mobile/FIREBASE_STAGING.md docs/mobile/PHASE_*.md docs/release/
git add mobile/lib/core/fcm.dart mobile/lib/core/fcm_message.dart mobile/lib/core/push_navigation.dart
git add mobile/lib/screens/push_settings.dart mobile/test/fcm_message_test.dart
git add mobile/android/app/google-services.json.example
git add scripts/phase97_live_acceptance.py scripts/phase102b_api_evidence.py scripts/phase102b_post_ack.py scripts/pytest_prefix.py
git add simulators/platform_mqtt_loadtest.py
git add tests/api/test_modbus_connection_pool.py tests/api/test_phase6_mqtt.py tests/api/test_phase6_reliability.py tests/api/test_push_router.py
git add tests/frontend/test_push_settings.py
git add tests/hub/test_command_recovery.py tests/hub/test_hero_mqtt_acl.py tests/hub/test_hero_rpc_scope.py
git add tests/hub/test_netsec.py tests/hub/test_phase51_security.py tests/hub/test_phase6_registry.py
git add tests/hub/test_rate_limit_node_scope.py tests/hub/test_spool.py
git add tests/platform/test_esp_hub_cmd_inflight.py

git status   # verify: no .phase85, no .apk, no .env
```

---

## 5. Proposed commit message

```
IOT HERO release baseline: firmware cmd recovery, PushRouter, FCM, security tests, completion docs.

- ESP32 hub inflight MQTT/RS-485 commands (A1) + host/sim tests
- PushRouter, mobile FCM client, customer push settings
- Phase 6/8 platform security tests, netsec, spool, Modbus pool fix
- docs/release completion mission + Phase 11 traceability (gitignore, CI platform branch)
- AGP 9.1.1 for Flutter 3.50+

Local: check.py --quick 871 passed. Remote CI pending on this SHA.
```

---

## 6. Proposed push

```powershell
git push origin platform
```

**Expected workflows:** `ci` (full matrix), `mobile` (path filter: `mobile/**`, `app/i18n/**`).

---

## 7. Risks

| Risk | Mitigation |
|------|------------|
| Large firmware diff | Review in PR if policy requires |
| Flutter 3.47.9 CI vs 3.50 local | Monitor `mobile` job; bump pin if analyze fails |
| First full integration on GitHub | Ubuntu job is canonical for MC UDP |
| `disk` remote `D:\GIT\repos\opc-server.git` | Push to **`origin`** only unless operator directs otherwise |

---

## 8. Authorization record

| Step | Status | Actor | Time |
|------|--------|-------|------|
| Manifest prepared | **DONE** | Phase 12 agent | 2026-12-19 |
| Operator approval | **DONE** | Peyman | 2026-12-19 |
| `git commit` | **DONE** | `94ae943`, `22ca775` | — |
| `git push` | **DONE** | `origin/platform` | — |
| CI verified on final SHA | **DONE** | runs 50506152788, 50508832699, 50508829450 | — |