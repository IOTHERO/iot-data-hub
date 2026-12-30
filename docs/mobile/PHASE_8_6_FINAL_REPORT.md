# Phase 8.6 — Final report (release preparation)

## 1. Executive summary

Phase 8.6 produced a **file-level manifest**, **Release A / B split**, **migration dependency analysis**, **CI plans**, and **risk register** for the IOT HERO work sitting on branch `platform` at **`ee3b37e` + large uncommitted delta**. No git staging, commits, pushes, or remote CI were performed.

**Readiness:** **Not release-ready** until (1) category **C** and **E** paths are excluded or approved, (2) shared files are committed with **precise hunks**, (3) **authorized push** + **fresh** `ci.yml` and `mobile.yml` on the release SHA(s).

**Recommendation:** one **combined A+B** hub-api release to `platform` (or `master` via PR) in **two logical commits**; keep **firmware/hardware (C)** on a separate branch/PR.

## 2. Repository state

| Item | Value |
|------|--------|
| Branch | `platform` (*) |
| HEAD | `ee3b37e` |
| Changed paths | ~158 (106 M, 52 U incl. `.phase85/`) |
| Remote CI valid for this tree | **No** |
| Phase 8.5 validation | Local pytest + live API on disposable DB |

## 3. File classification summary

| Category | Meaning | Approx. paths |
|----------|---------|----------------|
| **A** | IOT HERO customer platform | ~70 |
| **B** | Push subsystem | ~15 |
| **C** | Unrelated firmware/hardware/sim | ~55 |
| **D** | Shared multi-release | ~12 |
| **E** | Approval required | ~20 |
| **X** | Do not commit (`.phase85/`) | 1 tree |

Detail: `PHASE_8_6_RELEASE_MANIFEST.md`.

## 4. Proposed release split

- **Release A** — Customer Web hero, Flutter `lib/hero/`, telemetry/unified alarms/SSE backend, **0025**, Phase 7/8 tests, `docs/mobile` + `docs/backend`.
- **Release B** — **0026**, push API/delivery/store, Flutter `push.dart`, push tests, E2E script push steps.
- **Excluded** — TiTi/ESP32 firmware, hardware docs, spool/sign/provision, most simulator/platform test deltas.

Split: `PHASE_8_6_RELEASE_SPLIT.md`.

## 5. Migration dependency analysis

- **A requires 0025** — Yes.
- **B requires 0026** — Yes.
- **Order:** 0025 → 0026; rollback 0026 then 0025.
- **B without A:** Technically OK for push-only API; product-incomplete.
- **A without B:** OK with push code/migration omitted.
- **Combined deploy:** Safest.

Detail: `PHASE_8_6_DEPENDENCY_AUDIT.md`.

## 6. Release risks

| Risk | Level | Mitigation |
|------|-------|------------|
| Accidental `git add -A` includes firmware (C) | **HIGH** | Stage only manifest paths; dual PR |
| `app.py` / `services.py` / `postgres.py` partial mismatch | **HIGH** | `git add -p`; combined A+B test |
| Deploy hub without 0025 but with A code | **HIGH** | Migrate before start; CI db tests |
| Deploy push without `HUB_DATA_KEY` | **MEDIUM** | Ops checklist; API returns invalid |
| FCM not configured — push never delivers | **MEDIUM** | Document CONDITIONAL; `no_provider` status |
| i18n drift fails `mobile.yml` | **MEDIUM** | `cmp` before push |
| `requirements.lock` drift | **MEDIUM** | `lock.py --check` on Windows CI |
| SSE refetch-only — missed events | **MEDIUM** | Documented; not a regression |
| Unrelated ingest/MQTT changes (E) break CI | **HIGH** | Exclude or separate PR |
| Using old CI run as evidence | **HIGH** | New SHA + new run IDs only |
| Token cross-account registration | **LOW** | Covered by `test_push_tokens.py` |

## 7. CI execution plan

Post-authorization:

1. Push to `origin/platform` (or PR branch).
2. `gh workflow run ci.yml` + `gh workflow run mobile.yml` (or wait for path triggers).
3. Record SHA, run URLs, conclusions.
4. Optional local: commands in `PHASE_8_6_CI_PLAN.md`.

**Not executed in 8.6.**

## 8. Exact commands per release

See **Suggested commit commands** in `PHASE_8_6_CI_PLAN.md` (Commit 1 = A, Commit 2 = B, then push + `gh workflow run`).

Windows hub-api tip: prefer `python -m backend.server` over `hub-api.exe` if exit 1 with no log.

## 9. Files requiring explicit user approval

From manifest section **Approval required**:

- All **firmware/** and **docs/hardware/** changes
- `hub/spool.py`, `hub/models.py`, `hub/provision.py`, `hub/firmware_sign.py`
- `backend/hub_relay.py`, `ingest.py`, `mqtt_ingest.py`, `api/platform.py`
- Phase 6/5.1 tests and `simulators/platform_mqtt_loadtest.py`
- `backend/hero_rpc.py`, `requirements.lock`, `tests/fixtures/`
- Shared: `backend/app.py`, `backend/services.py`, `hub/storage/postgres.py`

## 10. Readiness assessment

| Gate | Status |
|------|--------|
| Scope documented | **PASS** |
| Split defined | **PASS** |
| Migration deps understood | **PASS** |
| CI plan written | **PASS** |
| Unrelated work isolated | **CONDITIONAL** — relies on discipline at stage time |
| Code on `origin` with CI green | **NOT READY** |
| Production readiness | **NOT READY** |

---

**Phase 8.6 complete.** Awaiting explicit authorization to stage, commit, push, and run CI. Do not start Phase 9.