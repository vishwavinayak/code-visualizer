// Side panel controller: reads the LeetCode tab, runs the Python solution on the test
// input in a worker (lib/python) and hands the trace to the shared visualizer player.
// Nothing leaves the browser.

import { createVisualizerPlayer } from "../visualizer/player.js";
import { isPython, runPythonTrace } from "../lib/python/run.js";
import { extractLeetCodePage } from "../lib/leetcode/extract.js";
import { ext, isExtension } from "../lib/ext.js";
import { DEMO_TRACE } from "./demo-trace.js";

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

// Firefox and Zen may hold back access to leetcode.com until the user agrees. The
// request has to start inside the click handler, before any await; once granted it
// resolves at once without a prompt. Chrome grants it at install, so it skips this.
function requestHostAccess() {
  if (typeof browser === "undefined" || !browser.permissions?.request) return Promise.resolve(true);
  const origins = ext.runtime.getManifest().host_permissions || [];
  return browser.permissions.request({ origins }).catch(() => false);
}

// ---------------------------------------------------------------------------
// Actions
// ---------------------------------------------------------------------------

function expandCode(open) {
  $("codeField").classList.toggle("expanded", open);
  $("expandCodeBtn").textContent = open ? "Collapse" : "Expand";
}

async function grabFromLeetCode() {
  const access = requestHostAccess();
  setStatus("");
  if (!isExtension) {
    setStatus("Grabbing works inside the browser extension. Paste your code below instead.", "error");
    return;
  }
  const btn = $("grabBtn");
  btn.disabled = true;
  try {
    if (!(await access)) throw new Error("Allow access to leetcode.com to grab the problem.");
    const [tab] = await ext.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id) throw new Error("No active tab found.");
    if (!/^https:\/\/leetcode\.com\/(contest\/[^/]+\/)?problems\//.test(tab.url || "")) {
      throw new Error("Open a LeetCode problem page (leetcode.com/problems/…) first.");
    }
    // MAIN world so the extractor can read Monaco's full text model.
    const [injection] = await ext.scripting.executeScript({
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
    } else if (!isPython(language, res.code)) {
      setStatus(`This solution is in ${language}. Only Python runs here: switch the LeetCode editor to Python3 and grab again.`, "warn");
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
  if (!isPython(language, code)) {
    const named = language && language !== "Unknown" ? `This solution is in ${language}. ` : "";
    setStatus(`${named}Only Python solutions can be traced: use Python3 with its class Solution.`, "error");
    return;
  }

  setStatus("");
  const hadTrace = !$("player").hidden;
  setView("loading");
  const started = Date.now();
  const tick = setInterval(() => {
    $("loadingTime").textContent = `${Math.floor((Date.now() - started) / 1000)}s`;
  }, 250);
  $("loadingTime").textContent = "0s";

  const controller = new AbortController();
  inflight = controller;
  try {
    const problemTitle = $("problemInput").value.trim();
    const testInput = $("testInput").value.trim();
    const title = problemTitle ? `${problemTitle}, ${testInput}` : "";
    const trace = await runPythonTrace({ code, testInput, title, signal: controller.signal });
    player.load(trace, { code, language: isPython(language, "") ? language : "Python3" });
    updateSummary(trace.title || problemTitle, `${trace.steps.length} steps`);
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

setView("empty");
updateCodeMeta();
if (!isExtension) $("previewBadge").hidden = false;

$("grabBtn").addEventListener("click", grabFromLeetCode);
$("visualizeBtn").addEventListener("click", visualize);
$("demoBtn").addEventListener("click", loadDemo);
$("demoLink").addEventListener("click", loadDemo);
$("cancelBtn").addEventListener("click", () => inflight?.abort());
$("expandCodeBtn").addEventListener("click", () => expandCode(!$("codeField").classList.contains("expanded")));
$("codeInput").addEventListener("input", () => {
  language = "Unknown"; // edited or pasted: judge the language from the code itself
  updateCodeMeta();
});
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
