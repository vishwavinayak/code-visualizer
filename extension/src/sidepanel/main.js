import { PROVIDER_DEFAULTS, generateTrace } from "./llm.js";
import { createVisualizerPlayer } from "./visualizer.js";
import { extractLeetCodePage } from "./leetcode-extract.js";

const $ = (id) => document.getElementById(id);

const DEMO_CODE = `class Solution:
    def maxSlidingWindow(self, nums: List[int], k: int) -> List[int]:
        dq = deque()  # indices; their values are decreasing
        output = []
        for r in range(len(nums)):
            while dq and nums[dq[-1]] < nums[r]:
                dq.pop()
            dq.append(r)
            if dq[0] <= r - k:
                dq.popleft()
            if r >= k - 1:
                output.append(nums[dq[0]])
        return output`;

const NUMS = [8, 7, 6, 9];

const DEMO_TRACE = {
  title: "239. Sliding Window Maximum — nums=[8,7,6,9], k=2",
  code: DEMO_CODE,
  steps: [
    {
      line: 4,
      description: "Initialise an empty deque of indices (values kept decreasing) and an empty output list.",
      variables: { k: 2 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS },
        { type: "queue", label: "dq", data: [] },
        { type: "array", label: "output", data: [] },
      ],
    },
    {
      line: 8,
      description: "r=0 (8): deque is empty, so append index 0. The window [-1..0] is not full yet (l=-1 is off the array).",
      variables: { k: 2, r: 0, "nums[r]": 8 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: -1, r: 0 }, highlights: { 0: "current" } },
        { type: "queue", label: "dq", data: ["0 (8)"] },
        { type: "array", label: "output", data: [] },
      ],
    },
    {
      line: 12,
      description: "r=1 (7): 8 ≥ 7 so nothing is popped; append index 1. The window [0..1] is full → its max is nums[dq[0]] = 8.",
      variables: { k: 2, r: 1, "nums[r]": 7 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 0, r: 1 }, highlights: { 0: "found", 1: "current" } },
        { type: "queue", label: "dq", data: ["0 (8)", "1 (7)"] },
        { type: "array", label: "output", data: [8] },
      ],
    },
    {
      line: 10,
      description: "r=2 (6): append index 2. dq[0]=0 ≤ r-k=0, so index 0 has left the window → popleft().",
      variables: { k: 2, r: 2, "nums[r]": 6 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 1, r: 2 }, highlights: { 0: "visited", 1: "highlighted", 2: "current" } },
        { type: "queue", label: "dq", data: ["1 (7)", "2 (6)"] },
        { type: "array", label: "output", data: [8] },
      ],
    },
    {
      line: 12,
      description: "r=2: the front of the deque is the window max → append nums[1] = 7.",
      variables: { k: 2, r: 2, "nums[r]": 6 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 1, r: 2 }, highlights: { 0: "visited", 1: "found", 2: "current" } },
        { type: "queue", label: "dq", data: ["1 (7)", "2 (6)"] },
        { type: "array", label: "output", data: [8, 7] },
      ],
    },
    {
      line: 7,
      description: "r=3 (9): 6 < 9 and 7 < 9, so both indices can never be a max again → pop them from the back.",
      variables: { k: 2, r: 3, "nums[r]": 9 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 2, r: 3 }, highlights: { 0: "visited", 1: "visited", 2: "comparing", 3: "current" } },
        { type: "queue", label: "dq", data: [] },
        { type: "array", label: "output", data: [8, 7] },
      ],
    },
    {
      line: 12,
      description: "r=3: append index 3; it is the only candidate → window [2..3] max is 9.",
      variables: { k: 2, r: 3, "nums[r]": 9 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, pointers: { l: 2, r: 3 }, highlights: { 0: "visited", 1: "visited", 2: "visited", 3: "found" } },
        { type: "queue", label: "dq", data: ["3 (9)"] },
        { type: "array", label: "output", data: [8, 7, 9] },
      ],
    },
    {
      line: 13,
      description: "Loop finished. Return [8, 7, 9]. Each index is pushed and popped at most once → O(n).",
      variables: { k: 2 },
      data_structures: [
        { type: "array", label: "nums", data: NUMS, highlights: { 0: "visited", 1: "visited", 2: "visited", 3: "visited" } },
        { type: "queue", label: "dq", data: ["3 (9)"] },
        { type: "array", label: "output", data: [8, 7, 9], highlights: { 0: "success", 1: "success", 2: "success" } },
      ],
    },
  ],
};

const player = createVisualizerPlayer({
  playerSection: $("playerSection"),
  traceTitle: $("traceTitle"),
  stepBadge: $("stepBadge"),
  prevBtn: $("prevBtn"),
  playBtn: $("playBtn"),
  nextBtn: $("nextBtn"),
  scrubber: $("scrubber"),
  speedSelect: $("speedSelect"),
  stepPills: $("stepPills"),
  codePanel: $("codePanel"),
  descBox: $("descBox"),
  stage: $("stage"),
  legend: $("legend"),
});

let currentLanguage = "Unknown";

function setStatus(text, isError = false) {
  const el = $("statusMsg");
  if (!text) {
    el.classList.add("hidden");
    el.classList.remove("error");
    el.textContent = "";
    return;
  }
  el.textContent = text;
  el.classList.remove("hidden");
  el.classList.toggle("error", isError);
}

function updateProviderUI(provider, resetDefaults = false) {
  const cfg = PROVIDER_DEFAULTS[provider] || PROVIDER_DEFAULTS.gemini;
  $("apiKeyField").classList.toggle("hidden", !cfg.needsKey);
  $("baseUrlField").classList.toggle("hidden", !cfg.needsUrl);
  $("providerHint").textContent = cfg.hint;

  if (resetDefaults) {
    $("modelInput").value = cfg.model;
    $("baseUrlInput").value = cfg.baseUrl;
  }
}

async function saveSettings() {
  const provider = $("providerSelect").value;
  await chrome.storage?.local.set({
    provider,
    model: $("modelInput").value.trim(),
    apiKey: $("apiKeyInput").value.trim(),
    baseUrl: $("baseUrlInput").value.trim(),
  });
}

async function loadSettings() {
  const saved = (await chrome.storage?.local.get(["provider", "model", "apiKey", "baseUrl"])) || {};
  const provider = saved.provider || "gemini";
  const cfg = PROVIDER_DEFAULTS[provider] || PROVIDER_DEFAULTS.gemini;

  $("providerSelect").value = provider;
  $("modelInput").value = saved.model || cfg.model;
  $("apiKeyInput").value = saved.apiKey || "";
  $("baseUrlInput").value = saved.baseUrl || cfg.baseUrl;
  updateProviderUI(provider, false);
}

async function grabFromLeetCode() {
  setStatus("");
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (!tab?.id) throw new Error("No active tab found.");
    if (!/^https:\/\/leetcode\.com\/problems\//.test(tab.url || "")) {
      throw new Error("Open a LeetCode problem page (leetcode.com/problems/...) first.");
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
    currentLanguage = res.language || "Unknown";

    if (!res.code) {
      $("codeDrawer").classList.remove("hidden");
      $("toggleCodeBtn").textContent = "Hide Code";
      setStatus("Grabbed the title, but the editor code was empty: paste your code below.", true);
    } else if (res.codeSource === "dom") {
      $("codeDrawer").classList.remove("hidden");
      $("toggleCodeBtn").textContent = "Hide Code";
      setStatus(`Grabbed "${res.title}" (${currentLanguage}), but only the lines visible in the editor could be read. Check the code below is complete.`, true);
    } else {
      const lines = res.code.split("\n").length;
      setStatus(`Grabbed "${res.title}" (${currentLanguage}, ${lines} lines).`);
    }
  } catch (err) {
    setStatus(err.message || "Could not read the LeetCode tab. Refresh the page and try again.", true);
  }
}

async function handleVisualize() {
  const code = $("codeInput").value.replace(/\s+$/, "");
  if (!code.trim()) {
    $("codeDrawer").classList.remove("hidden");
    $("toggleCodeBtn").textContent = "Hide Code";
    setStatus('Click "Grab from LeetCode" or paste your solution code first.', true);
    return;
  }

  const btn = $("visualizeBtn");
  btn.disabled = true;
  btn.textContent = "⏳ Tracing execution...";
  setStatus("");

  try {
    await saveSettings();
    const provider = $("providerSelect").value;
    const trace = await generateTrace({
      provider,
      model: $("modelInput").value.trim() || PROVIDER_DEFAULTS[provider].model,
      apiKey: $("apiKeyInput").value.trim(),
      baseUrl: $("baseUrlInput").value.trim() || PROVIDER_DEFAULTS[provider].baseUrl,
      problemTitle: $("problemInput").value.trim(),
      language: currentLanguage,
      code,
      testInput: $("testInput").value.trim(),
    });
    player.load(trace, { code });
  } catch (err) {
    setStatus(err.message || String(err), true);
  } finally {
    btn.disabled = false;
    btn.textContent = "✨ Visualize Execution";
  }
}

function init() {
  loadSettings();

  $("settingsToggle").addEventListener("click", () => {
    $("settingsPanel").classList.toggle("hidden");
  });

  $("toggleCodeBtn").addEventListener("click", () => {
    const hidden = $("codeDrawer").classList.toggle("hidden");
    $("toggleCodeBtn").textContent = hidden ? "Show Code" : "Hide Code";
  });

  $("providerSelect").addEventListener("change", (e) => {
    updateProviderUI(e.target.value, true);
    saveSettings();
  });

  ["modelInput", "apiKeyInput", "baseUrlInput"].forEach((id) => {
    $(id).addEventListener("change", saveSettings);
  });

  $("grabBtn").addEventListener("click", grabFromLeetCode);
  $("visualizeBtn").addEventListener("click", handleVisualize);
  $("demoBtn").addEventListener("click", () => {
    setStatus("");
    player.load(DEMO_TRACE);
    $("playerSection").scrollIntoView({ behavior: "smooth", block: "start" });
  });
}

init();
