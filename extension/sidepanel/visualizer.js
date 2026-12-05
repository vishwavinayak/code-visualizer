// Shared step-by-step algorithm trace renderer and player.
//
// Single source of truth for rendering. It is used by the Chrome side panel AND
// embedded verbatim into standalone HTML exports by
// src/code_visualizer/html_renderer.py, so it must stay dependency-free, must not
// touch `document` at module load, and must never contain a closing script tag.

export const PALETTE = {
  default: { fill: "#2d2d2d", stroke: "#e0e0e0" },
  highlighted: { fill: "#4fc3f7", stroke: "#0288d1" },
  visited: { fill: "#546e7a", stroke: "#37474f" },
  current: { fill: "#ff7043", stroke: "#e64a19" },
  pointer_a: { fill: "#66bb6a", stroke: "#388e3c" },
  pointer_b: { fill: "#ab47bc", stroke: "#7b1fa2" },
  pointer_c: { fill: "#ffca28", stroke: "#ff8f00" },
  success: { fill: "#4caf50", stroke: "#2e7d32" },
  error: { fill: "#ef5350", stroke: "#c62828" },
  comparing: { fill: "#ffa726", stroke: "#ef6c00" },
  swapping: { fill: "#ec407a", stroke: "#c2185b" },
  found: { fill: "#ffd54f", stroke: "#ff8f00" },
};

const STEP_COLORS = ["#4fc3f7", "#66bb6a", "#ab47bc", "#ffca28", "#ff7043", "#ec407a", "#26c6da", "#d4e157"];
const POINTER_COLOR_ORDER = ["pointer_a", "pointer_b", "pointer_c", "highlighted", "swapping", "current"];

const KNOWN_TYPES = new Set([
  "array", "queue", "stack", "hashmap", "set", "matrix",
  "linkedlist", "tree", "heap", "priority_queue", "graph",
]);

const TYPE_ALIASES = {
  dict: "hashmap", map: "hashmap", hash_map: "hashmap", hashtable: "hashmap", counter: "hashmap",
  object: "hashmap", defaultdict: "hashmap",
  list: "array", vector: "array", string: "array", str: "array", dp: "array",
  deque: "queue",
  hashset: "set", hash_set: "set",
  grid: "matrix", "2d_array": "matrix", board: "matrix", table: "matrix",
  linked_list: "linkedlist", list_node: "linkedlist", listnode: "linkedlist",
  binary_tree: "tree", bst: "tree", treenode: "tree", tree_node: "tree",
  min_heap: "heap", max_heap: "heap", heapq: "heap",
  pq: "priority_queue", priorityqueue: "priority_queue",
};

// ---------------------------------------------------------------------------
// Formatting helpers
// ---------------------------------------------------------------------------

function fmt(v) {
  if (v === null) return "null";
  if (v === undefined) return "";
  if (typeof v === "object") {
    try { return JSON.stringify(v); } catch { return String(v); }
  }
  return String(v);
}

function esc(v) {
  return fmt(v)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function same(a, b) {
  return a === b || fmt(a) === fmt(b);
}

function isObj(v) {
  return v !== null && typeof v === "object" && !Array.isArray(v);
}

function getColor(name) {
  return PALETTE[name] || PALETTE.default;
}

function textColorForFill(hex) {
  const c = String(hex || "").replace("#", "");
  if (c.length !== 6) return "#e6e6eb";
  const r = parseInt(c.slice(0, 2), 16);
  const g = parseInt(c.slice(2, 4), 16);
  const b = parseInt(c.slice(4, 6), 16);
  return (0.299 * r + 0.587 * g + 0.114 * b) / 255 > 0.6 ? "#121215" : "#f5f5f7";
}

function cellStyle(colorName) {
  const c = getColor(colorName);
  const cls = colorName && PALETTE[colorName] && colorName !== "default" ? "highlighted" : "";
  return { cls, style: `background:${c.fill};border-color:${c.stroke};color:${textColorForFill(c.fill)};` };
}

function empty(text) {
  return `<div class="empty-state">${esc(text)}</div>`;
}

// Pointer colors are assigned per pointer *name* in order of first appearance
// across the whole trace, so `l` and `r` keep their colors on every step.
let pointerColors = new Map();

export function resetPointerColors(names = []) {
  pointerColors = new Map();
  names.forEach(pointerColor);
}

function pointerColor(name) {
  if (!pointerColors.has(name)) {
    pointerColors.set(name, getColor(POINTER_COLOR_ORDER[pointerColors.size % POINTER_COLOR_ORDER.length]));
  }
  return pointerColors.get(name);
}

function ptrTag(name, arrow = "↑") {
  const c = pointerColor(name);
  return `<span class="ptr-tag" style="color:${c.fill};border-color:${c.stroke}">${arrow} ${esc(name)}</span>`;
}

// ---------------------------------------------------------------------------
// Normalization: make LLM / user supplied traces safe and predictable to render
// ---------------------------------------------------------------------------

function normKey(k) {
  return String(k).replace(/[\s()[\]]/g, "");
}

function normHighlights(h) {
  const out = {};
  if (Array.isArray(h)) {
    h.forEach((k) => { out[normKey(k)] = "highlighted"; });
  } else if (isObj(h)) {
    Object.entries(h).forEach(([k, v]) => {
      out[normKey(k)] = typeof v === "string" && PALETTE[v] ? v : "highlighted";
    });
  }
  return out;
}

function normPointers(p) {
  if (!isObj(p)) return {};
  const out = {};
  Object.entries(p).forEach(([name, v]) => {
    if (v === null || v === undefined || v === "") return;
    out[name] = v;
  });
  return out;
}

function toList(data) {
  if (Array.isArray(data)) return data;
  if (data === null || data === undefined) return [];
  if (typeof data === "string") return [...data];
  if (isObj(data)) return Object.keys(data);
  return [data];
}

function normalizeDs(ds) {
  if (!isObj(ds)) return null;
  let type = String(ds.type || "array").toLowerCase().trim().replace(/[\s-]+/g, "_");
  type = TYPE_ALIASES[type] || type;
  if (!KNOWN_TYPES.has(type)) type = "array";

  let data = ds.data;
  if (type === "hashmap") {
    if (Array.isArray(data)) data = Object.fromEntries(data.filter((e) => Array.isArray(e) && e.length >= 2));
    else if (!isObj(data)) data = {};
  } else if (type === "matrix") {
    data = toList(data).map((row) => toList(row));
  } else if (type === "tree" || type === "graph") {
    // Shapes resolved by buildTree / buildGraph.
  } else {
    data = toList(data);
  }

  return {
    ...ds,
    type,
    data,
    label: String(ds.label || ds.name || type),
    highlights: normHighlights(ds.highlights),
    pointers: normPointers(ds.pointers),
  };
}

function toLine(v) {
  const n = Number(v);
  return Number.isInteger(n) && n > 0 ? n : null;
}

/** Validate and normalize a raw trace. Throws if it has no usable steps. */
export function normalizeTrace(raw) {
  if (Array.isArray(raw)) raw = { steps: raw };
  if (!isObj(raw) || !Array.isArray(raw.steps)) {
    throw new Error("Trace JSON is missing a 'steps' array.");
  }
  const steps = raw.steps.filter(isObj).map((s, i) => ({
    step_number: i + 1,
    description: fmt(s.description ?? "").trim(),
    line: toLine(s.line ?? s.code_line ?? s.lineno),
    variables: isObj(s.variables) ? s.variables : {},
    data_structures: (Array.isArray(s.data_structures) ? s.data_structures : [])
      .map(normalizeDs)
      .filter(Boolean),
  }));
  if (!steps.length) throw new Error("Trace has no steps.");
  return {
    title: fmt(raw.title || "Algorithm Trace"),
    code: typeof raw.code === "string" ? raw.code : undefined,
    steps,
  };
}

// ---------------------------------------------------------------------------
// Trees & graphs
// ---------------------------------------------------------------------------

/**
 * Build a binary tree of {key, val, left, right}.
 * - LeetCode level-order list ([3,9,20,null,null,15,7]): key = list position.
 * - Nested {val,left,right}: key = node.id if given, else String(val).
 */
export function buildTree(data) {
  if (Array.isArray(data)) {
    if (!data.length || data[0] === null || data[0] === undefined) return null;
    const mk = (i) => ({ key: String(i), val: data[i], left: null, right: null });
    const root = mk(0);
    const queue = [root];
    let head = 0;
    let i = 1;
    while (head < queue.length && i < data.length) {
      const node = queue[head++];
      if (i < data.length) {
        if (data[i] !== null && data[i] !== undefined) { node.left = mk(i); queue.push(node.left); }
        i++;
      }
      if (i < data.length) {
        if (data[i] !== null && data[i] !== undefined) { node.right = mk(i); queue.push(node.right); }
        i++;
      }
    }
    return root;
  }
  if (isObj(data)) {
    const conv = (n, depth) => {
      if (!isObj(n) || depth > 64) return null;
      return {
        key: n.id !== undefined && n.id !== null ? String(n.id) : String(n.val),
        val: n.val,
        left: conv(n.left, depth + 1),
        right: conv(n.right, depth + 1),
      };
    };
    return conv(data, 0);
  }
  return null;
}

function flattenTree(root) {
  const out = [];
  const walk = (n) => { if (!n) return; out.push(n); walk(n.left); walk(n.right); };
  walk(root);
  return out;
}

/** Map highlight/pointer keys onto node keys; keys that match no node key fall back to matching by value. */
function resolveTreeKeys(nodes, mapping) {
  const keys = new Set(nodes.map((n) => n.key));
  const out = {};
  Object.entries(mapping).forEach(([k, v]) => {
    const kk = normKey(k);
    if (keys.has(kk)) {
      (out[kk] ||= []).push(v);
    } else {
      nodes.filter((n) => fmt(n.val) === kk).forEach((n) => (out[n.key] ||= []).push(v));
    }
  });
  return out;
}

/** Normalize nodes/edges/adjacency-list input into {nodes, edges, directed}. */
export function buildGraph(ds) {
  const nodes = (Array.isArray(ds.nodes) ? ds.nodes : []).map(String);
  const edges = [];
  const raw = Array.isArray(ds.edges) ? ds.edges : [];
  raw.forEach((e) => {
    if (Array.isArray(e) && e.length >= 2) {
      edges.push({ from: String(e[0]), to: String(e[1]), weight: e[2] });
    } else if (isObj(e)) {
      const from = e.from ?? e.u ?? e.source;
      const to = e.to ?? e.v ?? e.target;
      if (from !== undefined && to !== undefined) edges.push({ from: String(from), to: String(to), weight: e.weight ?? e.w });
    }
  });

  const adj = ds.adjacency ?? ds.data;
  if (!raw.length && adj && typeof adj === "object") {
    const entries = Array.isArray(adj) ? adj.map((nbrs, i) => [String(i), nbrs]) : Object.entries(adj);
    entries.forEach(([u, nbrs]) => {
      if (!nodes.includes(u)) nodes.push(u);
      toList(nbrs).forEach((v) => {
        if (Array.isArray(v)) edges.push({ from: u, to: String(v[0]), weight: v[1] });
        else edges.push({ from: u, to: String(v) });
      });
    });
  }

  edges.forEach((e) => {
    if (!nodes.includes(e.from)) nodes.push(e.from);
    if (!nodes.includes(e.to)) nodes.push(e.to);
  });

  const directed = ds.directed === undefined ? true : Boolean(ds.directed);
  let finalEdges = edges;
  if (!directed) {
    const seen = new Set();
    finalEdges = edges.filter((e) => {
      const key = [e.from, e.to].sort().join("\u0000") + "\u0000" + fmt(e.weight);
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }
  return { nodes, edges: finalEdges, directed };
}

// ---------------------------------------------------------------------------
// Step diffing: what changed since the previous step?
// ---------------------------------------------------------------------------

function multisetDiff(prev, cur) {
  const counts = new Map();
  prev.forEach((v) => counts.set(fmt(v), (counts.get(fmt(v)) || 0) + 1));
  const changed = new Set();
  cur.forEach((v, i) => {
    const k = fmt(v);
    if (counts.get(k) > 0) counts.set(k, counts.get(k) - 1);
    else changed.add(String(i));
  });
  const removed = [];
  counts.forEach((n, k) => { for (let j = 0; j < n; j++) removed.push(k); });
  return { changed, removed };
}

/**
 * Compare a data structure with the same-labelled one from the previous step.
 * Returns {changed: Set<key>, removed: string[]}; keys match the renderer's cell keys.
 */
export function diffDs(prev, cur) {
  const changed = new Set();
  const removed = [];
  if (!prev || !cur || prev.type !== cur.type) return { changed, removed };

  switch (cur.type) {
    case "queue":
    case "set":
      return multisetDiff(toList(prev.data), toList(cur.data));
    case "stack": {
      const a = toList(prev.data), b = toList(cur.data);
      b.forEach((v, i) => { if (i >= a.length || !same(a[i], v)) changed.add(String(i)); });
      for (let i = b.length; i < a.length; i++) removed.push(fmt(a[i]));
      break;
    }
    case "array":
    case "linkedlist":
    case "heap":
    case "priority_queue": {
      const a = toList(prev.data), b = toList(cur.data);
      b.forEach((v, i) => { if (i >= a.length || !same(a[i], v)) changed.add(String(i)); });
      break;
    }
    case "hashmap": {
      const a = isObj(prev.data) ? prev.data : {}, b = isObj(cur.data) ? cur.data : {};
      Object.entries(b).forEach(([k, v]) => {
        if (!Object.prototype.hasOwnProperty.call(a, k) || !same(a[k], v)) changed.add(k);
      });
      Object.keys(a).forEach((k) => { if (!Object.prototype.hasOwnProperty.call(b, k)) removed.push(k); });
      break;
    }
    case "matrix": {
      const a = toList(prev.data), b = toList(cur.data);
      b.forEach((row, r) => toList(row).forEach((v, c) => {
        const pr = toList(a[r]);
        if (c >= pr.length || !same(pr[c], v)) changed.add(`${r},${c}`);
      }));
      break;
    }
    case "tree": {
      const before = new Map(flattenTree(buildTree(prev.data)).map((n) => [n.key, n.val]));
      flattenTree(buildTree(cur.data)).forEach((n) => {
        if (!before.has(n.key) || !same(before.get(n.key), n.val)) changed.add(n.key);
      });
      break;
    }
    default:
      break;
  }
  return { changed, removed };
}

function diffVariables(prev, cur) {
  const changed = new Set();
  if (!prev) return changed;
  Object.entries(cur).forEach(([k, v]) => {
    if (!Object.prototype.hasOwnProperty.call(prev, k) || !same(prev[k], v)) changed.add(k);
  });
  return changed;
}

// ---------------------------------------------------------------------------
// Renderers (pure: data in, HTML string out)
// ---------------------------------------------------------------------------

function groupPointers(pointers, len) {
  const at = {};
  const off = [];
  Object.entries(pointers || {}).forEach(([name, raw]) => {
    const idx = Number(raw);
    if (!Number.isInteger(idx)) return;
    if (idx < 0 || idx >= len) off.push({ name, idx });
    else (at[idx] ||= []).push(name);
  });
  return { at, off };
}

function cellCol({ val, hName, changed, idxLabel, ptrs = [], extraStyle = "", badge = "" }) {
  const st = cellStyle(hName);
  return `
    <div class="cell-col">
      <div class="cell ${st.cls} ${changed ? "changed" : ""}" style="${st.style}${extraStyle}">${esc(val)}</div>
      ${idxLabel !== undefined ? `<div class="cell-idx">${esc(idxLabel)}</div>` : ""}
      ${badge ? `<span class="badge-muted">${badge}</span>` : ""}
      ${ptrs.length ? `<div class="ptr-stack">${ptrs.map((p) => ptrTag(p)).join("")}</div>` : ""}
    </div>`;
}

function ghostCol(p) {
  return `
    <div class="cell-col ghost" title="${esc(p.name)} = ${p.idx} (out of range)">
      <div class="cell ghost-cell">·</div>
      <div class="cell-idx">${p.idx}</div>
      <div class="ptr-stack">${ptrTag(p.name)}</div>
    </div>`;
}

function removedRow(removed, verb = "removed") {
  if (!removed?.length) return "";
  return `<div class="removed-row">${verb}: ${removed.map((v) => `<span class="removed-tag">${esc(v)}</span>`).join("")}</div>`;
}

function renderArray(ds, ch) {
  const values = ds.data;
  const { at, off } = groupPointers(ds.pointers, values.length);
  if (!values.length && !off.length) return empty("[ ]");
  const cols = values.map((val, i) => cellCol({
    val, hName: ds.highlights[i], changed: ch.changed.has(String(i)), idxLabel: i, ptrs: at[i],
  }));
  const before = off.filter((p) => p.idx < 0).sort((a, b) => a.idx - b.idx).map(ghostCol);
  const after = off.filter((p) => p.idx >= 0).sort((a, b) => a.idx - b.idx).map(ghostCol);
  return `<div class="array-wrap">${before.join("")}${cols.join("")}${after.join("")}</div>`;
}

function renderQueue(ds, ch) {
  const values = ds.data;
  if (!values.length) return empty("(empty)") + removedRow(ch.removed, "dequeued");
  const cols = values.map((val, i) => {
    const badge = values.length === 1 ? "FRONT·REAR" : i === 0 ? "FRONT" : i === values.length - 1 ? "REAR" : "";
    return cellCol({ val, hName: ds.highlights[i], changed: ch.changed.has(String(i)), badge });
  });
  return `<div class="array-wrap">${cols.join("")}</div>${removedRow(ch.removed)}`;
}

function renderStack(ds, ch) {
  const values = ds.data;
  if (!values.length) return empty("(empty)") + removedRow(ch.removed, "popped");
  const rows = values.map((val, i) => {
    const st = cellStyle(ds.highlights[i]);
    return `
      <div class="stack-row">
        <div class="cell ${st.cls} ${ch.changed.has(String(i)) ? "changed" : ""}" style="${st.style}">${esc(val)}</div>
        ${i === values.length - 1 ? `<span class="badge-muted">← TOP</span>` : ""}
      </div>`;
  });
  return `<div class="stack-wrap">${rows.join("")}</div>${removedRow(ch.removed, "popped")}`;
}

function renderHashMap(ds, ch) {
  const entries = Object.entries(ds.data);
  if (!entries.length) return empty("{ }") + removedRow(ch.removed, "deleted");
  const cards = entries.map(([k, v]) => {
    const c = getColor(ds.highlights[normKey(k)]);
    return `
      <div class="kv-card ${ch.changed.has(k) ? "changed" : ""}" style="background:${c.fill};border-color:${c.stroke};color:${textColorForFill(c.fill)};">
        <span class="kv-key">${esc(k)}</span>
        <span class="kv-val">${esc(v)}</span>
      </div>`;
  });
  return `<div class="hashmap-grid">${cards.join("")}</div>${removedRow(ch.removed, "deleted")}`;
}

function renderSet(ds, ch) {
  const values = ds.data;
  if (!values.length) return empty("{ }") + removedRow(ch.removed);
  const pills = values.map((val, i) => {
    const st = cellStyle(ds.highlights[i] || ds.highlights[normKey(fmt(val))]);
    return `<div class="cell ${st.cls} ${ch.changed.has(String(i)) ? "changed" : ""}" style="${st.style}border-radius:999px;">${esc(val)}</div>`;
  });
  return `<div class="array-wrap">${pills.join("")}</div>${removedRow(ch.removed)}`;
}

function matrixPointerMap(pointers) {
  const out = {};
  Object.entries(pointers).forEach(([name, v]) => {
    let r, c;
    if (Array.isArray(v)) [r, c] = v;
    else if (isObj(v)) ({ r, c } = v);
    else if (typeof v === "string") [r, c] = normKey(v).split(",");
    r = Number(r); c = Number(c);
    if (Number.isInteger(r) && Number.isInteger(c)) (out[`${r},${c}`] ||= []).push(name);
  });
  return out;
}

function renderMatrix(ds, ch) {
  const grid = ds.data;
  if (!grid.length) return empty("(empty matrix)");
  const cols = Math.max(...grid.map((row) => row.length));
  const ptrs = matrixPointerMap(ds.pointers);
  const header = `<tr><th></th>${Array.from({ length: cols }, (_, c) => `<th>${c}</th>`).join("")}</tr>`;
  const rows = grid.map((row, r) => `<tr><th>${r}</th>${row.map((val, c) => {
    const key = `${r},${c}`;
    const st = cellStyle(ds.highlights[key] || ds.highlights[String(r)]);
    const names = ptrs[key];
    const tag = names ? `<sup class="mx-ptr" style="color:${pointerColor(names[0]).fill}">${esc(names.join(","))}</sup>` : "";
    return `<td class="${ch.changed.has(key) ? "changed" : ""}" style="${st.style}">${esc(val)}${tag}</td>`;
  }).join("")}</tr>`).join("");
  return `<div class="matrix-scroll"><table class="matrix-table">${header}${rows}</table></div>`;
}

function renderLinkedList(ds, ch) {
  const nodes = ds.data.length ? ds.data : toList(ds.nodes);
  if (!nodes.length) return empty("null");
  const { at, off } = groupPointers(ds.pointers, nodes.length);
  const connections = (Array.isArray(ds.connections) ? ds.connections : [])
    .filter((c) => Array.isArray(c) && c.length >= 2)
    .map(([a, b]) => [Number(a), Number(b)]);
  const last = nodes.length - 1;
  const tailLink = connections.find(([a]) => a === last);
  const others = connections.filter((c) => c !== tailLink);

  const parts = nodes.map((val, i) => {
    let arrow = `<div class="ll-arrow">→</div>`;
    if (i === last) {
      arrow = tailLink
        ? `<div class="ll-arrow ll-cycle" title="tail.next points back to node #${tailLink[1]}">→ #${tailLink[1]} ↺</div>`
        : `<div class="ll-arrow">→ null</div>`;
    }
    return cellCol({
      val, hName: ds.highlights[i], changed: ch.changed.has(String(i)), idxLabel: `#${i}`,
      ptrs: at[i], extraStyle: "border-radius:12px;",
    }) + arrow;
  });
  const nullPtrs = off.length
    ? `<div class="removed-row">at null: ${off.map((p) => ptrTag(p.name, "•")).join(" ")}</div>`
    : "";
  const extra = others.length
    ? `<div class="removed-row">links: ${others.map(([a, b]) => `<span class="badge-muted">#${a} → #${b}</span>`).join(" ")}</div>`
    : "";
  return `<div class="linkedlist-wrap">${parts.join("")}</div>${nullPtrs}${extra}`;
}

let svgUid = 0;

function nodeCircle(x, y, r, label, hName, changed, extraLabel = "") {
  const c = getColor(hName);
  const text = fmt(label);
  const size = text.length > 4 ? 10 : text.length > 2 ? 12 : 14;
  return `
    ${changed ? `<circle cx="${x}" cy="${y}" r="${r + 5}" class="svg-changed" />` : ""}
    <circle cx="${x}" cy="${y}" r="${r}" fill="${c.fill}" stroke="${c.stroke}" stroke-width="${hName ? 3 : 2}" />
    <text x="${x}" y="${y}" text-anchor="middle" dominant-baseline="central" fill="${textColorForFill(c.fill)}"
      font-family="var(--font-mono)" font-size="${size}" font-weight="700">${esc(text.length > 7 ? text.slice(0, 6) + "…" : text)}</text>
    ${extraLabel}`;
}

function renderTree(root, highlights, pointers, currentNode, changed) {
  if (!root) return empty("(empty tree)");
  const SX = 46, SY = 64, R = 18, PAD = 28;
  const nodes = [];
  const edges = [];
  let col = 0;
  const walk = (n, depth) => {
    if (!n || depth > 64) return null;
    const left = walk(n.left, depth + 1);
    const me = { key: n.key, val: n.val, x: PAD + col++ * SX, y: PAD + depth * SY };
    nodes.push(me);
    const right = walk(n.right, depth + 1);
    if (left) edges.push([me, left]);
    if (right) edges.push([me, right]);
    return me;
  };
  walk(root, 0);

  const hl = resolveTreeKeys(nodes, highlights);
  const ptr = {};
  Object.entries(pointers).forEach(([name, k]) => {
    Object.keys(resolveTreeKeys(nodes, { [fmt(k)]: name })).forEach((key) => (ptr[key] ||= []).push(name));
  });
  if (currentNode !== undefined && currentNode !== null && currentNode !== "") {
    Object.keys(resolveTreeKeys(nodes, { [currentNode]: "current" })).forEach((k) => { hl[k] = ["current"]; });
  }

  const hasPtrs = Object.keys(ptr).length > 0;
  const width = Math.max(160, PAD * 2 + (col - 1) * SX);
  const height = Math.max(...nodes.map((n) => n.y)) + PAD + (hasPtrs ? 18 : 0);

  const edgeSvg = edges.map(([a, b]) =>
    `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="#666675" stroke-width="2" />`).join("");
  const nodeSvg = nodes.map((n) => {
    const names = ptr[n.key];
    const label = names
      ? `<text x="${n.x}" y="${n.y + R + 13}" text-anchor="middle" font-family="var(--font-mono)" font-size="11" font-weight="700"
           fill="${pointerColor(names[0]).fill}">${esc(names.join(","))}</text>`
      : "";
    return nodeCircle(n.x, n.y, R, n.val, hl[n.key]?.[0], changed.has(n.key), label);
  }).join("");

  return `<div class="svg-container"><svg viewBox="0 0 ${width} ${height}" style="width:100%;max-width:${width}px;height:auto">${edgeSvg}${nodeSvg}</svg></div>`;
}

function renderHeap(ds, ch) {
  const values = ds.data;
  if (!values.length) return empty("(empty heap)");
  // A heap is a complete binary tree: level-order build keys every node by its array index,
  // so duplicate values never collide.
  const tree = renderTree(buildTree(values), ds.highlights, {}, null, ch.changed);
  return `${tree}<div style="margin-top:8px">${renderArray({ ...ds, pointers: {} }, ch)}</div>`;
}

function renderGraph(ds) {
  const { nodes, edges, directed } = buildGraph(ds);
  if (!nodes.length) return empty("(empty graph)");

  const uid = ++svgUid;
  const NR = 18;
  const R = nodes.length === 1 ? 0 : Math.min(220, Math.max(80, nodes.length * 15));
  const size = 2 * (R + NR + 18);
  const cx = size / 2, cy = size / 2;
  const pos = {};
  nodes.forEach((label, i) => {
    const angle = (2 * Math.PI * i) / nodes.length - Math.PI / 2;
    pos[label] = { x: cx + R * Math.cos(angle), y: cy + R * Math.sin(angle) };
  });

  const hlEdges = new Set();
  (Array.isArray(ds.highlighted_edges) ? ds.highlighted_edges : []).forEach((e) => {
    if (!Array.isArray(e) || e.length < 2) return;
    hlEdges.add(`${e[0]}\u0000${e[1]}`);
    if (!directed) hlEdges.add(`${e[1]}\u0000${e[0]}`);
  });

  const edgeSvg = edges.map((e) => {
    const p1 = pos[e.from], p2 = pos[e.to];
    if (!p1 || !p2 || e.from === e.to) return "";
    const dx = p2.x - p1.x, dy = p2.y - p1.y;
    const len = Math.hypot(dx, dy) || 1;
    const ux = dx / len, uy = dy / len;
    const x1 = p1.x + ux * NR, y1 = p1.y + uy * NR;
    const x2 = p2.x - ux * (NR + (directed ? 2 : 0)), y2 = p2.y - uy * (NR + (directed ? 2 : 0));
    const hot = hlEdges.has(`${e.from}\u0000${e.to}`);
    const stroke = hot ? PALETTE.found.fill : "#666675";
    const marker = directed ? `marker-end="url(#arrow-${uid}${hot ? "-hot" : ""})"` : "";
    const weight = e.weight !== undefined && e.weight !== null
      ? `<text x="${(x1 + x2) / 2 - uy * 10}" y="${(y1 + y2) / 2 + ux * 10}" text-anchor="middle" dominant-baseline="central"
           font-size="11" font-family="var(--font-mono)" fill="${hot ? PALETTE.found.fill : "#b0b0be"}"
           stroke="var(--surface)" stroke-width="4" paint-order="stroke">${esc(e.weight)}</text>`
      : "";
    return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${hot ? 3.5 : 2}" ${marker} />${weight}`;
  }).join("");

  const nodeSvg = nodes.map((label) => nodeCircle(pos[label].x, pos[label].y, NR, label, ds.highlights[normKey(label)], false)).join("");
  const markers = directed
    ? `<defs>
        <marker id="arrow-${uid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#8a8a9c" />
        </marker>
        <marker id="arrow-${uid}-hot" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="${PALETTE.found.fill}" />
        </marker>
      </defs>`
    : "";

  return `<div class="svg-container"><svg viewBox="0 0 ${size} ${size}" style="width:100%;max-width:${size}px;height:auto">${markers}${edgeSvg}${nodeSvg}</svg></div>`;
}

const RENDERERS = {
  array: renderArray,
  queue: renderQueue,
  stack: renderStack,
  hashmap: renderHashMap,
  set: renderSet,
  matrix: renderMatrix,
  linkedlist: renderLinkedList,
  tree: (ds, ch) => renderTree(buildTree(ds.data), ds.highlights, ds.pointers, ds.current_node, ch.changed),
  heap: renderHeap,
  priority_queue: renderHeap,
  graph: renderGraph,
};

/** Render one (normalized) data structure. `prevDs` is the same structure from the previous step, if any. */
export function renderDataStructure(ds, prevDs = null) {
  let body;
  try {
    const ch = diffDs(prevDs, ds);
    body = (RENDERERS[ds.type] || renderArray)(ds, ch);
  } catch (err) {
    body = `<div class="empty-state render-error">Could not render this ${esc(ds.type)}: ${esc(err?.message || err)}</div>`;
  }
  return `
    <div class="ds-block">
      <div class="ds-label">${esc(ds.label)} <span class="ds-type">${esc(ds.type)}</span></div>
      ${body}
    </div>`;
}

function renderVariables(vars, prevVars) {
  const entries = Object.entries(vars || {});
  if (!entries.length) return "";
  const changed = diffVariables(prevVars, vars);
  return `
    <div class="ds-block">
      <div class="ds-label">variables</div>
      <div class="vars">${entries.map(([k, v]) =>
        `<span class="var-chip ${changed.has(k) ? "changed" : ""}"><span class="var-name">${esc(k)}</span> = <span class="var-val">${esc(v)}</span></span>`
      ).join("")}</div>
    </div>`;
}

function dsKey(ds) {
  return `${ds.type}\u0000${ds.label}`;
}

/** Render the full stage HTML for step `idx` of a normalized trace. */
export function renderStepHtml(trace, idx) {
  const step = trace.steps[idx];
  const prev = idx > 0 ? trace.steps[idx - 1] : null;
  const prevByKey = new Map((prev?.data_structures || []).map((d) => [dsKey(d), d]));
  const vars = renderVariables(step.variables, prev ? prev.variables : null);
  const blocks = step.data_structures.map((ds) => renderDataStructure(ds, prev ? prevByKey.get(dsKey(ds)) || null : null));
  if (!vars && !blocks.length) return empty("(no data structures in this step)");
  return vars + blocks.join("");
}

function collectPointerNames(trace) {
  const names = [];
  trace.steps.forEach((s) => s.data_structures.forEach((ds) => {
    Object.keys(ds.pointers || {}).forEach((n) => { if (!names.includes(n)) names.push(n); });
  }));
  return names;
}

// ---------------------------------------------------------------------------
// Player
// ---------------------------------------------------------------------------

const LEGEND_KEYS = ["current", "comparing", "highlighted", "visited", "found", "swapping"];

export function createVisualizerPlayer(dom) {
  let trace = null;
  let currentIdx = 0;
  let timer = null;

  function renderCode(code) {
    if (!dom.codePanel) return;
    if (!code) {
      dom.codePanel.classList.add("hidden");
      dom.codePanel.innerHTML = "";
      return;
    }
    dom.codePanel.innerHTML = code.split("\n").map((line, i) =>
      `<div class="code-line" data-line="${i + 1}"><span class="ln">${i + 1}</span><span class="lc">${esc(line) || " "}</span></div>`
    ).join("");
    dom.codePanel.classList.remove("hidden");
  }

  function highlightLine(line) {
    if (!dom.codePanel || dom.codePanel.classList.contains("hidden")) return;
    dom.codePanel.querySelector(".code-line.active")?.classList.remove("active");
    if (!line) return;
    const el = dom.codePanel.querySelector(`.code-line[data-line="${line}"]`);
    if (!el) return;
    el.classList.add("active");
    const panel = dom.codePanel;
    const target = el.offsetTop - panel.clientHeight / 2 + el.offsetHeight / 2;
    panel.scrollTop = Math.max(0, target);
  }

  function renderStep(idx) {
    const steps = trace?.steps || [];
    if (!steps.length) return;
    currentIdx = Math.max(0, Math.min(idx, steps.length - 1));
    const step = steps[currentIdx];
    const accent = STEP_COLORS[currentIdx % STEP_COLORS.length];

    dom.stepBadge.textContent = `Step ${currentIdx + 1} / ${steps.length}${step.line ? ` · line ${step.line}` : ""}`;
    dom.stepBadge.style.color = accent;
    dom.scrubber.value = currentIdx;
    dom.prevBtn.disabled = currentIdx === 0;
    dom.nextBtn.disabled = currentIdx === steps.length - 1;

    dom.descBox.style.borderLeftColor = accent;
    dom.descBox.textContent = step.description || `Step ${currentIdx + 1}`;

    dom.stepPills.querySelectorAll(".pill").forEach((el, i) => {
      const active = i === currentIdx;
      el.classList.toggle("active", active);
      el.style.background = active ? accent : "";
      el.style.borderColor = active ? accent : "";
    });

    dom.stage.innerHTML = renderStepHtml(trace, currentIdx);
    highlightLine(step.line);
  }

  function stopPlay() {
    if (timer) {
      clearInterval(timer);
      timer = null;
    }
    dom.playBtn.textContent = "▶ Play";
  }

  function togglePlay() {
    if (!trace?.steps?.length) return;
    if (timer) {
      stopPlay();
      return;
    }
    if (currentIdx >= trace.steps.length - 1) renderStep(0);
    dom.playBtn.textContent = "⏸ Pause";
    const delay = Number(dom.speedSelect.value) || 950;
    timer = setInterval(() => {
      if (currentIdx >= trace.steps.length - 1) {
        stopPlay();
        return;
      }
      renderStep(currentIdx + 1);
    }, delay);
  }

  dom.prevBtn.addEventListener("click", () => { stopPlay(); renderStep(currentIdx - 1); });
  dom.nextBtn.addEventListener("click", () => { stopPlay(); renderStep(currentIdx + 1); });
  dom.playBtn.addEventListener("click", togglePlay);
  dom.scrubber.addEventListener("input", (e) => { stopPlay(); renderStep(Number(e.target.value)); });
  dom.speedSelect.addEventListener("change", () => {
    if (timer) { stopPlay(); togglePlay(); }
  });
  dom.stepPills.addEventListener("click", (e) => {
    const btn = e.target.closest(".pill");
    if (btn) { stopPlay(); renderStep(Number(btn.dataset.idx)); }
  });

  document.addEventListener("keydown", (e) => {
    if (!trace?.steps?.length || e.metaKey || e.ctrlKey || e.altKey) return;
    const tag = document.activeElement?.tagName;
    if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
    if (e.key === "ArrowRight") { e.preventDefault(); stopPlay(); renderStep(currentIdx + 1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); stopPlay(); renderStep(currentIdx - 1); }
    else if (e.key === "Home") { e.preventDefault(); stopPlay(); renderStep(0); }
    else if (e.key === "End") { e.preventDefault(); stopPlay(); renderStep(trace.steps.length - 1); }
    else if (e.key === " " && tag !== "BUTTON") { e.preventDefault(); togglePlay(); }
  });

  dom.legend.innerHTML = LEGEND_KEYS.map((k) => {
    const c = getColor(k);
    return `<div class="legend-item"><span class="legend-swatch" style="background:${c.fill};border-color:${c.stroke}"></span>${k}</div>`;
  }).join("") + `<div class="legend-item"><span class="legend-swatch legend-changed"></span>changed this step</div>`;

  return {
    /** Load a raw trace. Throws if the trace is unusable. `opts.code` shows the source with line tracking. */
    load(rawTrace, opts = {}) {
      const next = normalizeTrace(rawTrace);
      stopPlay();
      trace = next;
      resetPointerColors(collectPointerNames(trace));
      const steps = trace.steps;
      dom.traceTitle.textContent = trace.title;
      dom.traceTitle.title = trace.title;
      dom.scrubber.max = Math.max(0, steps.length - 1);
      dom.stepPills.innerHTML = steps.map((_, i) =>
        `<button class="pill" data-idx="${i}">${i + 1}</button>`
      ).join("");
      renderCode(opts.code ?? trace.code);
      dom.playerSection.classList.remove("hidden");
      renderStep(0);
    },
  };
}
