// Local mode: when the internet is down but the phone is on the home Wi-Fi, the Android app
// switches devices directly (hub.platform.local_sign: a one-time nonce from the device, the
// command signed with the device's local key). The page itself cannot reach the home network
// (a secure page may not call a plain-HTTP address in the house), so the Android shell lends
// a small bridge:
//
//   window.TiTiNative.request(id, method, url, bodyJson, timeoutMs)  -> window.__titiDone(id, status, text)
//   window.TiTiNative.discover(id, timeoutMs)                       -> window.__titiDone(id, 200, "[{device_id, host, port}]")
//   window.TiTiNative.hmac(keyBase64url, message)                   -> signature (base64url)
//
// Without the bridge (web, iPhone) only the last data is shown while offline (read-only).
// What the app shows offline comes from the last answers of the server, kept on the phone.

import { saved } from "./core.js";

const CACHED = [/^\/api\/auth\/me$/, /^\/api\/account\/organizations$/,
  /^\/api\/platform\/my\/(devices|views|summary)(\?.*)?$/];
const native = () => (typeof window !== "undefined" ? window.TiTiNative : undefined);
export const hasBridge = () => !!native();

// --- the bridge ---------------------------------------------------------------------------------

const calls = new Map();
let seq = 0;
if (typeof window !== "undefined") {
  window.__titiDone = (id, status, text) => {
    const done = calls.get(id);
    if (done) { calls.delete(id); done({ status, text }); }
  };
}

function bridge(method, args, timeoutMs) {
  return new Promise((resolve) => {
    const id = `c${++seq}`;
    calls.set(id, resolve);
    setTimeout(() => { if (calls.delete(id)) resolve({ status: 0, text: "" }); }, timeoutMs + 500);
    native()[method](id, ...args, timeoutMs);
  });
}

async function lan(method, url, body, timeoutMs = 3000) {
  const r = await bridge("request", [method, url, body === undefined ? "" : JSON.stringify(body)], timeoutMs);
  let data = {};
  try { data = r.text ? JSON.parse(r.text) : {}; } catch { /* not JSON */ }
  return { status: r.status, data };
}

// --- what the phone keeps -----------------------------------------------------------------------

function load(key, fallback) {
  try { return JSON.parse(saved.get(key) || "null") ?? fallback; } catch { return fallback; }
}

/** Called with every good answer of the server: the screens offline show the last ones. */
export function remember(method, path, data) {
  if (method === "GET" && CACHED.some((re) => re.test(path))) saved.set(`local.get:${path}`, JSON.stringify(data));
}

export function cached(path) { return load(`local.get:${path}`, undefined); }

/** The keys for the devices this phone may switch locally (fetched whenever online). */
export async function refreshKeys(api) {
  if (!hasBridge()) return;
  try {
    const r = await api("GET", "/api/platform/my/local-keys");
    saved.set("local.keys", JSON.stringify(r.devices || []));
  } catch { /* keep the old ones until the server answers */ }
}

const keyOf = (deviceId) => load("local.keys", []).find((k) => k.device_id === deviceId) || null;

let found = null;            // device_id -> "host:port" from mDNS or a /24 scan, this visit
let searchedAt = 0;
let scannedAt = 0;
const WEEK = 7 * 24 * 60 * 60 * 1000;

function privateHost(host) {
  const h = String(host || "").toLowerCase().replaceAll("[", "").replaceAll("]", "");
  if (h.endsWith(".local")) return true;
  const v4 = /^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/.exec(h);
  if (!v4) return false;
  const b = v4.slice(1).map(Number);
  if (b.some((x) => x > 255)) return false;
  return b[0] === 10 || (b[0] === 172 && b[1] >= 16 && b[1] <= 31) || (b[0] === 192 && b[1] === 168)
    || (b[0] === 169 && b[1] === 254);
}

function rememberAddr(id, addr) {
  const map = load("local.addrs", {});
  map[id] = addr;
  saved.set("local.addrs", JSON.stringify(map));
  const at = load("local.seen", {});
  at[id] = Date.now();
  saved.set("local.seen", JSON.stringify(at));
}

function forgetAddr(id) {
  const map = load("local.addrs", {});
  if (map[id]) { delete map[id]; saved.set("local.addrs", JSON.stringify(map)); }
  if (found) delete found[id];
}

async function discover(force = false) {
  if (!force && found && Date.now() - searchedAt < 60000) return;
  searchedAt = Date.now();
  found = found || {};
  const r = await bridge("discover", [], 2500);
  try {
    for (const d of JSON.parse(r.text || "[]")) {
      if (d.device_id && privateHost(String(d.host || "").split(":")[0])) found[d.device_id] = `${d.host}:${d.port}`;
    }
  } catch { /* none */ }
}

async function verify(addr, id) {
  const host = String(addr).split(":")[0];
  if (!privateHost(host)) return false;
  const scheme = "http:";
  const r = await lan("GET", `${scheme}//${addr}/local/v1/info`, undefined, 1500);
  const who = r.data.device_id || r.data.hub_id;
  return r.status === 200 && who === id;
}

async function scan(wanted) {
  if (!wanted.length || Date.now() - scannedAt < 120000) return;
  scannedAt = Date.now();
  const r = await bridge("scan", [JSON.stringify(wanted)], 8000);
  try {
    for (const d of JSON.parse(r.text || "[]")) {
      if (d.device_id && wanted.includes(d.device_id)) found[d.device_id] = `${d.host}:${d.port}`;
    }
  } catch { /* none */ }
}

/** mDNS, then the address that answered last (checked), then the one the server reported
 * (checked), then a scan of the phone's own /24. */
async function addressOf(entry, deep = false) {
  await discover();
  const hit = found && found[entry.device_id];
  if (hit) { rememberAddr(entry.device_id, hit); return hit; }
  const last = load("local.addrs", {})[entry.device_id];
  const reported = entry.local_addr && privateHost(entry.local_addr)
    ? `${entry.local_addr}:${entry.port || 8080}` : null;
  for (const a of [last, reported]) {
    if (!a) continue;
    if (await verify(a, entry.device_id)) { rememberAddr(entry.device_id, a); return a; }
  }
  if (deep) {
    await scan([entry.device_id]);
    const s = found && found[entry.device_id];
    if (s) { rememberAddr(entry.device_id, s); return s; }
  }
  return null;
}

const timeSent = {};

/** While the server is reachable: learn every address, then give each device the phone's
 * clock (at most every six hours). A guest network that hides the devices is noted. */
export async function prepare() {
  if (!hasBridge()) return;
  const all = load("local.keys", []);
  await discover();
  const lost = [];
  let reached = 0;
  for (const entry of all) {
    const addr = await addressOf(entry, false);
    if (addr) reached += 1;
    else lost.push(entry.device_id);
  }
  if (lost.length) await scan(lost);
  for (const id of lost) {
    const a = found && found[id];
    if (a) { rememberAddr(id, a); reached += 1; }
  }
  const notes = load("local.notes", {});
  notes.guest = all.length > 0 && reached === 0;
  const seen = load("local.seen", {});
  notes.stale = all.some((e) => !e.key) || Object.values(seen).some((t0) => Date.now() - t0 > WEEK);
  saved.set("local.notes", JSON.stringify(notes));
  for (const entry of all) {
    const at = timeSent[entry.device_id] || 0;
    if (Date.now() - at < 6 * 60 * 60 * 1000) continue;
    timeSent[entry.device_id] = Date.now();
    const iso = new Date().toISOString().replace(/\.\d+Z$/, "Z");
    await signed(entry, "/local/v1/time", { time: iso }, "time", iso);
  }
}

export function localNotes() {
  return load("local.notes", { guest: false, stale: false });
}

/** The phone is already on the module's setup network. No portal page: just the home Wi-Fi. */
export async function provisionWifi(ssid, pass) {
  if (!hasBridge()) return { status: 0, data: {} };
  const scheme = "http:";
  const host = "192.168.1.100";
  return lan("POST", `${scheme}//${host}/api/provision`, { ssid, pass }, 4000);
}

// --- signed requests to a device ----------------------------------------------------------------

async function signed(entry, path, fields, kind, tag, valueJson) {
  for (let attempt = 0; attempt < 2; attempt += 1) {
    const addr = await addressOf(entry, attempt > 0);
    if (!addr) {
      if (attempt === 0) { await discover(true); continue; }
      return { status: 0, data: { error: "not_found" } };
    }
    // the device on the home network (plain HTTP inside the house, reached through the native
    // bridge only; the page itself loads nothing from outside)
    const scheme = "http:";
    const base = `${scheme}//${addr}`;
    const n = await lan("GET", `${base}/local/v1/nonce`);
    if (n.status !== 200 || !n.data.nonce) {
      forgetAddr(entry.device_id);
      if (attempt === 0) { await discover(true); continue; }
      return n;
    }
    const extra = kind === "command" ? [tag, valueJson] : kind === "time" ? [tag] : [];
    const parts = [entry.device_id, n.data.nonce, kind, ...extra];
    const sig = native().hmac(entry.key, parts.join("\n"));
    const r = await lan("POST", `${base}${path}`, { nonce: n.data.nonce, sig, ...fields });
    if (r.status === 0) {
      forgetAddr(entry.device_id);
      if (attempt === 0) { await discover(true); continue; }
    }
    return r;
  }
  return { status: 0, data: { error: "not_found" } };
}

/** A write while offline: straight to the device over the Wi-Fi. */
export async function localWrite(body) {
  const m = /^platform\.devices\.([^.]+)\.([^.]+)$/.exec(body?.tag || "");
  const entry = m && keyOf(m[1]);
  if (!entry) return { result: "rejected_offline", local: true };
  const valueJson = JSON.stringify(body.value);
  // behind a central hub: the hub first (it is the module's server), then the module itself
  const hub = entry.via_hub ? keyOf(entry.via_hub) : null;
  if (hub) {
    const target = `${m[1]}:${m[2]}`;
    const h = await signed(hub, "/local/v1/command", { tag: target, value_json: valueJson }, "command", target, valueJson);
    if (h.status === 200 && h.data.ok) {
      patchCache(m[1], { [m[2]]: body.value });
      return { result: "applied", value: body.value, local: true };
    }
  }
  const r = await signed(entry, "/local/v1/command", { tag: m[2], value_json: valueJson }, "command", m[2], valueJson);
  if (r.status === 200 && r.data.ok) {
    patchCache(m[1], { [m[2]]: r.data.value });
    return { result: "applied", value: r.data.value, local: true };
  }
  return { result: r.status === 0 ? "rejected_offline" : "failed", local: true, message: r.data.error };
}

/** The values the devices have now (offline), into the kept views. */
export async function localRefresh() {
  for (const entry of load("local.keys", [])) {
    const r = await signed(entry, "/local/v1/state", {}, "state");
    if (r.status === 200 && r.data.values) patchCache(entry.device_id, r.data.values);
    if (r.status === 200 && Array.isArray(r.data.modules)) {    // a central hub: its modules
      for (const mod of r.data.modules) {
        if (!mod || !mod.id) continue;
        if (mod.values) patchCache(mod.id, mod.values);
        // the hub is the address book: where each module is, as the hub sees it
        const host = String(mod.addr || "").split(":")[0];
        if (host && privateHost(host)) {
          const port = (keyOf(mod.id) || {}).port || 8080;
          const addr = String(mod.addr).includes(":") ? mod.addr : `${host}:${port}`;
          found = found || {};
          if (!found[mod.id]) { found[mod.id] = addr; rememberAddr(mod.id, addr); }
        }
      }
    }
  }
}

function patchCache(deviceId, values) {
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    if (!k || !k.startsWith("local.get:/api/platform/my/views")) continue;
    const views = load(k, []);
    for (const v of views) {
      if (v.device.device_id !== deviceId) continue;
      for (const tag of v.tags) if (tag.key in values) tag.value = values[tag.key];
      v.device.state = "online";
    }
    saved.set(k, JSON.stringify(views));
  }
}

/** The answer to a request the server cannot take now; null when there is none offline. */
export async function offlineAnswer(method, path, body) {
  if (method === "POST" && path === "/api/control/write" && hasBridge()) return localWrite(body);
  if (method !== "GET") return null;
  if (hasBridge() && path.startsWith("/api/platform/my/views")) await localRefresh();
  const data = cached(path);
  return data === undefined ? null : data;
}
