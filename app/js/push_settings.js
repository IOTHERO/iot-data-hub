// Push notification preferences and registration status (hub is the source of truth).

import { api, errorText, h, loading, t, toast } from "./core.js";
import { header } from "./more.js";

const CATEGORIES = [
  "telemetry_alarm",
  "platform_event",
  "plant_alarm",
  "command",
  "security",
];

export function pushSettingsPage() {
  const body = h("div", { class: "stack" }, loading());
  const page = h("div", { class: "page" }, header(t("push_settings.title"), "#/me"), body);

  async function draw() {
    body.replaceChildren(loading());
    try {
      const [prefs, tokens, deliveries] = await Promise.all([
        api("GET", "/api/platform/my/notification-preferences"),
        api("GET", "/api/platform/my/push-tokens"),
        api("GET", "/api/platform/my/push-deliveries"),
      ]);
      const toggles = h("div", { class: "card stack" });
      for (const key of CATEGORIES) {
        const on = !!prefs[key];
        toggles.append(h("div", { class: "row between" },
          h("span", {}, t(`push_settings.cat_${key}`)),
          h("button", {
            class: `btn ${on ? "on" : ""}`,
            "aria-pressed": on ? "true" : "false",
            onclick: async () => {
              const next = { ...prefs, [key]: !on };
              try {
                const saved = await api("PUT", "/api/platform/my/notification-preferences",
                  { preferences: next });
                Object.assign(prefs, saved);
                await draw();
                toast(t("push_settings.saved"), "ok");
              } catch (err) { toast(errorText(err), "err"); }
            },
          }, on ? t("me.on") : t("me.off"))));
      }
      const devices = h("div", { class: "card stack" },
        h("p", { class: "tiny muted lh" }, t("push_settings.devices_lead")),
        tokens.length ? null : h("p", { class: "muted" }, t("push_settings.no_devices")));
      for (const row of tokens) {
        devices.append(h("div", { class: "row between tight" },
          h("span", { class: "small" }, row.device_label || row.platform),
          h("span", { class: "chip" }, row.platform)));
      }
      const log = h("div", { class: "card stack" },
        h("h2", { class: "h2" }, t("push_settings.deliveries")),
        deliveries.length ? null : h("p", { class: "muted" }, t("push_settings.no_deliveries")));
      for (const row of deliveries.slice(0, 10)) {
        log.append(h("div", { class: "row between tiny" },
          h("span", {}, t(`push_settings.cat_${row.category}`)),
          h("span", { class: "chip" }, row.status)));
      }
      body.replaceChildren(
        h("p", { class: "muted lh" }, t("push_settings.lead")),
        h("p", { class: "tiny muted lh" }, t("push_settings.web_register_hint")),
        h("h2", { class: "h2" }, t("push_settings.categories")),
        toggles,
        h("h2", { class: "h2" }, t("push_settings.devices")),
        devices,
        log,
      );
    } catch (err) {
      body.replaceChildren(h("p", { class: "err" }, errorText(err)));
    }
  }
  draw();
  return page;
}