// IOT HERO industrial suite for the customer web app (same hub APIs as mobile/lib/hero/).

import { api, errorText, h, home, icon, loading, t, toast, when } from "./core.js";
import { header } from "./more.js";
import { heroTelemetryCharts } from "./hero_telemetry.js";

/** @type {Set<(type: string, data: *) => void>} */
const _heroLive = new Set();

export function handleHeroStream(type, data) {
  const watch = new Set(["telemetry_alarm", "plant_alarm", "platform_event", "command", "status"]);
  if (!watch.has(type)) return;
  for (const fn of _heroLive) fn(type, data);
}

export function onHeroLive(fn) {
  _heroLive.add(fn);
  return () => _heroLive.delete(fn);
}

function chip(text, tone = "") {
  return h("span", { class: `chip ${tone}`.trim() }, text);
}

async function unifiedAlarms(activeOnly = true) {
  const q = activeOnly ? "&active_only=true" : "";
  return api("GET", `/api/alarms/unified?limit=200${q}`);
}

async function ackAlarm(a) {
  if (a.source === "telemetry" && a.device_id) {
    await api("POST", `/api/platform/my/devices/${a.device_id}/alarms/${a.source_alarm_id}/acknowledge${home.query()}`);
    return;
  }
  if (a.source === "plant") {
    await api("POST", `/api/alarms/${a.source_alarm_id}/ack`, { comment: null });
    return;
  }
  toast(t("hero.plant_ack_web"), "warn");
}

export function heroDashboard() {
  const body = h("div", { class: "stack" }, loading());
  const page = h("div", { class: "page" },
    header(t("hero.dashboard"), "#/me"),
    body);
  (async () => {
    try {
      const [summary, alarms] = await Promise.all([
        api("GET", `/api/platform/my/summary${home.query()}`).catch(() => null),
        unifiedAlarms(true),
      ]);
      const list = alarms.alarms || [];
      const cards = h("div", { class: "grid three" },
        h("div", { class: "card tight" }, h("span", { class: "tiny muted" }, t("hero.stat_devices")),
          h("span", { class: "h2 num" }, summary?.devices ?? "—")),
        h("div", { class: "card tight" }, h("span", { class: "tiny muted" }, t("hero.stat_online")),
          h("span", { class: "h2 num" }, summary?.online ?? "—")),
        h("div", { class: "card tight" }, h("span", { class: "tiny muted" }, t("hero.stat_alarms")),
          h("span", { class: "h2 num" }, list.length)));
      body.replaceChildren(cards,
        linkCard("#/hero/alarms", "alert", t("hero.alarms")),
        linkCard("#/hero/events", "clock", t("hero.events")),
        linkCard("#/hero/commands", "repeat", t("hero.commands")),
        linkCard("#/hero/charts", "sensor", t("hero.chart_title")));
    } catch (err) {
      body.replaceChildren(h("p", { class: "err" }, errorText(err)));
    }
  })();
  return page;
}

function linkCard(href, ic, label) {
  return h("a", { class: "card tight row link-card", href },
    h("span", { class: "ico" }, icon(ic)), h("span", { class: "grow" }, label), icon("next"));
}

export function heroAlarms() {
  let activeOnly = true;
  const filter = h("label", { class: "row tight chip-toggle" },
    h("input", { type: "checkbox", checked: true, onchange: (ev) => {
      activeOnly = ev.target.checked;
      draw();
    } }), t("hero.active_only"));
  const body = h("div", { class: "stack" }, loading());
  const page = h("div", { class: "page" }, header(t("hero.alarms"), "#/hero"), filter, body);
  const draw = async () => {
    try {
      const data = await unifiedAlarms(activeOnly);
      const rows = data.alarms || [];
      if (!rows.length) {
        body.replaceChildren(h("p", { class: "muted" }, t("hero.no_alarms")));
        return;
      }
      body.replaceChildren(...rows.map((a) => {
        const card = h("div", { class: "card stack tight" },
          h("div", { class: "row wrap" }, chip(a.source), chip(a.state, a.severity === "critical" ? "warn" : "")),
          h("div", null, a.message),
          a.device_id ? h("span", { class: "tiny muted ltr" }, a.device_id) : null,
          a.raised_at ? h("span", { class: "tiny muted" }, when(a.raised_at)) : null);
        if (a.state === "ACTIVE" && (a.source === "telemetry" || a.source === "plant")) {
          card.append(h("button", { class: "btn sm primary", onclick: async () => {
            try { await ackAlarm(a); toast(t("hero.ack"), "ok"); draw(); }
            catch (err) { toast(errorText(err), "err"); }
          } }, t("hero.ack")));
        }
        return card;
      }));
    } catch (err) {
      body.replaceChildren(h("p", { class: "err" }, errorText(err)));
    }
  };
  draw();
  onHeroLive(() => draw());
  return page;
}

export function heroEvents() {
  const body = h("div", { class: "stack" }, loading());
  const page = h("div", { class: "page" }, header(t("hero.events"), "#/hero"), body);
  const draw = async () => {
    try {
      const rows = await api("GET", `/api/platform/my/events?limit=100${home.query("&")}`);
      if (!rows.length) {
        body.replaceChildren(h("p", { class: "muted" }, t("hero.no_events")));
        return;
      }
      body.replaceChildren(...rows.map((e) => h("div", { class: "card stack tight" },
        chip(e.event_type),
        h("span", null, e.description || e.message || e.event_type),
        e.device_id ? h("span", { class: "tiny muted ltr" }, e.device_id) : null,
        e.created_at ? h("span", { class: "tiny muted" }, when(e.created_at)) : null)));
    } catch (err) {
      body.replaceChildren(h("p", { class: "err" }, errorText(err)));
    }
  };
  draw();
  onHeroLive(() => draw());
  return page;
}

export function heroCommands() {
  const body = h("div", { class: "stack" }, loading());
  const page = h("div", { class: "page" }, header(t("hero.commands"), "#/hero"), body);
  let inflight = false;
  let pending = false;
  const draw = async () => {
    if (inflight) {
      pending = true;
      return;
    }
    inflight = true;
    try {
      const views = await api("GET", `/api/platform/my/views${home.query()}`);
      const rows = [];
      for (const v of views.slice(0, 20)) {
        const id = v.device.device_id;
        const cmds = await api("GET", `/api/platform/my/devices/${id}/commands?limit=5`).catch(() => []);
        for (const c of cmds) rows.push({ ...c, device_id: id });
      }
      rows.sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
      if (!rows.length) {
        body.replaceChildren(h("p", { class: "muted" }, t("hero.no_commands")));
        return;
      }
      body.replaceChildren(...rows.slice(0, 50).map((c) => h("div", { class: "card stack tight" },
        h("span", { class: "tiny muted ltr" }, c.device_id),
        h("strong", null, c.lifecycle || c.status || ""),
        h("span", { class: "tiny muted" }, c.created_at || ""))));
    } catch (err) {
      body.replaceChildren(h("p", { class: "err" }, errorText(err)));
    } finally {
      inflight = false;
      if (pending) {
        pending = false;
        draw();
      }
    }
  };
  draw();
  const offLive = onHeroLive(() => draw());
  page.cleanup = () => offLive();
  return page;
}

export function heroRoute(sub) {
  if (sub === "alarms") return heroAlarms();
  if (sub === "events") return heroEvents();
  if (sub === "commands") return heroCommands();
  if (sub === "charts") return heroTelemetryCharts();
  return heroDashboard();
}