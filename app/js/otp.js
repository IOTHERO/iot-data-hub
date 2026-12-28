// Segmented numeric OTP (MFA / SMS). One hidden autofill field + visible cells (iOS one-time-code).

import { h, t } from "./core.js";

const DIGIT = /^[0-9]$/;

/**
 * @param {string} label Visible label
 * @param {{ hidden?: boolean }} opts
 * @returns {{ el: HTMLElement, input: HTMLInputElement, getValue: () => string, focus: () => void }}
 */
export function otpField(label, { hidden = false } = {}) {
  const gid = `otp-${Math.random().toString(36).slice(2, 8)}`;
  const cells = [];
  const len = 6;
  const setDigits = (raw) => {
    const digits = String(raw).replace(/\D/g, "").slice(0, len).split("");
    cells.forEach((cell, i) => { cell.value = digits[i] || ""; });
  };
  const getValue = () => cells.map((c) => c.value).join("");
  const focusCell = (index) => {
    const i = Math.max(0, Math.min(len - 1, index));
    cells[i].focus();
    cells[i].select();
  };
  const autofill = h("input", {
    class: "otp-autofill",
    type: "text",
    inputmode: "numeric",
    autocomplete: "one-time-code",
    maxlength: String(len),
    "aria-hidden": "true",
    tabindex: "-1",
  });
  autofill.addEventListener("input", () => {
    setDigits(autofill.value);
    const n = getValue().length;
    if (n >= len) focusCell(len - 1);
    else focusCell(n);
  });
  for (let i = 0; i < len; i++) {
    const cellId = `${gid}-d${i}`;
    const cell = h("input", {
      class: "otp-cell input",
      id: cellId,
      type: "text",
      inputmode: "numeric",
      maxlength: "1",
      pattern: "[0-9]*",
      "aria-label": t("auth.otp_digit", { n: i + 1, total: len }),
      autocomplete: i === 0 ? "one-time-code" : "off",
    });
    cell.addEventListener("input", () => {
      const v = cell.value;
      if (v.length > 1) {
        setDigits(v);
        focusCell(getValue().length >= len ? len - 1 : getValue().length);
        return;
      }
      if (v && !DIGIT.test(v)) { cell.value = ""; return; }
      if (v && i < len - 1) focusCell(i + 1);
    });
    cell.addEventListener("keydown", (ev) => {
      if (ev.key === "Backspace" && !cell.value && i > 0) {
        focusCell(i - 1);
        ev.preventDefault();
      }
      if (ev.key === "ArrowLeft") { focusCell(i - 1); ev.preventDefault(); }
      if (ev.key === "ArrowRight") { focusCell(i + 1); ev.preventDefault(); }
    });
    cell.addEventListener("paste", (ev) => {
      ev.preventDefault();
      const text = ev.clipboardData?.getData("text") || "";
      setDigits(text);
      focusCell(Math.min(len - 1, getValue().length));
    });
    cells.push(cell);
  }
  const row = h("div", { class: "otp-row", role: "group", id: gid, "aria-labelledby": `${gid}-lbl` },
    ...cells);
  const el = h("div", { class: `field otp-field${hidden ? " hidden" : ""}` },
    h("label", { id: `${gid}-lbl`, for: cells[0].id }, label),
    autofill,
    row);
  const input = {
    get value() { return getValue(); },
    set value(v) { setDigits(v); },
    focus: () => { if (getValue()) focusCell(getValue().length >= len ? len - 1 : getValue().length); else cells[0].focus(); },
  };
  return { el, input, getValue, focus: () => input.focus() };
}