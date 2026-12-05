// Model-provider settings sheet: provider picker, model, API key and base URL.
// Values are saved as they change; `getConfig()` returns what a request needs.

import { PROVIDER_DEFAULTS } from "../lib/llm/providers.js";
import { loadSettings, saveSettings } from "../lib/storage.js";

const $ = (id) => document.getElementById(id);
const KEYS = ["provider", "model", "apiKey", "baseUrl"];

export function createSettings({ onChange } = {}) {
  const sheet = $("settingsSheet");
  const seg = $("providerSeg");
  let provider = "gemini";
  let lastFocus = null;

  const cfg = () => PROVIDER_DEFAULTS[provider] || PROVIDER_DEFAULTS.gemini;

  function paintProvider(resetDefaults) {
    seg.querySelectorAll("[data-provider]").forEach((b) => {
      const on = b.dataset.provider === provider;
      b.classList.toggle("on", on);
      b.setAttribute("aria-checked", String(on));
    });
    $("apiKeyField").hidden = !cfg().needsKey;
    $("baseUrlField").hidden = !cfg().needsUrl;
    $("providerHint").textContent = cfg().hint;
    $("modelInput").placeholder = cfg().model;
    $("baseUrlInput").placeholder = cfg().baseUrl;
    if (resetDefaults) {
      $("modelInput").value = cfg().model;
      $("baseUrlInput").value = cfg().baseUrl;
    }
  }

  async function persist() {
    await saveSettings({
      provider,
      model: $("modelInput").value.trim(),
      apiKey: $("apiKeyInput").value.trim(),
      baseUrl: $("baseUrlInput").value.trim(),
    });
    flashSaved();
    onChange?.(getConfig());
  }

  let savedTimer = null;
  function flashSaved() {
    const note = $("savedNote");
    note.classList.add("on");
    clearTimeout(savedTimer);
    savedTimer = setTimeout(() => note.classList.remove("on"), 1400);
  }

  function getConfig() {
    const d = cfg();
    return {
      provider,
      label: d.label,
      needsKey: d.needsKey,
      model: $("modelInput").value.trim() || d.model,
      apiKey: $("apiKeyInput").value.trim(),
      baseUrl: $("baseUrlInput").value.trim() || d.baseUrl,
    };
  }

  function open() {
    lastFocus = document.activeElement;
    sheet.hidden = false;
    requestAnimationFrame(() => sheet.classList.add("open"));
    seg.querySelector(".on")?.focus();
  }

  function close() {
    sheet.classList.remove("open");
    setTimeout(() => { sheet.hidden = true; }, 180);
    lastFocus?.focus?.();
  }

  seg.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-provider]");
    if (!btn || btn.dataset.provider === provider) return;
    provider = btn.dataset.provider;
    paintProvider(true);
    persist();
  });
  ["modelInput", "apiKeyInput", "baseUrlInput"].forEach((id) => $(id).addEventListener("change", persist));
  sheet.addEventListener("click", (e) => { if (e.target.closest("[data-close]")) close(); });
  sheet.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
  $("toggleKeyBtn").addEventListener("click", () => {
    const input = $("apiKeyInput");
    const show = input.type === "password";
    input.type = show ? "text" : "password";
    $("toggleKeyBtn").textContent = show ? "Hide" : "Show";
  });

  async function init() {
    const saved = await loadSettings(KEYS);
    provider = PROVIDER_DEFAULTS[saved.provider] ? saved.provider : "gemini";
    $("modelInput").value = saved.model || cfg().model;
    $("apiKeyInput").value = saved.apiKey || "";
    $("baseUrlInput").value = saved.baseUrl || cfg().baseUrl;
    paintProvider(false);
    onChange?.(getConfig());
  }

  return { init, open, close, getConfig };
}
