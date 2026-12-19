// Phase 8.2 — canonical telemetry history (GET .../telemetry/history) for IOT HERO charts.

import { api, errorText, h, home, icon, loading, num, t, when } from "./core.js";
import { header } from "./more.js";

/** @typedef {{ ts: number, value: number|null, raw: *, quality?: string, digital?: boolean }} NormPoint */

export const RANGES = [
  { id: "1h", hours: 1, labelKey: "hero.range_1h" },
  { id: "6h", hours: 6, labelKey: "hero.range_6h" },
  { id: "24h", hours: 24, labelKey: "hero.range_24h" },
  { id: "7d", hours: 24 * 7, labelKey: "hero.range_7d" },
  { id: "30d", hours: 24 * 30, labelKey: "hero.range_30d" },
];

/** Max custom span (31 days); hub allows up to 366 days but hero UI caps lower for point density. */
export const MAX_CUSTOM_MS = 31 * 24 * 3600 * 1000;
export const HISTORY_LIMIT = 2000;

/** @returns {{ ok: true, start: Date, end: Date } | { ok: false, key: string }} */
export function validateCustomRange(startLocal, endLocal) {
  const start = new Date(startLocal);
  const end = new Date(endLocal);
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
    return { ok: false, key: "hero.range_invalid" };
  }
  if (end.getTime() <= start.getTime()) return { ok: false, key: "hero.range_invalid" };
  if (end.getTime() - start.getTime() > MAX_CUSTOM_MS) return { ok: false, key: "hero.range_too_long" };
  return { ok: true, start, end };
}

export function rangeWindow(hours) {
  const end = new Date();
  const start = new Date(end.getTime() - hours * 3600 * 1000);
  return { start, end };
}

/** Normalize hub HistoryPoint rows for charts (no fake zeros for missing). */
export function normalizeHistoryPoints(points) {
  /** @type {NormPoint[]} */
  const out = [];
  for (const p of points || []) {
    const ts = new Date(p.ts).getTime();
    if (Number.isNaN(ts)) continue;
    const raw = p.value ?? p.avg ?? null;
    if (raw === null || raw === undefined) continue;
    const digital = typeof raw === "boolean";
    const value = digital ? (raw ? 1 : 0) : (typeof raw === "number" ? raw : Number(raw));
    if (!digital && Number.isNaN(value)) continue;
    out.push({ ts, value: digital ? value : value, raw, quality: p.quality, digital });
  }
  out.sort((a, b) => a.ts - b.ts);
  return out;
}

export function isDigitalSeries(points) {
  return points.length > 0 && points.every((p) => p.digital);
}

export async function fetchTelemetryHistory(deviceId, parameterKey, hours, limit = HISTORY_LIMIT) {
  const { start, end } = rangeWindow(hours);
  return fetchTelemetryHistoryRange(deviceId, parameterKey, start, end, limit);
}

export async function fetchTelemetryHistoryRange(deviceId, parameterKey, start, end, limit = HISTORY_LIMIT) {
  const q = home.query("&");
  const path = `/api/platform/my/devices/${deviceId}/telemetry/history?parameter_key=`
    + `${encodeURIComponent(parameterKey)}&limit=${limit}`
    + `&start=${encodeURIComponent(start.toISOString())}`
    + `&end=${encodeURIComponent(end.toISOString())}${q}`;
  const body = await api("GET", path);
  return normalizeHistoryPoints(body.points);
}

export async function fetchLatest(deviceId, key) {
  const org = home.query();
  const base = `/api/platform/my/devices/${deviceId}/telemetry/latest`;
  const path = org ? `${base}${org}&keys=${encodeURIComponent(key)}`
    : `${base}?keys=${encodeURIComponent(key)}`;
  const body = await api("GET", path);
  const v = body.values?.[key];
  return v || null;
}

function lineChart(points, { height = 160, unit = "" } = {}) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", `0 0 320 ${height}`);
  svg.setAttribute("class", "hero-chart");
  svg.setAttribute("role", "img");
  if (points.length < 2) {
    svg.appendChild(document.createElementNS(ns, "text"));
    return svg;
  }
  const nums = points.filter((p) => p.value !== null);
  const t0 = nums[0].ts;
  const t1 = nums[nums.length - 1].ts;
  const span = Math.max(1, t1 - t0);
  const lo = Math.min(...nums.map((p) => p.value));
  const hi = Math.max(...nums.map((p) => p.value));
  const y = (v) => height - 16 - ((v - lo) / ((hi - lo) || 1)) * (height - 28);
  const xy = nums.map((p) => `${((p.ts - t0) / span * 320).toFixed(1)} ${y(p.value).toFixed(1)}`);
  const path = `M${xy.join(" L")}`;
  const area = document.createElementNS(ns, "path");
  area.setAttribute("d", `${path} L320 ${height} L0 ${height} Z`);
  area.setAttribute("class", "area");
  const stroke = document.createElementNS(ns, "path");
  stroke.setAttribute("d", path);
  stroke.setAttribute("class", "line");
  svg.append(area, stroke);
  svg.setAttribute("aria-label", unit ? `${unit}` : t("hero.chart_title"));
  return svg;
}

function digitalChart(points, { height = 56 } = {}) {
  const wrap = h("div", { class: "digital-timeline", style: `height:${height}px` });
  if (!points.length) return wrap;
  const t0 = points[0].ts;
  const t1 = points[points.length - 1].ts;
  const span = Math.max(1, t1 - t0);
  for (const p of points) {
    const left = ((p.ts - t0) / span) * 100;
    wrap.append(h("span", {
      class: `digital-bar ${p.raw ? "on" : "off"}`,
      style: `left:${left}%`,
      title: when(new Date(p.ts).toISOString()),
    }));
  }
  return wrap;
}

export function heroTelemetryCharts() {
  const body = h("div", { class: "stack" }, loading());
  const page = h("div", { class: "page" }, header(t("hero.chart_title"), "#/hero"), body);
  let devices = [];
  let deviceId = "";
  let paramKey = "";
  let hours = 24;
  let mode = "preset";
  const deviceSel = h("select", { class: "input", "aria-label": t("hero.pick_device") });
  const paramSel = h("select", { class: "input", "aria-label": t("hero.pick_parameter") });
  const rangeSel = h("select", { class: "input", "aria-label": t("hero.pick_range") },
    [...RANGES.map((r) => h("option", { value: String(r.hours) }, t(r.labelKey))),
      h("option", { value: "custom" }, t("hero.range_custom"))]);
  rangeSel.value = "24";
  const toLocalInput = (d) => {
    const p = (n) => String(n).padStart(2, "0");
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
  };
  const endDef = new Date();
  const startDef = new Date(endDef.getTime() - 24 * 3600 * 1000);
  const startIn = h("input", { type: "datetime-local", class: "input", "aria-label": t("hero.custom_start"),
    value: toLocalInput(startDef) });
  const endIn = h("input", { type: "datetime-local", class: "input", "aria-label": t("hero.custom_end"),
    value: toLocalInput(endDef) });
  const customBox = h("div", { class: "stack", hidden: "" }, startIn, endIn);

  async function loadParams() {
    paramSel.replaceChildren();
    if (!deviceId) return;
    try {
      const view = await api("GET", `/api/platform/my/devices/${deviceId}/view`);
      const tags = (view.tags || []).filter((x) => x.value !== undefined);
      for (const tag of tags) {
        paramSel.append(h("option", { value: tag.key }, tag.key));
      }
      if (tags.length) paramKey = tags[0].key;
    } catch { /* empty */ }
  }

  async function draw() {
    body.replaceChildren(loading());
    if (!deviceId || !paramKey) {
      body.replaceChildren(h("p", { class: "muted" }, t("hero.no_data")));
      return;
    }
    try {
      let points;
      if (mode === "custom") {
        const check = validateCustomRange(startIn.value, endIn.value);
        if (!check.ok) {
          body.replaceChildren(h("p", { class: "err" }, t(check.key)));
          return;
        }
        points = await fetchTelemetryHistoryRange(deviceId, paramKey, check.start, check.end);
      } else {
        points = await fetchTelemetryHistory(deviceId, paramKey, hours);
      }
      const latest = await fetchLatest(deviceId, paramKey);
      const chart = isDigitalSeries(points) ? digitalChart(points) : lineChart(points);
      const stale = latest?.received_at
        ? h("p", { class: "tiny muted" }, t("hero.last_update", { t: when(latest.received_at) }))
        : null;
      const head = h("div", { class: "card stack" },
        h("div", { class: "row wrap" }, deviceSel, paramSel, rangeSel, customBox),
        latest ? h("div", { class: "big-value ltr" }, `${latest.value ?? "—"}`, stale) : null,
        points.length ? chart : h("p", { class: "muted" }, t("hero.no_data")),
        h("p", { class: "tiny muted" }, t("hero.canonical_api")));
      body.replaceChildren(head);
    } catch (err) {
      body.replaceChildren(h("p", { class: "err" }, errorText(err)));
    }
  }

  deviceSel.addEventListener("change", async () => {
    deviceId = deviceSel.value;
    await loadParams();
    draw();
  });
  paramSel.addEventListener("change", () => { paramKey = paramSel.value; draw(); });
  rangeSel.addEventListener("change", () => {
    if (rangeSel.value === "custom") {
      mode = "custom";
      customBox.hidden = false;
    } else {
      mode = "preset";
      customBox.hidden = true;
      hours = Number(rangeSel.value);
    }
    draw();
  });
  startIn.addEventListener("change", () => { if (mode === "custom") draw(); });
  endIn.addEventListener("change", () => { if (mode === "custom") draw(); });

  (async () => {
    try {
      const list = await api("GET", `/api/platform/my/devices${home.query()}`);
      devices = list;
      for (const d of list) {
        deviceSel.append(h("option", { value: d.device_id }, d.name || d.device_id));
      }
      if (list.length) {
        deviceId = list[0].device_id;
        deviceSel.value = deviceId;
        await loadParams();
        if (paramSel.options.length) paramKey = paramSel.value;
        draw();
      } else {
        body.replaceChildren(h("p", { class: "muted" }, t("hero.no_data")));
      }
    } catch (err) {
      body.replaceChildren(h("p", { class: "err" }, errorText(err)));
    }
  })();
  return page;
}