// Interactive step player. Builds its own markup inside a mount element, so the
// side panel ("compact" layout) and HTML exports ("wide" layout) share one UI.

import { STATES, collectPointerNames, esc, normalizeTrace, renderStepHtml, resetPointerColors } from "./renderer.js";
import { highlightLine } from "./highlight.js";

const ICONS = {
  first: '<path d="M18 17 11 12l7-5v10Z"/><path d="M7 6v12"/>',
  prev: '<path d="m15 18-6-6 6-6"/>',
  next: '<path d="m9 18 6-6-6-6"/>',
  last: '<path d="M6 7l7 5-7 5V7Z"/><path d="M17 6v12"/>',
  play: '<path d="M7 4.5v15a1 1 0 0 0 1.5.86l12-7.5a1 1 0 0 0 0-1.72l-12-7.5A1 1 0 0 0 7 4.5Z" fill="currentColor" stroke="none"/>',
  pause: '<rect x="6" y="4.5" width="4" height="15" rx="1.2" fill="currentColor" stroke="none"/><rect x="14" y="4.5" width="4" height="15" rx="1.2" fill="currentColor" stroke="none"/>',
  replay: '<path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5"/>',
  chevron: '<path d="m6 9 6 6 6-6"/>',
};

function icon(name, size = 16) {
  return `<svg viewBox="0 0 24 24" width="${size}" height="${size}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name]}</svg>`;
}

const SPEEDS = [
  { label: "0.5×", ms: 1700 },
  { label: "1×", ms: 1000 },
  { label: "2×", ms: 480 },
];

const STATE_LABELS = {
  current: "current", comparing: "compared", highlighted: "in range", visited: "done",
  found: "found", success: "result", error: "error", swapping: "swapped",
  pointer_a: "pointer", pointer_b: "pointer", pointer_c: "pointer",
};

const MAX_SEGMENTS = 80;

const TEMPLATE = `
  <header class="vz-head">
    <h1 class="vz-title" data-ref="title"></h1>
    <p class="vz-meta" data-ref="meta"></p>
  </header>
  <div class="vz-body">
    <section class="vz-record" aria-live="polite" aria-label="Current step">
      <div class="vz-reading">
        <span class="vz-step-now" data-ref="stepNow"></span>
        <span class="vz-step-total" data-ref="stepTotal"></span>
        <span class="chip chip-cool" data-ref="lineChip"></span>
        <span class="chip chip-ok" data-ref="changeChip"></span>
      </div>
      <p class="vz-step-desc" data-ref="desc"></p>
    </section>
    <section class="vz-code" data-ref="codeCard" aria-label="Solution">
      <button class="vz-code-head" type="button" data-ref="codeToggle" aria-expanded="true">
        <span class="vz-code-title">Solution</span>
        <span class="vz-code-lang" data-ref="lang"></span>
        <span class="vz-code-chevron">${icon("chevron", 14)}</span>
      </button>
      <div class="vz-code-scroll" data-ref="code"></div>
    </section>
    <div class="vz-stage" data-ref="stage"></div>
  </div>
  <div class="vz-transport">
    <div class="vz-timeline" data-ref="timeline"></div>
    <div class="vz-controls">
      <div class="vz-btn-group">
        <button class="vz-ctl" type="button" data-act="first" title="First step (Home)" aria-label="First step">${icon("first")}</button>
        <button class="vz-ctl" type="button" data-act="prev" title="Previous step (Left arrow)" aria-label="Previous step">${icon("prev", 18)}</button>
        <button class="vz-play" type="button" data-act="play" data-ref="play" title="Play or pause (Space)" aria-label="Play">${icon("play", 16)}</button>
        <button class="vz-ctl" type="button" data-act="next" title="Next step (Right arrow)" aria-label="Next step">${icon("next", 18)}</button>
        <button class="vz-ctl" type="button" data-act="last" title="Last step (End)" aria-label="Last step">${icon("last")}</button>
      </div>
      <span class="vz-counter" data-ref="counter"></span>
      <div class="vz-speed" role="group" aria-label="Playback speed" data-ref="speed">
        ${SPEEDS.map((s, i) => `<button type="button" data-speed="${i}" aria-pressed="${i === 1}"${i === 1 ? ' class="on"' : ""}>${s.label}</button>`).join("")}
      </div>
    </div>
    <div class="vz-legend" data-ref="legend"></div>
  </div>`;

export function createVisualizerPlayer(mount, { layout = "compact" } = {}) {
  mount.classList.add("vz", `vz-${layout}`);
  mount.innerHTML = TEMPLATE;
  const ref = {};
  mount.querySelectorAll("[data-ref]").forEach((el) => { ref[el.dataset.ref] = el; });

  let trace = null;
  let idx = 0;
  let timer = null;
  let speed = 1;
  let codeLines = [];

  // ---- rendering ---------------------------------------------------------

  function renderCode(code, language) {
    codeLines = [];
    if (!code) {
      ref.codeCard.hidden = true;
      ref.code.innerHTML = "";
      mount.classList.remove("has-code");
      return;
    }
    ref.codeCard.hidden = false;
    mount.classList.add("has-code");
    ref.lang.textContent = language && language !== "Unknown" ? language : "";
    ref.code.innerHTML = code.split("\n").map((line, i) =>
      `<div class="code-line" data-line="${i + 1}"><span class="ln">${i + 1}</span><span class="lc">${highlightLine(line) || " "}</span></div>`
    ).join("");
    codeLines = [...ref.code.querySelectorAll(".code-line")];
  }

  function focusLine(line) {
    ref.code.querySelector(".code-line.active")?.classList.remove("active");
    const el = line ? codeLines[line - 1] : null;
    if (!el) return;
    el.classList.add("active");
    if (ref.codeCard.classList.contains("collapsed")) return;
    const box = ref.code;
    const target = el.offsetTop - box.clientHeight / 2 + el.offsetHeight / 2;
    box.scrollTo({ top: Math.max(0, target), behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  }

  function renderTimeline() {
    const steps = trace.steps;
    if (steps.length > MAX_SEGMENTS) {
      ref.timeline.innerHTML = `<input class="vz-range" type="range" min="0" max="${steps.length - 1}" value="0" aria-label="Step" />`;
      return;
    }
    ref.timeline.innerHTML = steps.map((s, i) =>
      `<button type="button" class="vz-seg" data-idx="${i}" aria-label="Step ${i + 1}" title="${esc(`${i + 1}. ${s.description.slice(0, 90)}`)}"></button>`
    ).join("");
  }

  function renderLegend() {
    const used = new Set();
    trace.steps.forEach((s) => s.data_structures.forEach((ds) => {
      Object.values(ds.highlights || {}).forEach((v) => used.add(v));
      if (ds.current_node !== undefined && ds.current_node !== null) used.add("current");
    }));
    const labels = [];
    STATES.filter((st) => used.has(st)).forEach((st) => {
      if (!labels.some(([, l]) => l === STATE_LABELS[st])) labels.push([st, STATE_LABELS[st]]);
    });
    const items = labels.map(([st, label]) =>
      `<span class="vz-legend-item"><span class="swatch st st-${st}" aria-hidden="true"></span>${label}</span>`);
    items.push(`<span class="vz-legend-item"><span class="swatch swatch-changed" aria-hidden="true"></span>written this step</span>`);
    ref.legend.innerHTML = items.join("");
  }

  function renderMeta() {
    const labels = new Set();
    trace.steps.forEach((s) => s.data_structures.forEach((ds) => labels.add(ds.label)));
    const n = trace.steps.length;
    ref.meta.textContent = `${n} step${n === 1 ? "" : "s"}` +
      (labels.size ? `, ${labels.size} data structure${labels.size === 1 ? "" : "s"}` : "");
  }

  function renderStep(next) {
    const steps = trace.steps;
    idx = Math.max(0, Math.min(next, steps.length - 1));
    const step = steps[idx];
    const total = steps.length;
    const pad = String(total).length;

    ref.stepNow.textContent = String(idx + 1).padStart(pad, "0");
    ref.stepTotal.textContent = `of ${total}`;
    ref.lineChip.textContent = step.line ? `line ${step.line}` : "";
    ref.lineChip.hidden = !step.line;
    ref.desc.textContent = step.description || `Step ${idx + 1}`;
    ref.counter.textContent = `${idx + 1} / ${total}`;

    ref.stage.innerHTML = renderStepHtml(trace, idx);
    ref.stage.classList.remove("vz-enter");
    void ref.stage.offsetWidth; // restart the entrance animation
    ref.stage.classList.add("vz-enter");

    const changes = idx > 0 ? ref.stage.querySelectorAll(".changed").length + ref.stage.querySelectorAll(".removed-tag").length : 0;
    ref.changeChip.textContent = changes ? `+${changes} written` : "";
    ref.changeChip.hidden = !changes;

    const range = ref.timeline.querySelector(".vz-range");
    if (range) {
      range.value = idx;
      range.style.setProperty("--p", `${total > 1 ? (idx / (total - 1)) * 100 : 100}%`);
    } else {
      ref.timeline.querySelectorAll(".vz-seg").forEach((el, i) => {
        el.classList.toggle("past", i < idx);
        el.classList.toggle("on", i === idx);
      });
    }

    mount.querySelector('[data-act="first"]').disabled = idx === 0;
    mount.querySelector('[data-act="prev"]').disabled = idx === 0;
    mount.querySelector('[data-act="next"]').disabled = idx === total - 1;
    mount.querySelector('[data-act="last"]').disabled = idx === total - 1;
    if (!timer) paintPlay();
    focusLine(step.line);
  }

  // ---- playback ----------------------------------------------------------

  function paintPlay() {
    const atEnd = trace && idx >= trace.steps.length - 1;
    const name = timer ? "pause" : atEnd ? "replay" : "play";
    ref.play.innerHTML = icon(name, 16);
    ref.play.setAttribute("aria-label", timer ? "Pause" : atEnd ? "Replay" : "Play");
    ref.play.classList.toggle("playing", Boolean(timer));
  }

  function stop() {
    if (timer) clearInterval(timer);
    timer = null;
    paintPlay();
  }

  function start() {
    if (!trace) return;
    if (idx >= trace.steps.length - 1) renderStep(0);
    timer = setInterval(() => {
      if (idx >= trace.steps.length - 1) { stop(); return; }
      renderStep(idx + 1);
    }, SPEEDS[speed].ms);
    paintPlay();
  }

  function toggle() {
    if (timer) stop();
    else start();
  }

  function go(to) {
    if (!trace) return;
    stop();
    renderStep(to);
  }

  // ---- events --------------------------------------------------------------

  mount.addEventListener("click", (e) => {
    const act = e.target.closest("[data-act]")?.dataset.act;
    if (act === "play") toggle();
    else if (act === "prev") go(idx - 1);
    else if (act === "next") go(idx + 1);
    else if (act === "first") go(0);
    else if (act === "last") go(trace.steps.length - 1);

    const seg = e.target.closest(".vz-seg");
    if (seg) go(Number(seg.dataset.idx));

    const sp = e.target.closest("[data-speed]");
    if (sp) {
      speed = Number(sp.dataset.speed);
      ref.speed.querySelectorAll("button").forEach((b) => {
        b.classList.toggle("on", b === sp);
        b.setAttribute("aria-pressed", String(b === sp));
      });
      if (timer) { stop(); start(); }
    }
  });

  ref.timeline.addEventListener("input", (e) => {
    if (e.target.classList.contains("vz-range")) go(Number(e.target.value));
  });

  ref.codeToggle.addEventListener("click", () => {
    const collapsed = ref.codeCard.classList.toggle("collapsed");
    ref.codeToggle.setAttribute("aria-expanded", String(!collapsed));
    if (!collapsed && trace) focusLine(trace.steps[idx].line);
  });

  document.addEventListener("keydown", (e) => {
    if (!trace || !mount.isConnected || mount.offsetParent === null) return;
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const el = document.activeElement;
    const tag = el?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || el?.isContentEditable) return;
    if (e.key === "ArrowRight") { e.preventDefault(); go(idx + 1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); go(idx - 1); }
    else if (e.key === "Home") { e.preventDefault(); go(0); }
    else if (e.key === "End") { e.preventDefault(); go(trace.steps.length - 1); }
    else if (e.key === " " && tag !== "BUTTON") { e.preventDefault(); toggle(); }
  });

  return {
    /** Load a raw trace (throws if unusable). `opts.code` / `opts.language` show the source. */
    load(rawTrace, opts = {}) {
      const next = normalizeTrace(rawTrace);
      stop();
      trace = next;
      resetPointerColors(collectPointerNames(trace));
      ref.title.textContent = trace.title;
      ref.title.title = trace.title;
      renderMeta();
      renderCode(opts.code ?? trace.code, opts.language ?? trace.language);
      renderTimeline();
      renderLegend();
      mount.hidden = false;
      renderStep(0);
    },
    /** Jump to step `i` (0-based, clamped) and stop playback. */
    show(i) {
      go(i);
    },
    /** Stop playback and hide the player. */
    clear() {
      stop();
      trace = null;
      mount.hidden = true;
    },
    get stepIndex() { return idx; },
  };
}
