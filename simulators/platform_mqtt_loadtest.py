"""MQTT load and soak test for the platform ingest path (real hub, PostgreSQL, MqttIngest).

This measures behaviour on **this machine** with an embedded MQTT broker and simulated
devices in worker processes. It is not a production capacity certificate.

    python -m simulators.platform_mqtt_loadtest --register 200 --devices 40 --period 0.5 \\
        --seconds 120 --hero-fraction 0.25

Metrics: concurrent MQTT sessions, messages per second, HTTP-equivalent ingest latency
(device send to accepted sample), hub CPU and RAM, rows written to ``samples``, ingest
drops and auth failures, and duplicate ``msg_id`` refusals when enabled.
"""

from __future__ import annotations

import argparse
import asyncio
import concurrent.futures
import csv
import io
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import aiomqtt

from backend.mqtt_ingest import MqttIngest
from backend.rbac import Principal
from backend.security import hash_password
from backend.services import Services
from backend.settings import Settings
from hub.config_loader import load_config
from hub.models import Broker
from hub.platform.devices import ProductIn
from hub.platform.template import ProductTemplate
from hub.runtime import Hub, run
from hub.storage.migrate import migrate
from hub.storage.postgres import PostgresStore
from simulators.mqtt_sim import EmbeddedBroker


def template() -> dict[str, Any]:
    tags = [{"key": f"relay_{i}", "kind": "digital_output", "display_name": {"en": f"R{i}"},
             "data_type": "bool", "access": "read_write"} for i in range(1, 5)]
    tags += [{"key": f"input_{i}", "kind": "digital_input", "display_name": {"en": f"I{i}"},
              "data_type": "bool"} for i in range(1, 5)]
    tags += [{"key": k, "kind": "analog_input", "display_name": {"en": k},
              "data_type": "float32", "unit": u} for k, u in (("power", "kW"),
                                                               ("voltage", "V"))]
    return {"tags": tags, "bindings": {"native": {"connection": {"stale_after_s": 120},
                                                  "tags": {t["key"]: {} for t in tags}}}}


def _hero_key(device_id: str, i: int) -> str:
    if i % 4 == 0:
        return f"{device_id}_sensors_digital_{1 + (i % 4)}"
    if i % 4 == 1:
        return f"{device_id}_sensors_analog_{1}"
    if i % 4 == 2:
        return f"{device_id}_relay_2"
    return "power"


async def _setup(args: argparse.Namespace) -> tuple[dict[str, Any], Any]:
    import psutil

    proc = psutil.Process()
    data = Path(tempfile.mkdtemp(prefix="hub-mqtt-load-"))
    server = None
    url = args.database_url
    if url is None:
        import pgserver

        server = pgserver.get_server(str(data / "db"), cleanup_mode="delete")
        url = server.get_uri()
    migrate(url)
    (data / "config" / "devices").mkdir(parents=True)
    report = load_config(data / "config", env={})
    settings = Settings.model_validate({
        "jwt_secret": "l" * 40, "control_enabled": True, "config_dir": data / "config",
        "frontend_dir": None, "app_dir": None, "spool_dir": None,
        "rate_limit_per_min": 100_000, "device_msg_rate": 0})
    store = PostgresStore(url, max_size=10)
    await store.open()
    hub = Hub(report, store=store, flush_interval_s=0.5)
    svc = Services.build(settings, report, store, hub)
    broker = EmbeddedBroker()
    await broker.__aenter__()
    svc.ingest.mqtt = MqttIngest(svc.ingest, Broker(broker_id="platform", host=broker.host,
                                                    port=broker.port, keepalive_s=60))
    await svc.start()
    for _ in range(50):
        if svc.ingest.mqtt.connected:
            break
        await asyncio.sleep(0.1)
    p = store.platform
    await p.create_organization("maker", "Maker", "manufacturer")
    product = await p.create_product({"maker"}, "maker", ProductIn(
        code="MQTT-LOAD", name="MQTT load", identifier_pattern="ML-{000000}"), None)
    await p.save_draft({"maker"}, product.product_id,
                       ProductTemplate.model_validate(template()), None, None)
    await p.publish({"maker"}, product.product_id, 1, None)
    t0 = time.perf_counter()
    done = 0
    while done < args.register:
        n = min(10_000, args.register - done)
        entries = [(f"ML-{i:06d}", None) for i in range(done + 1, done + n + 1)]
        await p.register_devices({"maker"}, product.product_id, 1, protocol="native",
                                 entries=entries, batch=None, warranty_months=None,
                                 connection={}, options={}, enabled=False, user_id=None)
        done += n
    register_s = round(time.perf_counter() - t0, 2)
    admin = await store.create_user("load.admin", "Load", hash_password("Load-Pass-2026"),
                                    must_change_password=False)
    await store.grant_role(admin.user_id, "admin", None, None, None)
    principal = Principal(user=admin, session_id=None,
                          grants=tuple(await store.grants(admin.user_id)),
                          role_permissions=await store.role_permissions())
    rows = list(csv.DictReader(io.StringIO(await svc.claims.labels(
        principal, product.product_id, device_ids=None, batch=None, credentials=True,
        client_addr=None))))
    senders = rows[:args.devices]
    for r in senders:
        _, model = await p.update_device(None, r["device_id"], enabled=True)
        await hub.apply_platform_device(r["device_id"], model)
    ctx = {
        "proc": proc, "svc": svc, "hub": hub, "store": store, "broker": broker, "server": server,
        "senders": senders, "register_s": register_s, "data": data,
    }
    return ctx, args


async def _finish(ctx: dict[str, Any], parts: list[tuple[list[float], dict[str, int]]],
                  wall: float, cpu0: Any, cpu1: Any) -> dict[str, Any]:
    svc, hub, store = ctx["svc"], ctx["hub"], ctx["store"]
    latencies = [x for part in parts for x in part[0]]
    errors: dict[str, int] = {}
    for _, errs in parts:
        for k, v in errs.items():
            errors[k] = errors.get(k, 0) + v
    await asyncio.sleep(2)
    await hub.flush()
    async with store._conn() as conn:
        stored = (await (await conn.execute(
            "SELECT count(*) AS n FROM samples s JOIN tags t USING (tag_id) JOIN devices d "
            "USING (device_id) WHERE d.source='platform'")).fetchone())["n"]
        db_ms = time.perf_counter()
        await conn.execute("SELECT 1")
        ping_ms = (time.perf_counter() - db_ms) * 1000
    lat = sorted(latencies)

    def pct(q: float) -> float:
        return round(lat[min(len(lat) - 1, int(q * len(lat)))] * 1000, 1) if lat else 0.0

    ingest = svc.ingest
    mqtt = ingest.mqtt
    hist = hub.history
    received = hub.stats.samples_received
    filtered = hub.stats.samples_filtered
    written = hub.stats.samples_written
    reconciled_ok = received == filtered + hist.passed
    return {
        "environment": "developer workstation, embedded broker, pgserver",
        "not_production": True,
        "devices_registered": len(ctx["senders"]),
        "concurrent_mqtt_sessions": len(ctx["senders"]),
        "register_s": ctx["register_s"],
        "duration_s": round(wall, 2),
        "messages_ok": len(lat),
        "messages_per_s": round(len(lat) / wall, 2) if wall else 0,
        "errors": errors,
        "latency_ms": {
            "client_publish": {
                "p50": pct(0.50), "p95": pct(0.95), "p99": pct(0.99),
                "max": round(lat[-1] * 1000, 1) if lat else 0.0,
                "mean": round(statistics.mean(lat) * 1000, 1) if lat else 0.0,
                "note": "time for aiomqtt Client.publish to return; not broker-to-database",
            },
        },
        "samples_received": received,
        "samples_filtered": filtered,
        "samples_written_counter": written,
        "samples_stored_db": stored,
        "samples_dropped": hub.stats.samples_dropped,
        "write_errors": hub.stats.write_errors,
        "ingest_counters": ingest.counters,
        "mqtt_counters": mqtt.counters if mqtt else {},
        "native_driver_counters": _native_counters(hub),
        "telemetry_reconciliation": {
            "hub_samples_received": received,
            "history_filter_rejected": filtered,
            "history_filter_passed": hist.passed,
            "hub_equation_ok": reconciled_ok,
            "hub_equation": "samples_received == samples_filtered + history.passed",
            "written_counter_vs_db_rows": written - stored,
            "written_counter_note": "write_samples returns batch size; DB ON CONFLICT "
                                    "(tag_id, ts) may insert fewer rows",
            "ingest_telemetry_messages": ingest.counters.get("telemetry", 0),
            "ingest_telemetry_deduped": ingest.counters.get("telemetry_deduped", 0),
            "mqtt_messages_total": (mqtt.counters.get("messages", 0) if mqtt else 0),
            "mqtt_dropped": (mqtt.counters.get("dropped", 0) if mqtt else 0),
            "explained_non_storage_deadband": filtered,
            "hub_buffered_after_flush": hub.stats.buffered,
            "passed_vs_written_delta": hist.passed - written,
            "unexplained_hub_loss_after_flush": max(
                0, received - filtered - written - hub.stats.samples_dropped),
        },
        "memory_mb": round(ctx["proc"].memory_info().rss / 2**20, 1),
        "cpu_percent_of_one_core": round(100 * ((cpu1.user + cpu1.system)
                                                  - (cpu0.user + cpu0.system)) / wall, 1),
        "db_ping_ms": round(ping_ms, 2),
    }


def _native_counters(hub: Hub) -> dict[str, int]:
    out: dict[str, int] = {}
    for driver in hub.drivers.values():
        if hasattr(driver, "counters"):
            for key, val in driver.counters.items():
                out[key] = out.get(key, 0) + int(val)
    return out


async def _latency_probe(ctx: dict[str, Any], probes: int = 40) -> dict[str, Any]:
    """Publish-to-live-cache latency in the hub process (not broker timestamps)."""
    hub, broker = ctx["hub"], ctx["broker"]
    row = ctx["senders"][0]
    device_id, secret = row["device_id"], row["device_secret"]
    path = f"platform.devices.{device_id}.power"
    latencies: list[float] = []
    async with aiomqtt.Client(broker.host, broker.port, username=device_id, password=secret,
                              identifier="load-probe") as client:
        for i in range(probes):
            value = 70.0 + i * 0.01
            t0 = time.perf_counter()
            await client.publish(f"d/{device_id}/telemetry",
                                 json.dumps({"values": {"power": value}}), qos=1)
            deadline = t0 + 3.0
            while time.perf_counter() < deadline:
                sample = hub.latest.get(path)
                if sample is not None and sample.value == value:
                    latencies.append(time.perf_counter() - t0)
                    break
                await asyncio.sleep(0.002)
    await hub.flush()
    db_lat: list[float] = []
    latest = await ctx["store"].latest([path])
    lat_sorted = sorted(latencies)

    def lpct(q: float) -> float:
        return round(lat_sorted[min(len(lat_sorted) - 1, int(q * len(lat_sorted)))] * 1000, 1)

    return {
        "probes": probes,
        "publish_to_live_cache_ms": {
            "p50": lpct(0.50), "p95": lpct(0.95), "p99": lpct(0.99),
            "max": round(lat_sorted[-1] * 1000, 1) if lat_sorted else None,
            "samples": len(lat_sorted),
        },
        "broker_reception_timestamp": "not instrumented (embedded broker)",
        "db_persist_timestamp": "see tag_latest.received_at after flush; not correlated "
                                "per probe in soak run",
        "tag_latest_received_at": latest[0].received_at.isoformat() if latest else None,
        "db_persist_ms_from_probe": db_lat,
    }


async def _devices(broker_host: str, broker_port: int, rows: list[dict[str, str]],
                   period: float, seconds: float, hero_fraction: float,
                   dedupe: bool) -> tuple[list[float], dict[str, int]]:
    latencies: list[float] = []
    errors: dict[str, int] = {}
    stop_at = time.perf_counter() + seconds
    hero_n = int(len(rows) * hero_fraction)

    async def device(row: dict[str, str], k: int) -> None:
        device_id = row["device_id"]
        secret = row["device_secret"]
        use_hero = k < hero_n
        base = f"d/{device_id}"
        hero = f"v1/device/{device_id}"
        i = 0
        try:
            async with aiomqtt.Client(broker_host, broker_port, username=device_id,
                                      password=secret,
                                      identifier=f"load-{device_id[:12]}") as client:
                await client.publish(f"{base}/state",
                                     json.dumps({"state": "online"}), qos=1)
                await asyncio.sleep(period * k / max(1, len(rows)))
                while time.perf_counter() < stop_at:
                    i += 1
                    if use_hero and i % 3 == 0:
                        key = _hero_key(device_id, i)
                        body = {key: (i % 2 == 0) if "digital" in key else 1.0 + i % 10}
                        topic = f"{hero}/attributes"
                    else:
                        body = {"values": {
                            "relay_1": i % 2 == 0, "input_2": i % 3 == 0,
                            "power": 1.5 + (i % 20) / 10, "voltage": 228 + i % 5}}
                        if dedupe:
                            body["msg_id"] = f"{device_id}-{i // 2}"
                        topic = f"{base}/telemetry"
                    t = time.perf_counter()
                    await client.publish(topic, json.dumps(body), qos=1)
                    latencies.append(time.perf_counter() - t)
                    await asyncio.sleep(max(0.0, period - (time.perf_counter() - t)))
        except Exception as exc:  # noqa: BLE001 - aggregate error label
            errors[type(exc).__name__] = errors.get(type(exc).__name__, 0) + 1

    await asyncio.gather(*(device(r, k) for k, r in enumerate(rows)))
    return latencies, errors


def _worker(host: str, port: int, rows: list[dict[str, str]], period: float, seconds: float,
            hero_fraction: float, dedupe: bool) -> tuple[list[float], dict[str, int]]:
    return run(_devices(host, port, rows, period, seconds, hero_fraction, dedupe))


async def main(args: argparse.Namespace) -> dict[str, Any]:
    ctx, args = await _setup(args)
    proc = ctx["proc"]
    broker = ctx["broker"]
    senders = ctx["senders"]
    cpu0 = proc.cpu_times()
    wall0 = time.perf_counter()
    groups = [senders[i::args.workers] for i in range(args.workers)]
    loop = asyncio.get_running_loop()
    # aiomqtt needs hub.runtime.run(); on Windows use threads (selector loop).
    executor_cls = (concurrent.futures.ThreadPoolExecutor if sys.platform == "win32"
                    else concurrent.futures.ProcessPoolExecutor)
    with executor_cls(args.workers) as pool:
        parts = await asyncio.gather(*(loop.run_in_executor(
            pool, _worker, broker.host, broker.port, g, args.period, args.seconds,
            args.hero_fraction, args.dedupe) for g in groups if g))
    wall = time.perf_counter() - wall0
    cpu1 = proc.cpu_times()
    result = await _finish(ctx, parts, wall, cpu0, cpu1)
    result["ingest_latency"] = await _latency_probe(ctx)
    result["hero_fraction"] = args.hero_fraction
    result["dedupe_msg_id"] = args.dedupe
    await ctx["svc"].stop()
    await ctx["store"].close()
    await ctx["broker"].__aexit__(None, None, None)
    if ctx["server"] is not None:
        ctx["server"].cleanup()
    return result


def cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m simulators.platform_mqtt_loadtest")
    parser.add_argument("--register", type=int, default=200)
    parser.add_argument("--devices", type=int, default=40,
                        help="concurrent MQTT client sessions")
    parser.add_argument("--period", type=float, default=0.5)
    parser.add_argument("--seconds", type=float, default=120.0,
                        help="soak duration (24 h not run in CI; increase manually on a host)")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--hero-fraction", type=float, default=0.0,
                        help="fraction of devices that publish v1/device/.../attributes")
    parser.add_argument("--dedupe", action="store_true",
                        help="repeat msg_id on every second message")
    parser.add_argument("--database-url")
    parser.add_argument("--json", type=Path, help="write results here")
    args = parser.parse_args(argv)

    async def _run() -> dict[str, Any]:
        return await main(args)

    result = run(_run())
    text = json.dumps(result, indent=2)
    print(text)
    if args.json:
        args.json.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(cli())
