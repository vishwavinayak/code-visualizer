// Side panel controller: reads the LeetCode tab, asks the selected LLM for a trace
// and hands it to the shared visualizer player.

import { createVisualizerPlayer } from "../visualizer/player.js";
import { generateTrace } from "../lib/llm/providers.js";
import { extractLeetCodePage } from "../lib/leetcode/extract.js";
import { isExtension } from "../lib/storage.js";
import { DEMO_TRACE } from "./demo-trace.js";
import { createSettings } from "./settings.js";

const $ = (id) => document.getElementById(id);

const player = createVisualizerPlayer($("player"), { layout: "compact" });
player.clear();

let language = "Unknown";
let inflight = null;

// ---------------------------------------------------------------------------
// View state
// ---------------------------------------------------------------------------

function setView(view) {
  $("emptyState").hidden = view !== "empty";
  $("loadingState").hidden = view !== "loading";
  $("player").hidden = view !== "trace";
  const collapsed = view === "trace";
  $("composer").hidden = collapsed;
  $("composerSummary").hidden = !collapsed;
}

function setStatus(text, kind = "info") {
  const el = $("statusMsg");
  el.hidden = !text;
  el.className = `alert alert-${kind}`;
  $("statusText").textContent = text || "";
}

function updateCodeMeta() {
  const code = $("codeInput").value;
  const lines = code.trim() ? code.replace(/\s+$/, "").split("\n").length : 0;
  const parts = [];
  if (language && language !== "Unknown") parts.push(language);
  parts.push(lines ? `${lines} line${lines === 1 ? "" : "s"}` : "empty");
  $("codeMeta").textContent = parts.join(", ");
}

function updateSummary(title, meta) {
  $("summaryTitle").textContent = title || "Untitled problem";
  $("summaryMeta").textContent = meta || "";
}

function paintProviderChip(cfg) {
  const chip = $("providerChip");
  const missingKey = cfg.needsKey && !cfg.apiKey;
  chip.classList.toggle("warn", missingKey);
  $("providerName").textContent = cfg.label;
  $("providerModel").textContent = missingKey ? "add API key" : cfg.model;
  chip.title = missingKey ? `${cfg.label} needs an API key. Click to add one.` : `${cfg.label}, ${cfg.model}. Click to change.`;
}

const settings = createSettings({ onChange: paintProviderChip });

// ---------------------------------------------------------------------------
// Actions
// ---------------------------------------------------------------------------

function expandCode(open) {
  $("codeField").classList.toggle("expanded", open);
  $("expandCodeBtn").textContent = open ? "Collapse" : "Expand";
}

async function grabFromLeetCode() {
  setStatus("");
  if (!isExtension) {
    setStatus("Grabbing works inside the Chrome extension. Paste your code below instead.", "error");
    return;
  }
  const btn = $("grabBtn");
  btn.disabled = true;
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id) throw new Error("No active tab found.");
    if (!/^https:\/\/leetcode\.com\/problems\//.test(tab.url || "")) {
      throw new Error("Open a LeetCode problem page (leetcode.com/problems/…) first.");
    }
    // MAIN world so the extractor can read Monaco's full text model.
    const [injection] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      world: "MAIN",
      func: extractLeetCodePage,
    });
    const res = injection?.result;
    if (!res) throw new Error("Failed to read the LeetCode page. Refresh it and try again.");

    $("problemInput").value = res.title || "";
    $("testInput").value = res.testInput || "";
    $("codeInput").value = res.code || "";
    language = res.language || "Unknown";
    updateCodeMeta();

    if (!res.code) {
      expandCode(true);
      setStatus("Grabbed the title, but the editor was empty. Paste your solution below.", "error");
    } else if (res.codeSource === "dom") {
      expandCode(true);
      setStatus(`Grabbed “${res.title}”, but only the lines visible in the editor could be read. Check the code is complete.`, "warn");
    } else {
      const lines = res.code.split("\n").length;
      setStatus(`Grabbed “${res.title}”, ${language}, ${lines} lines`, "success");
    }
  } catch (err) {
    setStatus(err.message || "Could not read the LeetCode tab. Refresh the page and try again.", "error");
  } finally {
    btn.disabled = false;
  }
}

async function visualize() {
  const code = $("codeInput").value.replace(/\s+$/, "");
  if (!code.trim()) {
    expandCode(true);
    $("codeInput").focus();
    setStatus("Grab a problem from LeetCode or paste your solution first.", "error");
    return;
  }
  const cfg = settings.getConfig();
  if (cfg.needsKey && !cfg.apiKey) {
    setStatus(`Add your ${cfg.label} API key to start tracing.`, "error");
    settings.open();
    return;
  }

  setStatus("");
  const hadTrace = !$("player").hidden;
  setView("loading");
  $("loadingProvider").textContent = `${cfg.label} (${cfg.model})`;
  const started = Date.now();
  const tick = setInterval(() => {
    $("loadingTime").textContent = `${Math.floor((Date.now() - started) / 1000)}s`;
  }, 250);
  $("loadingTime").textContent = "0s";

  const controller = new AbortController();
  inflight = controller;
  try {
    const problemTitle = $("problemInput").value.trim();
    const trace = await generateTrace({
      ...cfg,
      signal: controller.signal,
      problemTitle,
      language,
      code,
      testInput: $("testInput").value.trim(),
    });
    player.load(trace, { code, language });
    updateSummary(trace.title || problemTitle, [language !== "Unknown" ? language : "", `${trace.steps.length} steps`, cfg.label].filter(Boolean).join(", "));
    setView("trace");
    window.scrollTo({ top: 0 });
  } catch (err) {
    setView(hadTrace ? "trace" : "empty");
    // The status message lives in the composer: keep it open to show the error.
    $("composer").hidden = false;
    $("composerSummary").hidden = true;
    setStatus(err.message || String(err), err.message === "Cancelled." ? "info" : "error");
  } finally {
    clearInterval(tick);
    inflight = null;
  }
}

function loadDemo() {
  setStatus("");
  player.load(DEMO_TRACE);
  updateSummary(DEMO_TRACE.title, `Demo trace, Python3, ${DEMO_TRACE.steps.length} steps`);
  setView("trace");
  window.scrollTo({ top: 0 });
}

// ---------------------------------------------------------------------------
// Wiring
// ---------------------------------------------------------------------------

settings.init();
setView("empty");
updateCodeMeta();
if (!isExtension) $("previewBadge").hidden = false;

$("settingsBtn").addEventListener("click", settings.open);
$("providerChip").addEventListener("click", settings.open);
$("grabBtn").addEventListener("click", grabFromLeetCode);
$("visualizeBtn").addEventListener("click", visualize);
$("demoBtn").addEventListener("click", loadDemo);
$("demoLink").addEventListener("click", loadDemo);
$("cancelBtn").addEventListener("click", () => inflight?.abort());
$("expandCodeBtn").addEventListener("click", () => expandCode(!$("codeField").classList.contains("expanded")));
$("codeInput").addEventListener("input", updateCodeMeta);
$("editBtn").addEventListener("click", () => {
  $("composer").hidden = false;
  $("composerSummary").hidden = true;
  $("problemInput").focus();
});
$("statusClose").addEventListener("click", () => setStatus(""));

// Preview links: index.html?demo opens the demo trace, &step=N at step N.
const params = new URLSearchParams(location.search);
if (params.has("demo")) {
  loadDemo();
  if (Number(params.get("step")) > 0) player.show(Number(params.get("step")) - 1);
}
$("composer").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
    e.preventDefault();
    visualize();
  }
});
