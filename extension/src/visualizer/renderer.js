// Pure trace normalization, diffing and HTML rendering of data structures.
//
// Shared by the Chrome side panel and the standalone HTML export
// (src/code_visualizer/renderer.py concatenates the visualizer modules into one
// inline script). Rules for every file in this folder:
//   - no dependencies, no `document` access at module load;
//   - imports on a single line each, and no closing script tag anywhere;
//   - top-level names must be unique across the folder.
// Colors live in visualizer.css: markup only carries state classes (`st st-found`),
// and a diff vocabulary: `.changed` (written this step) and struck `.was` values.

/** Highlight states a trace may use, in legend order. */
export const STATES = [
  "current", "comparing", "highlighted", "visited", "found", "success",
  "error", "swapping", "pointer_a", "pointer_b", "pointer_c",
];
const STATE_SET = new Set(STATES);
const POINTER_HUES = 6;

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

const TYPE_NAMES = {
  array: "array", queue: "queue", stack: "stack", hashmap: "hash map", set: "set", matrix: "matrix",
  linkedlist: "linked list", tree: "binary tree", heap: "heap", priority_queue: "priority queue", graph: "graph",
};

// ---------------------------------------------------------------------------
// Formatting helpers
// ---------------------------------------------------------------------------

export function fmt(v) {
  if (v === null) return "null";
  if (v === undefined) return "";
  if (typeof v === "object") {
    try { return JSON.stringify(v); } catch { return String(v); }
  }
  return String(v);
}

export function esc(v) {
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

/** " st st-found" for a known state, "" otherwise. */
function stClass(state) {
  return state && STATE_SET.has(state) ? ` st st-${state}` : "";
}

function short(text, max = 10) {
  const s = fmt(text);
  return s.length > max ? s.slice(0, max - 1) + "…" : s;
}

function empty(text) {
  return `<div class="empty-state">${esc(text)}</div>`;
}

// Pointer colors are assigned per pointer *name* in order of first appearance
// across the whole trace, so `l` and `r` keep their colors on every step.
let pointerHues = new Map();

export function resetPointerColors(names = []) {
  pointerHues = new Map();
  names.forEach(pointerHue);
}

function pointerHue(name) {
  if (!pointerHues.has(name)) pointerHues.set(name, pointerHues.size % POINTER_HUES);
  return pointerHues.get(name);
}

function ptrTag(name, arrow = "↑") {
  return `<span class="ptr" data-ptr="${pointerHue(name)}"><span class="ptr-arrow" aria-hidden="true">${arrow}</span>${esc(name)}</span>`;
}

// ---------------------------------------------------------------------------
// Normalization: make traces (from the tracer, JSON files or hand-written) safe and predictable to render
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
      out[normKey(k)] = typeof v === "string" && STATE_SET.has(v) ? v : "highlighted";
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
    language: typeof raw.language === "string" ? raw.language : undefined,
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
  const before = {}; // hashmap only: key -> value it had before this step
  if (!prev || !cur || prev.type !== cur.type) return { changed, removed, before };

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
        if (!Object.prototype.hasOwnProperty.call(a, k)) changed.add(k);
        else if (!same(a[k], v)) { changed.add(k); before[k] = a[k]; }
      });
      Object.keys(a).forEach((k) => {
        if (!Object.prototype.hasOwnProperty.call(b, k)) { removed.push(k); before[k] = a[k]; }
      });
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
  return { changed, removed, before };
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

function cell(val, state, changed, extra = "") {
  const text = fmt(val);
  const long = text.length > 12;
  return `<div class="cell${stClass(state)}${changed ? " changed" : ""}${extra}"${long ? ` title="${esc(text)}"` : ""}>${esc(long ? short(text, 12) : text)}</div>`;
}

function cellCol({ val, state, changed, idxLabel, ptrs = [], badge = "", extra = "" }) {
  return `
    <div class="cell-col">
      ${cell(val, state, changed, extra)}
      ${idxLabel !== undefined ? `<div class="cell-idx">${esc(idxLabel)}</div>` : ""}
      ${badge ? `<span class="cell-badge">${badge}</span>` : ""}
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

function removedRow(removed, verb = "Removed") {
  if (!removed?.length) return "";
  return `<p class="removed-row"><span class="removed-verb">${verb}</span>${removed.map((v) => `<s class="removed-tag">${esc(v)}</s>`).join("")}</p>`;
}

function renderArray(ds, ch) {
  const values = ds.data;
  const { at, off } = groupPointers(ds.pointers, values.length);
  if (!values.length && !off.length) return empty("[ ]");
  const cols = values.map((val, i) => cellCol({
    val, state: ds.highlights[i], changed: ch.changed.has(String(i)), idxLabel: i, ptrs: at[i],
  }));
  const before = off.filter((p) => p.idx < 0).sort((a, b) => a.idx - b.idx).map(ghostCol);
  const after = off.filter((p) => p.idx >= 0).sort((a, b) => a.idx - b.idx).map(ghostCol);
  return `<div class="row-wrap">${before.join("")}${cols.join("")}${after.join("")}</div>`;
}

function renderQueue(ds, ch) {
  const values = ds.data;
  if (!values.length) return empty("empty") + removedRow(ch.removed, "Dequeued");
  const cols = values.map((val, i) => {
    const badge = values.length === 1 ? "front, rear" : i === 0 ? "front" : i === values.length - 1 ? "rear" : "";
    return cellCol({ val, state: ds.highlights[i], changed: ch.changed.has(String(i)), badge });
  });
  return `<div class="queue-track">${cols.join("")}</div>${removedRow(ch.removed, "Dequeued")}`;
}

function renderStack(ds, ch) {
  const values = ds.data;
  if (!values.length) return empty("empty") + removedRow(ch.removed, "Popped");
  const rows = values.map((val, i) => `
      <div class="stack-row">
        ${cell(val, ds.highlights[i], ch.changed.has(String(i)), " stack-cell")}
        ${i === values.length - 1 ? `<span class="cell-badge">top</span>` : ""}
      </div>`);
  return `<div class="stack-bucket">${rows.join("")}</div>${removedRow(ch.removed, "Popped")}`;
}

function renderHashMap(ds, ch) {
  const entries = Object.entries(ds.data);
  if (!entries.length && !ch.removed.length) return empty("{ }");
  const has = (k) => Object.prototype.hasOwnProperty.call(ch.before, k);
  const rows = entries.map(([k, v]) => `
      <tr class="kv${stClass(ds.highlights[normKey(k)])}${ch.changed.has(k) ? " changed" : ""}">
        <th scope="row" class="kv-key">${esc(k)}</th>
        <td class="kv-val">${has(k) ? `<s class="was">${esc(ch.before[k])}</s>` : ""}<span class="now">${esc(v)}</span></td>
      </tr>`);
  const gone = ch.removed.map((k) => `
      <tr class="kv kv-removed">
        <th scope="row" class="kv-key"><s>${esc(k)}</s></th>
        <td class="kv-val"><s class="was">${esc(ch.before[k])}</s>deleted</td>
      </tr>`);
  return `<table class="kv-table"><thead><tr><th scope="col">Key</th><th scope="col">Value</th></tr></thead><tbody>${rows.join("")}${gone.join("")}</tbody></table>`;
}

function renderSet(ds, ch) {
  const values = ds.data;
  if (!values.length) return empty("{ }") + removedRow(ch.removed);
  const pills = values.map((val, i) =>
    cell(val, ds.highlights[i] || ds.highlights[normKey(fmt(val))], ch.changed.has(String(i)), " pill-cell"));
  return `<div class="row-wrap">${pills.join("")}</div>${removedRow(ch.removed)}`;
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
  if (!grid.length) return empty("empty matrix");
  const cols = Math.max(...grid.map((row) => row.length));
  const ptrs = matrixPointerMap(ds.pointers);
  const header = `<tr><th></th>${Array.from({ length: cols }, (_, c) => `<th>${c}</th>`).join("")}</tr>`;
  const rows = grid.map((row, r) => `<tr><th>${r}</th>${row.map((val, c) => {
    const key = `${r},${c}`;
    const state = ds.highlights[key] || ds.highlights[String(r)];
    const names = ptrs[key];
    const tag = names ? `<sup class="mx-ptr">${esc(names.join(","))}</sup>` : "";
    return `<td class="mx-cell${stClass(state)}${ch.changed.has(key) ? " changed" : ""}">${esc(short(val, 8))}${tag}</td>`;
  }).join("")}</tr>`).join("");
  return `<div class="matrix-scroll"><table class="matrix">${header}${rows}</table></div>`;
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
    let link = `<svg class="ll-link" viewBox="0 0 24 36" width="24" height="36" aria-hidden="true"><path d="M0 18h21M17 14.5 21.5 18 17 21.5" /></svg>`;
    if (i === last) {
      link += tailLink
        ? `<div class="ll-end ll-cycle" title="tail.next points back to node #${tailLink[1]}">↺ #${tailLink[1]}</div>`
        : `<div class="ll-end ll-null">null</div>`;
    }
    return cellCol({
      val, state: ds.highlights[i], changed: ch.changed.has(String(i)), idxLabel: `#${i}`,
      ptrs: at[i], extra: " node-cell",
    }) + link;
  });
  const nullPtrs = off.length
    ? `<div class="removed-row"><span class="removed-verb">At null</span>${off.map((p) => ptrTag(p.name, "•")).join("")}</div>`
    : "";
  const extra = others.length
    ? `<div class="removed-row"><span class="removed-verb">Links</span>${others.map(([a, b]) => `<span class="cell-badge">#${a} → #${b}</span>`).join("")}</div>`
    : "";
  return `<div class="ll-track">${parts.join("")}</div>${nullPtrs}${extra}`;
}

let svgUid = 0;

function svgNode(x, y, r, label, state, changed, extraLabel = "") {
  const text = fmt(label);
  const size = text.length > 4 ? 10 : text.length > 2 ? 12 : 13.5;
  return `
    <g class="node${stClass(state)}${changed ? " changed" : ""}">
      ${changed ? `<circle cx="${x}" cy="${y}" r="${r + 5}" class="node-ring" />` : ""}
      <circle cx="${x}" cy="${y}" r="${r}" class="node-dot" />
      <text x="${x}" y="${y}" text-anchor="middle" dominant-baseline="central" class="node-text" font-size="${size}">${esc(text.length > 7 ? text.slice(0, 6) + "…" : text)}</text>
    </g>
    ${extraLabel}`;
}

function renderTree(root, highlights, pointers, currentNode, changed) {
  if (!root) return empty("empty tree");
  const SX = 46, SY = 62, R = 17, PAD = 26;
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
    `<path class="edge" d="M${a.x} ${a.y + R} C ${a.x} ${(a.y + b.y) / 2}, ${b.x} ${(a.y + b.y) / 2}, ${b.x} ${b.y - R}" />`).join("");
  const nodeSvg = nodes.map((n) => {
    const names = ptr[n.key];
    const label = names
      ? `<text x="${n.x}" y="${n.y + R + 13}" text-anchor="middle" class="node-ptr">${esc(names.join(","))}</text>`
      : "";
    return svgNode(n.x, n.y, R, n.val, hl[n.key]?.[0], changed.has(n.key), label);
  }).join("");

  return `<div class="svg-wrap"><svg class="viz-svg tree-diagram" role="img" aria-label="Binary tree with ${nodes.length} nodes" viewBox="0 0 ${width} ${height}" style="max-width:${width}px">${edgeSvg}${nodeSvg}</svg></div>`;
}

function renderHeap(ds, ch) {
  const values = ds.data;
  if (!values.length) return empty("empty heap");
  // A heap is a complete binary tree: level-order build keys every node by its array index,
  // so duplicate values never collide.
  const tree = renderTree(buildTree(values), ds.highlights, {}, null, ch.changed);
  return `${tree}<div class="heap-array">${renderArray({ ...ds, pointers: {} }, ch)}</div>`;
}

function renderGraph(ds) {
  const { nodes, edges, directed } = buildGraph(ds);
  if (!nodes.length) return empty("empty graph");

  const uid = ++svgUid;
  const NR = 17;
  const R = nodes.length === 1 ? 0 : Math.min(200, Math.max(74, nodes.length * 14));
  const size = 2 * (R + NR + 16);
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
    const gap = NR + (directed ? 3 : 0);
    const x1 = p1.x + ux * NR, y1 = p1.y + uy * NR;
    const x2 = p2.x - ux * gap, y2 = p2.y - uy * gap;
    const hot = hlEdges.has(`${e.from}\u0000${e.to}`);
    const marker = directed ? `marker-end="url(#arrow-${uid}${hot ? "-hot" : ""})"` : "";
    const weight = e.weight !== undefined && e.weight !== null
      ? `<text x="${(x1 + x2) / 2 - uy * 10}" y="${(y1 + y2) / 2 + ux * 10}" text-anchor="middle" dominant-baseline="central"
           class="edge-w${hot ? " hot" : ""}">${esc(e.weight)}</text>`
      : "";
    return `<line class="edge${hot ? " hot" : ""}" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" ${marker} />${weight}`;
  }).join("");

  const nodeSvg = nodes.map((label) => svgNode(pos[label].x, pos[label].y, NR, label, ds.highlights[normKey(label)], false)).join("");
  const markers = directed
    ? `<defs>
        <marker id="arrow-${uid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path class="arrowhead" d="M 0 1 L 10 5 L 0 9 z" />
        </marker>
        <marker id="arrow-${uid}-hot" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path class="arrowhead hot" d="M 0 1 L 10 5 L 0 9 z" />
        </marker>
      </defs>`
    : "";

  return `<div class="svg-wrap"><svg class="viz-svg graph-diagram" role="img" aria-label="Graph with ${nodes.length} nodes and ${edges.length} edges" viewBox="0 0 ${size} ${size}" style="max-width:${size}px">${markers}${edgeSvg}${nodeSvg}</svg></div>`;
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

function sizeLabel(ds) {
  try {
    let n;
    if (ds.type === "hashmap") n = Object.keys(ds.data).length;
    else if (ds.type === "matrix") return `${ds.data.length}×${Math.max(0, ...ds.data.map((r) => r.length))}`;
    else if (ds.type === "tree") n = flattenTree(buildTree(ds.data)).length;
    else if (ds.type === "graph") n = buildGraph(ds).nodes.length;
    else n = ds.data.length;
    return `${n} ${ds.type === "tree" || ds.type === "graph" || ds.type === "linkedlist" ? "node" : "item"}${n === 1 ? "" : "s"}`;
  } catch {
    return "";
  }
}

/** Render one (normalized) data structure. `prevDs` is the same structure from the previous step, if any. */
export function renderDataStructure(ds, prevDs = null) {
  let body;
  let changedCount = 0;
  try {
    const ch = diffDs(prevDs, ds);
    changedCount = ch.changed.size + ch.removed.length;
    body = (RENDERERS[ds.type] || renderArray)(ds, ch);
  } catch (err) {
    body = `<div class="empty-state render-error">Could not render this ${esc(ds.type)}: ${esc(err?.message || err)}</div>`;
  }
  const wide = ds.type === "tree" || ds.type === "graph" || ds.type === "heap" || ds.type === "priority_queue" || ds.type === "matrix";
  return `
    <section class="ds ds-${ds.type}${wide ? " ds-wide" : ""}${changedCount ? " has-changes" : ""}">
      <header class="ds-head">
        <h3 class="ds-name">${esc(ds.label)}</h3>
        <span class="ds-type">${esc(TYPE_NAMES[ds.type] || ds.type)}</span>
        <span class="ds-size">${esc(sizeLabel(ds))}</span>
      </header>
      <div class="ds-body">${body}</div>
    </section>`;
}

/** Variable readings; a value that changed this step shows the struck value it replaced. */
export function renderVariables(vars, prevVars) {
  const entries = Object.entries(vars || {});
  if (!entries.length) return "";
  const changed = diffVariables(prevVars, vars);
  const had = (k) => prevVars && Object.prototype.hasOwnProperty.call(prevVars, k);
  return `
    <dl class="vars" aria-label="Variables">${entries.map(([k, v]) => {
      const text = fmt(v);
      const was = changed.has(k) && had(k) ? `<s class="was">${esc(short(fmt(prevVars[k]), 10))}</s>` : "";
      return `<div class="var-chip${changed.has(k) ? " changed" : ""}"${text.length > 18 ? ` title="${esc(text)}"` : ""}>
          <dt class="var-name">${esc(k)}</dt><dd class="var-val">${was}<span class="now">${esc(short(text, 18))}</span></dd></div>`;
    }).join("")}</dl>`;
}

function dsKey(ds) {
  return `${ds.type}\u0000${ds.label}`;
}

/** Render the full stage HTML (variables + structures) for step `idx` of a normalized trace. */
export function renderStepHtml(trace, idx) {
  const step = trace.steps[idx];
  const prev = idx > 0 ? trace.steps[idx - 1] : null;
  const prevByKey = new Map((prev?.data_structures || []).map((d) => [dsKey(d), d]));
  const vars = renderVariables(step.variables, prev ? prev.variables : null);
  const blocks = step.data_structures.map((ds) => renderDataStructure(ds, prev ? prevByKey.get(dsKey(ds)) || null : null));
  if (!vars && !blocks.length) return empty("Nothing to show at this step");
  return `${vars}<div class="ds-grid">${blocks.join("")}</div>`;
}

export function collectPointerNames(trace) {
  const names = [];
  trace.steps.forEach((s) => s.data_structures.forEach((ds) => {
    Object.keys(ds.pointers || {}).forEach((n) => { if (!names.includes(n)) names.push(n); });
  }));
  return names;
}
