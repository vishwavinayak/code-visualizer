"""Self-contained interactive HTML/SVG step-by-step algorithm trace renderer.

Generates a single standalone .html file with Play/Pause, Next/Prev,
keyboard navigation, timeline scrubber, and native SVG/DOM rendering
for all supported LeetCode data structures.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from code_visualizer.primitives.colors import PALETTE, _STEP_COLORS

logger = logging.getLogger(__name__)

_DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parents[2] / "output"


def get_html_output_path(filename: str, output_dir: str | None = None) -> Path:
    """Resolve the HTML output file path, creating directories as needed."""
    base_dir = Path(output_dir) if output_dir else _DEFAULT_OUTPUT_DIR
    base_dir.mkdir(parents=True, exist_ok=True)
    safe = filename.replace(" ", "_").replace("/", "_")
    if not safe.endswith(".html"):
        safe += ".html"
    return base_dir / safe


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__PAGE_TITLE__</title>
<style>
  :root {
    --bg: #121215;
    --surface: #1b1b20;
    --surface-2: #24242b;
    --border: #32323c;
    --text: #e6e6eb;
    --muted: #9494a3;
    --accent: #4fc3f7;
    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
    --font-mono: "JetBrains Mono", "Fira Code", "SF Mono", Menlo, Consolas, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: var(--font-sans);
    min-height: 100vh;
    display: flex;
    flex-direction: column;
    padding: 24px;
    gap: 18px;
  }
  .container {
    max-width: 1120px;
    width: 100%;
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border);
  }
  h1 {
    font-size: 1.35rem;
    font-weight: 650;
    letter-spacing: -0.01em;
  }
  .step-badge {
    font-family: var(--font-mono);
    font-size: 0.85rem;
    padding: 6px 12px;
    border-radius: 999px;
    background: var(--surface-2);
    border: 1px solid var(--border);
    color: var(--accent);
  }
  .controls {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 12px 16px;
  }
  button {
    background: var(--surface-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 0.875rem;
    font-weight: 500;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s, transform 0.05s;
  }
  button:hover:not(:disabled) {
    background: #2e2e38;
    border-color: #4a4a58;
  }
  button:active:not(:disabled) { transform: translateY(1px); }
  button:disabled { opacity: 0.4; cursor: not-allowed; }
  button.primary {
    background: #0288d1;
    border-color: #4fc3f7;
    color: #fff;
  }
  button.primary:hover:not(:disabled) { background: #039be5; }
  .scrubber-wrap {
    flex: 1;
    min-width: 180px;
    display: flex;
    align-items: center;
    gap: 10px;
  }
  input[type="range"] {
    flex: 1;
    accent-color: var(--accent);
    cursor: pointer;
  }
  select {
    background: var(--surface-2);
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 7px 10px;
    font-size: 0.85rem;
  }
  .step-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .pill {
    padding: 5px 10px;
    font-size: 0.78rem;
    font-family: var(--font-mono);
    border-radius: 6px;
  }
  .pill.active {
    background: var(--accent);
    color: #0b0b0e;
    border-color: var(--accent);
    font-weight: 700;
  }
  .description-box {
    background: var(--surface);
    border: 1px solid var(--border);
    border-left: 4px solid var(--accent);
    border-radius: 10px;
    padding: 14px 18px;
    font-size: 0.98rem;
    line-height: 1.5;
  }
  .stage {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 24px;
    display: flex;
    flex-direction: column;
    gap: 28px;
    min-height: 300px;
  }
  .ds-block {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .ds-label {
    font-family: var(--font-mono);
    font-size: 0.8rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
  }
  .array-wrap {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-start;
    gap: 8px;
    padding-bottom: 4px;
  }
  .cell-col {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    min-width: 58px;
  }
  .cell {
    min-width: 58px;
    height: 50px;
    padding: 0 12px;
    border-radius: 8px;
    border: 2px solid #e0e0e0;
    background: #2d2d2d;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: var(--font-mono);
    font-size: 1rem;
    font-weight: 600;
    transition: transform 0.2s ease, background-color 0.2s ease, border-color 0.2s ease;
  }
  .cell.highlighted {
    border-width: 3px;
    transform: translateY(-2px);
    box-shadow: 0 4px 14px rgba(0, 0, 0, 0.35);
  }
  .cell-idx {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    color: var(--muted);
  }
  .ptr-stack {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 3px;
    margin-top: 2px;
  }
  .ptr-tag {
    font-family: var(--font-mono);
    font-size: 0.75rem;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 5px;
    border: 1px solid;
    white-space: nowrap;
  }
  .empty-state {
    font-family: var(--font-mono);
    font-size: 0.85rem;
    color: var(--muted);
    padding: 12px 16px;
    border: 1px dashed var(--border);
    border-radius: 8px;
    display: inline-block;
  }
  .stack-wrap {
    display: flex;
    flex-direction: column-reverse;
    align-items: flex-start;
    gap: 6px;
  }
  .stack-row {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .badge-muted {
    font-family: var(--font-mono);
    font-size: 0.72rem;
    color: var(--muted);
    background: var(--surface-2);
    padding: 2px 6px;
    border-radius: 4px;
    border: 1px solid var(--border);
  }
  .hashmap-grid {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }
  .kv-card {
    display: flex;
    align-items: center;
    border: 2px solid #e0e0e0;
    border-radius: 8px;
    overflow: hidden;
    font-family: var(--font-mono);
    font-size: 0.9rem;
  }
  .kv-key {
    padding: 8px 12px;
    background: rgba(255, 255, 255, 0.06);
    font-weight: 600;
    border-right: 1px solid rgba(255, 255, 255, 0.15);
  }
  .kv-val { padding: 8px 12px; }
  .matrix-table {
    border-collapse: separate;
    border-spacing: 5px;
    font-family: var(--font-mono);
  }
  .matrix-table th {
    font-size: 0.72rem;
    color: var(--muted);
    font-weight: 500;
    padding: 4px 8px;
  }
  .matrix-table td {
    min-width: 48px;
    height: 42px;
    text-align: center;
    border-radius: 6px;
    border: 2px solid #e0e0e0;
    background: #2d2d2d;
    font-weight: 600;
    padding: 0 8px;
  }
  .linkedlist-wrap {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }
  .ll-arrow {
    font-family: var(--font-mono);
    font-size: 1.2rem;
    color: var(--muted);
    margin-bottom: 20px;
  }
  .svg-container {
    width: 100%;
    overflow-x: auto;
  }
  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    font-size: 0.78rem;
    color: var(--muted);
    padding-top: 6px;
  }
  .legend-item {
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .legend-swatch {
    width: 12px;
    height: 12px;
    border-radius: 3px;
    border: 1.5px solid;
  }
  .hint {
    font-size: 0.76rem;
    color: var(--muted);
    text-align: right;
  }
</style>
</head>
<body>
  <div class="container">
    <header>
      <h1 id="title"></h1>
      <span class="step-badge" id="stepBadge">Step 1 / 1</span>
    </header>

    <div class="controls">
      <button id="prevBtn" title="Previous step (Left Arrow)">← Prev</button>
      <button id="playBtn" class="primary" title="Play / Pause (Space)">▶ Play</button>
      <button id="nextBtn" title="Next step (Right Arrow)">Next →</button>
      <div class="scrubber-wrap">
        <input id="scrubber" type="range" min="0" max="0" value="0" />
      </div>
      <label style="font-size:0.82rem;color:var(--muted)">
        Speed
        <select id="speedSelect">
          <option value="1600">0.5x</option>
          <option value="950" selected>1x</option>
          <option value="450">2x</option>
        </select>
      </label>
    </div>

    <div class="step-pills" id="stepPills"></div>
    <div class="description-box" id="descBox"></div>
    <main class="stage" id="stage"></main>

    <div class="legend" id="legend"></div>
    <div class="hint">Shortcuts: ← / → to step • Space to play/pause • Home / End to jump</div>
  </div>

<script>
const TRACE_DATA = __TRACE_DATA_JSON__;
const PALETTE = __PALETTE_JSON__;
const STEP_COLORS = __STEP_COLORS_JSON__;

let currentIdx = 0;
let timer = null;

function esc(v) {
  return String(v)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function getColor(name) {
  return PALETTE[name] || PALETTE.default;
}

function textColorForFill(hex) {
  if (!hex || hex === "transparent") return "#e6e6eb";
  const c = hex.replace("#", "");
  if (c.length !== 6) return "#e6e6eb";
  const r = parseInt(c.slice(0, 2), 16);
  const g = parseInt(c.slice(2, 4), 16);
  const b = parseInt(c.slice(4, 6), 16);
  const lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return lum > 0.6 ? "#121215" : "#f5f5f7";
}

function cellStyle(colorName) {
  const c = getColor(colorName);
  const fg = textColorForFill(c.fill);
  const cls = colorName && colorName !== "default" ? "highlighted" : "";
  return {
    cls,
    style: `background:${c.fill};border-color:${c.stroke};color:${fg};`,
  };
}

function renderArray(ds) {
  const values = ds.data || [];
  const highlights = ds.highlights || {};
  const pointers = ds.pointers || {};
  const ptrColors = ["pointer_a", "pointer_b", "pointer_c"];

  if (!values.length) {
    return `<div class="empty-state">(empty)</div>`;
  }

  const ptrByIdx = {};
  Object.entries(pointers).forEach(([name, idx], i) => {
    const key = String(idx);
    if (!ptrByIdx[key]) ptrByIdx[key] = [];
    ptrByIdx[key].push({ name, color: getColor(ptrColors[i % ptrColors.length]) });
  });

  const cols = values.map((val, idx) => {
    const hName = highlights[String(idx)] || highlights[idx];
    const st = cellStyle(hName);
    const ptrs = (ptrByIdx[String(idx)] || []).map(p =>
      `<span class="ptr-tag" style="color:${p.color.fill};border-color:${p.color.stroke};background:rgba(0,0,0,0.35)">↑ ${esc(p.name)}</span>`
    ).join("");
    return `
      <div class="cell-col">
        <div class="cell ${st.cls}" style="${st.style}">${esc(val)}</div>
        <div class="cell-idx">${idx}</div>
        ${ptrs ? `<div class="ptr-stack">${ptrs}</div>` : ""}
      </div>
    `;
  }).join("");

  return `<div class="array-wrap">${cols}</div>`;
}

function renderQueue(ds) {
  const values = ds.data || [];
  const highlights = ds.highlights || {};
  if (!values.length) return `<div class="empty-state">(empty)</div>`;

  const cols = values.map((val, idx) => {
    const hName = highlights[String(idx)] || highlights[idx];
    const st = cellStyle(hName);
    const badge = idx === 0 ? "FRONT" : (idx === values.length - 1 ? "REAR" : "");
    return `
      <div class="cell-col">
        <div class="cell ${st.cls}" style="${st.style}">${esc(val)}</div>
        ${badge ? `<span class="badge-muted">${badge}</span>` : ""}
      </div>
    `;
  }).join("");
  return `<div class="array-wrap">${cols}</div>`;
}

function renderStack(ds) {
  const values = ds.data || [];
  const highlights = ds.highlights || {};
  if (!values.length) return `<div class="empty-state">(empty)</div>`;

  const rows = values.map((val, idx) => {
    const hName = highlights[String(idx)] || highlights[idx];
    const st = cellStyle(hName);
    const isTop = idx === values.length - 1;
    return `
      <div class="stack-row">
        <div class="cell ${st.cls}" style="${st.style}">${esc(val)}</div>
        ${isTop ? `<span class="badge-muted">← TOP</span>` : ""}
      </div>
    `;
  }).join("");
  return `<div class="stack-wrap">${rows}</div>`;
}

function renderHashMap(ds) {
  const data = ds.data || {};
  const highlights = ds.highlights || {};
  const entries = Object.entries(data);
  if (!entries.length) return `<div class="empty-state">(empty)</div>`;

  const cards = entries.map(([k, v]) => {
    const c = getColor(highlights[String(k)]);
    const fg = textColorForFill(c.fill);
    return `
      <div class="kv-card" style="background:${c.fill};border-color:${c.stroke};color:${fg};">
        <span class="kv-key">${esc(k)}</span>
        <span class="kv-val">${esc(v)}</span>
      </div>
    `;
  }).join("");
  return `<div class="hashmap-grid">${cards}</div>`;
}

function renderSet(ds) {
  const values = ds.data || [];
  const highlights = ds.highlights || {};
  if (!values.length) return `<div class="empty-state">{ }</div>`;

  const pills = values.map((val, idx) => {
    const hName = highlights[String(idx)] || highlights[idx];
    const st = cellStyle(hName);
    return `<div class="cell ${st.cls}" style="${st.style}border-radius:999px;">${esc(val)}</div>`;
  }).join("");
  return `<div class="array-wrap">${pills}</div>`;
}

function renderMatrix(ds) {
  const grid = ds.data || [];
  const highlights = ds.highlights || {};
  if (!grid.length) return `<div class="empty-state">(empty matrix)</div>`;

  const colCount = grid[0]?.length || 0;
  const header = `<tr><th></th>${Array.from({ length: colCount }, (_, c) => `<th>${c}</th>`).join("")}</tr>`;
  const rows = grid.map((row, r) => {
    const cells = row.map((val, c) => {
      const hName = highlights[`${r},${c}`] || highlights[String(r)];
      const st = cellStyle(hName);
      return `<td style="${st.style}">${esc(val)}</td>`;
    }).join("");
    return `<tr><th>${r}</th>${cells}</tr>`;
  }).join("");
  return `<table class="matrix-table">${header}${rows}</table>`;
}

function renderLinkedList(ds) {
  const nodes = ds.data || ds.nodes || [];
  const highlights = ds.highlights || {};
  const pointers = ds.pointers || {};
  const ptrColors = ["pointer_a", "pointer_b", "pointer_c"];
  if (!nodes.length) return `<div class="empty-state">(empty list)</div>`;

  const ptrByIdx = {};
  Object.entries(pointers).forEach(([name, idx], i) => {
    const key = String(idx);
    if (!ptrByIdx[key]) ptrByIdx[key] = [];
    ptrByIdx[key].push({ name, color: getColor(ptrColors[i % ptrColors.length]) });
  });

  const parts = nodes.map((val, idx) => {
    const hName = highlights[String(idx)] || highlights[idx];
    const st = cellStyle(hName);
    const ptrs = (ptrByIdx[String(idx)] || []).map(p =>
      `<span class="ptr-tag" style="color:${p.color.fill};border-color:${p.color.stroke};background:rgba(0,0,0,0.35)">↑ ${esc(p.name)}</span>`
    ).join("");
    const arrow = idx < nodes.length - 1 ? `<div class="ll-arrow">→</div>` : `<div class="ll-arrow">→ null</div>`;
    return `
      <div class="cell-col">
        <div class="cell ${st.cls}" style="${st.style}border-radius:12px;">${esc(val)}</div>
        <div class="cell-idx">#${idx}</div>
        ${ptrs ? `<div class="ptr-stack">${ptrs}</div>` : ""}
      </div>
      ${arrow}
    `;
  }).join("");
  return `<div class="linkedlist-wrap">${parts}</div>`;
}

function renderTreeSvg(root, highlights, currentNode) {
  if (!root) return `<div class="empty-state">(empty tree)</div>`;
  const nodes = [];
  const edges = [];
  let xCounter = 0;

  function traverse(node, depth) {
    if (!node) return null;
    const left = traverse(node.left, depth + 1);
    const x = xCounter++ * 72 + 40;
    const y = depth * 76 + 38;
    const cur = { val: node.val, x, y };
    nodes.push(cur);
    const right = traverse(node.right, depth + 1);
    if (left) edges.push({ from: cur, to: left });
    if (right) edges.push({ from: cur, to: right });
    return cur;
  }

  traverse(root, 0);
  const width = Math.max(240, xCounter * 72 + 20);
  const maxDepth = Math.max(...nodes.map(n => n.y));
  const height = maxDepth + 44;

  const edgeSvg = edges.map(e =>
    `<line x1="${e.from.x}" y1="${e.from.y}" x2="${e.to.x}" y2="${e.to.y}" stroke="#666675" stroke-width="2" />`
  ).join("");

  const nodeSvg = nodes.map(n => {
    const vStr = String(n.val);
    let hName = highlights[vStr];
    if (currentNode !== undefined && currentNode !== null && vStr === String(currentNode)) {
      hName = "current";
    }
    const c = getColor(hName);
    const fg = textColorForFill(c.fill);
    return `
      <circle cx="${n.x}" cy="${n.y}" r="22" fill="${c.fill}" stroke="${c.stroke}" stroke-width="${hName ? 3 : 2}" />
      <text x="${n.x}" y="${n.y + 5}" text-anchor="middle" fill="${fg}" font-family="var(--font-mono)" font-size="14" font-weight="700">${esc(vStr)}</text>
    `;
  }).join("");

  return `<div class="svg-container"><svg width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">${edgeSvg}${nodeSvg}</svg></div>`;
}

function renderHeap(ds) {
  const values = ds.data || [];
  const highlights = ds.highlights || {};
  if (!values.length) return `<div class="empty-state">(empty heap)</div>`;

  function toTree(i) {
    if (i >= values.length) return null;
    return { val: values[i], left: toTree(2 * i + 1), right: toTree(2 * i + 2) };
  }
  const treeHighlights = {};
  Object.entries(highlights).forEach(([k, v]) => {
    const idx = Number(k);
    if (!Number.isNaN(idx) && idx >= 0 && idx < values.length) {
      treeHighlights[String(values[idx])] = v;
    }
  });
  return renderTreeSvg(toTree(0), treeHighlights, null) + `<div style="margin-top:10px">${renderArray({ ...ds, pointers: {} })}</div>`;
}

function renderGraph(ds) {
  const nodesList = ds.nodes || [];
  const edgesList = ds.edges || [];
  const highlights = ds.highlights || {};
  if (!nodesList.length) return `<div class="empty-state">(empty graph)</div>`;

  const cx = 180, cy = 150, r = 110;
  const pos = {};
  nodesList.forEach((label, i) => {
    const angle = (2 * Math.PI * i) / nodesList.length - Math.PI / 2;
    pos[label] = { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) };
  });

  const edgeSvg = edgesList.map(e => {
    const p1 = pos[e.from], p2 = pos[e.to];
    if (!p1 || !p2) return "";
    const mx = (p1.x + p2.x) / 2, my = (p1.y + p2.y) / 2;
    const weight = e.weight !== undefined ? `<text x="${mx}" y="${my - 4}" fill="#b0b0be" font-size="11" font-family="var(--font-mono)" text-anchor="middle">${esc(e.weight)}</text>` : "";
    return `<line x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}" stroke="#666675" stroke-width="2" marker-end="url(#arrow)" />${weight}`;
  }).join("");

  const nodeSvg = nodesList.map(label => {
    const p = pos[label];
    const c = getColor(highlights[label]);
    const fg = textColorForFill(c.fill);
    return `
      <circle cx="${p.x}" cy="${p.y}" r="22" fill="${c.fill}" stroke="${c.stroke}" stroke-width="${highlights[label] ? 3 : 2}" />
      <text x="${p.x}" y="${p.y + 5}" text-anchor="middle" fill="${fg}" font-family="var(--font-mono)" font-size="14" font-weight="700">${esc(label)}</text>
    `;
  }).join("");

  return `
    <div class="svg-container">
      <svg width="360" height="300" viewBox="0 0 360 300">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="28" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#7a7a8c" />
          </marker>
        </defs>
        ${edgeSvg}${nodeSvg}
      </svg>
    </div>
  `;
}

function renderDataStructure(ds) {
  const type = ds.type || "array";
  const label = ds.label || type;
  let body = "";
  switch (type) {
    case "array": body = renderArray(ds); break;
    case "queue": body = renderQueue(ds); break;
    case "stack": body = renderStack(ds); break;
    case "hashmap":
    case "dict": body = renderHashMap(ds); break;
    case "set": body = renderSet(ds); break;
    case "matrix": body = renderMatrix(ds); break;
    case "linkedlist": body = renderLinkedList(ds); break;
    case "tree": body = renderTreeSvg(ds.data, ds.highlights || {}, ds.current_node); break;
    case "heap":
    case "priority_queue": body = renderHeap(ds); break;
    case "graph": body = renderGraph(ds); break;
    default: body = renderArray(ds);
  }
  return `
    <div class="ds-block">
      <div class="ds-label">${esc(label)} <span style="opacity:0.55">(${esc(type)})</span></div>
      ${body}
    </div>
  `;
}

function renderStep(idx) {
  const steps = TRACE_DATA.steps || [];
  if (!steps.length) return;
  currentIdx = Math.max(0, Math.min(idx, steps.length - 1));
  const step = steps[currentIdx];
  const accent = STEP_COLORS[(step.step_number || currentIdx) % STEP_COLORS.length].fill;

  document.getElementById("stepBadge").textContent = `Step ${step.step_number ?? currentIdx + 1} / ${steps.length}`;
  document.getElementById("stepBadge").style.color = accent;
  document.getElementById("scrubber").value = currentIdx;
  document.getElementById("prevBtn").disabled = currentIdx === 0;
  document.getElementById("nextBtn").disabled = currentIdx === steps.length - 1;

  const descBox = document.getElementById("descBox");
  descBox.style.borderLeftColor = accent;
  descBox.textContent = step.description || `Step ${step.step_number ?? currentIdx + 1}`;

  document.querySelectorAll(".pill").forEach((el, i) => {
    el.classList.toggle("active", i === currentIdx);
    el.style.background = i === currentIdx ? accent : "";
    el.style.borderColor = i === currentIdx ? accent : "";
  });

  const stage = document.getElementById("stage");
  stage.innerHTML = (step.data_structures || []).map(renderDataStructure).join("");
}

function togglePlay() {
  const btn = document.getElementById("playBtn");
  if (timer) {
    clearInterval(timer);
    timer = null;
    btn.textContent = "▶ Play";
    return;
  }
  if (currentIdx >= TRACE_DATA.steps.length - 1) currentIdx = -1;
  btn.textContent = "⏸ Pause";
  const delay = Number(document.getElementById("speedSelect").value) || 950;
  timer = setInterval(() => {
    if (currentIdx >= TRACE_DATA.steps.length - 1) {
      togglePlay();
      return;
    }
    renderStep(currentIdx + 1);
  }, delay);
}

function init() {
  document.getElementById("title").textContent = TRACE_DATA.title || "Algorithm Trace";
  const steps = TRACE_DATA.steps || [];
  const scrubber = document.getElementById("scrubber");
  scrubber.max = Math.max(0, steps.length - 1);

  const pills = document.getElementById("stepPills");
  pills.innerHTML = steps.map((s, i) =>
    `<button class="pill" data-idx="${i}">Step ${s.step_number ?? i + 1}</button>`
  ).join("");
  pills.addEventListener("click", (e) => {
    const btn = e.target.closest(".pill");
    if (btn) renderStep(Number(btn.dataset.idx));
  });

  document.getElementById("prevBtn").addEventListener("click", () => renderStep(currentIdx - 1));
  document.getElementById("nextBtn").addEventListener("click", () => renderStep(currentIdx + 1));
  document.getElementById("playBtn").addEventListener("click", togglePlay);
  scrubber.addEventListener("input", (e) => renderStep(Number(e.target.value)));
  document.getElementById("speedSelect").addEventListener("change", () => {
    if (timer) { togglePlay(); togglePlay(); }
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight") renderStep(currentIdx + 1);
    else if (e.key === "ArrowLeft") renderStep(currentIdx - 1);
    else if (e.key === "Home") renderStep(0);
    else if (e.key === "End") renderStep(steps.length - 1);
    else if (e.key === " " && document.activeElement.tagName !== "BUTTON") {
      e.preventDefault();
      togglePlay();
    }
  });

  const legendKeys = ["current", "highlighted", "visited", "found", "comparing", "swapping"];
  document.getElementById("legend").innerHTML = legendKeys.map(k => {
    const c = getColor(k);
    return `<div class="legend-item"><span class="legend-swatch" style="background:${c.fill};border-color:${c.stroke}"></span>${k}</div>`;
  }).join("");

  renderStep(0);
}

init();
</script>
</body>
</html>
"""


def render_trace_to_html(
    title: str,
    steps: list[dict[str, Any]],
    filepath: Path,
) -> Path:
    """Write a self-contained interactive HTML step-player for an algorithm trace."""
    trace_payload = {"title": title, "steps": steps}
    safe_page_title = (
        title.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )

    html = (
        _HTML_TEMPLATE
        .replace("__PAGE_TITLE__", safe_page_title)
        .replace("__TRACE_DATA_JSON__", json.dumps(trace_payload))
        .replace("__PALETTE_JSON__", json.dumps(PALETTE))
        .replace("__STEP_COLORS_JSON__", json.dumps(_STEP_COLORS))
    )

    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(html, encoding="utf-8")

    logger.info("Wrote interactive HTML trace (%d steps) to %s", len(steps), filepath)
    return filepath.resolve()
