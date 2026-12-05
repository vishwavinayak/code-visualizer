// Run with: npm test  (or: node --test tests/js/)
import test from "node:test";
import assert from "node:assert/strict";

import {
  buildGraph,
  buildTree,
  diffDs,
  normalizeTrace,
  renderDataStructure,
  renderStepHtml,
} from "../../extension/src/visualizer/renderer.js";

const ds = (o) => normalizeTrace({ steps: [{ data_structures: [o] }] }).steps[0].data_structures[0];

test("normalizeTrace rejects traces without steps", () => {
  assert.throws(() => normalizeTrace({}), /steps/);
  assert.throws(() => normalizeTrace({ steps: [] }), /no steps/);
  assert.throws(() => normalizeTrace({ steps: [null, 3] }), /no steps/);
});

test("normalizeTrace maps type aliases and coerces data shapes", () => {
  assert.equal(ds({ type: "deque", data: [1] }).type, "queue");
  assert.equal(ds({ type: "Dict", data: { a: 1 } }).type, "hashmap");
  assert.equal(ds({ type: "binary tree", data: [1] }).type, "tree");
  assert.equal(ds({ type: "something_weird", data: [1] }).type, "array");
  assert.deepEqual(ds({ type: "array", data: "abc" }).data, ["a", "b", "c"]);
  assert.deepEqual(ds({ type: "array", data: null }).data, []);
  assert.deepEqual(ds({ type: "hashmap", data: [["a", 1], ["b", 2]] }).data, { a: 1, b: 2 });
  assert.deepEqual(ds({ type: "matrix", data: ["10", "01"] }).data, [["1", "0"], ["0", "1"]]);
});

test("normalizeTrace normalizes highlight keys and drops unknown colors", () => {
  const d = ds({ type: "matrix", data: [[1]], highlights: { "(0, 0)": "current", 1: "not-a-color" } });
  assert.deepEqual(d.highlights, { "0,0": "current", 1: "highlighted" });
  assert.deepEqual(ds({ type: "array", data: [1, 2], highlights: [1] }).highlights, { 1: "highlighted" });
});

test("normalizeTrace keeps line numbers and variables", () => {
  const t = normalizeTrace({ steps: [{ line: "7", variables: { i: 1 } }, { line: -2 }] });
  assert.equal(t.steps[0].line, 7);
  assert.deepEqual(t.steps[0].variables, { i: 1 });
  assert.equal(t.steps[1].line, null);
});

test("buildTree parses LeetCode level-order lists keyed by position", () => {
  const root = buildTree([3, 9, 20, null, null, 15, 7]);
  assert.equal(root.val, 3);
  assert.equal(root.left.val, 9);
  assert.equal(root.left.left, null);
  assert.equal(root.right.left.val, 15);
  assert.equal(root.right.left.key, "5");
  assert.equal(root.right.right.key, "6");
  assert.equal(buildTree([]), null);
  assert.equal(buildTree([null]), null);
});

test("buildTree accepts nested objects with optional ids", () => {
  const root = buildTree({ val: 1, left: { val: 1, id: "L" }, right: null });
  assert.equal(root.key, "1");
  assert.equal(root.left.key, "L");
});

test("duplicate tree values are highlighted independently by position", () => {
  const html = renderDataStructure(ds({ type: "tree", data: [2, 2, 2], highlights: { 1: "current" } }));
  assert.equal((html.match(/st-current/g) || []).length, 1);
});

test("heap highlights are by index, not value", () => {
  const html = renderDataStructure(ds({ type: "heap", data: [1, 1, 1], highlights: { 2: "found" } }));
  // one node in the tree view + one cell in the array view
  assert.equal((html.match(/st-found/g) || []).length, 2);
});

test("buildGraph supports edge lists, tuples and adjacency lists", () => {
  const a = buildGraph({ edges: [["0", "1", 5], { from: 1, to: 2 }] });
  assert.deepEqual(a.nodes, ["0", "1", "2"]);
  assert.equal(a.edges[0].weight, 5);

  const b = buildGraph({ data: [[1, 2], [0], [0]], directed: false });
  assert.deepEqual(b.nodes, ["0", "1", "2"]);
  assert.equal(b.edges.length, 2, "undirected duplicate edges are merged");
});

test("graph respects directed=false and highlighted_edges", () => {
  const undirected = renderDataStructure(ds({ type: "graph", nodes: ["A", "B"], edges: [{ from: "A", to: "B" }], directed: false }));
  assert.ok(!undirected.includes("marker-end"));
  const directed = renderDataStructure(ds({ type: "graph", nodes: ["A", "B"], edges: [{ from: "A", to: "B" }], highlighted_edges: [["A", "B"]] }));
  assert.ok(directed.includes("-hot)"));
});

test("diffDs: arrays positional, queues by content, hashmaps by key", () => {
  const arr = diffDs(ds({ type: "array", data: [1, 2, 3] }), ds({ type: "array", data: [1, 5, 3, 4] }));
  assert.deepEqual([...arr.changed], ["1", "3"]);

  const q = diffDs(ds({ type: "queue", data: [1, 2] }), ds({ type: "queue", data: [2, 3] }));
  assert.deepEqual([...q.changed], ["1"], "popleft shift does not mark survivors as changed");
  assert.deepEqual(q.removed, ["1"]);

  const st = diffDs(ds({ type: "stack", data: [1, 2, 3] }), ds({ type: "stack", data: [1] }));
  assert.deepEqual(st.removed, ["2", "3"]);

  const hm = diffDs(ds({ type: "hashmap", data: { a: 1, b: 2 } }), ds({ type: "hashmap", data: { a: 1, b: 3, c: 0 } }));
  assert.deepEqual([...hm.changed].sort(), ["b", "c"]);

  const m = diffDs(ds({ type: "matrix", data: [[0, 0]] }), ds({ type: "matrix", data: [[0, 1]] }));
  assert.deepEqual([...m.changed], ["0,1"]);
});

test("renderStepHtml marks changes against the same-labelled structure only", () => {
  const trace = normalizeTrace({
    steps: [
      { variables: { i: 0 }, data_structures: [{ type: "array", label: "a", data: [1, 2] }, { type: "array", label: "b", data: [9] }] },
      { variables: { i: 1 }, data_structures: [{ type: "array", label: "b", data: [9] }, { type: "array", label: "a", data: [1, 7] }] },
    ],
  });
  assert.ok(!renderStepHtml(trace, 0).includes("changed"), "first step has nothing to compare to");
  const html = renderStepHtml(trace, 1);
  assert.equal((html.match(/cell[^"]*changed/g) || []).length, 1);
  assert.ok(/var-chip changed/.test(html));
});

test("out-of-range pointers are shown, not dropped", () => {
  const html = renderDataStructure(ds({ type: "array", data: [1, 2], pointers: { j: -1, i: 2 } }));
  assert.equal((html.match(/class="cell-col ghost"/g) || []).length, 2);
});

test("linked list cycles are drawn", () => {
  const html = renderDataStructure(ds({ type: "linkedlist", data: [3, 2, 0, -4], connections: [[3, 1]] }));
  assert.ok(html.includes("ll-cycle") && html.includes("↺ #1"));
  assert.ok(!html.includes("ll-null"));
  assert.ok(renderDataStructure(ds({ type: "linkedlist", data: [1, 2] })).includes("ll-null"));
});

test("nested values are formatted as JSON, and HTML is escaped", () => {
  const html = renderDataStructure(ds({ type: "array", label: "<b>x</b>", data: [[1, 2], { a: "<script>" }] }));
  assert.ok(html.includes("[1,2]"));
  assert.ok(!html.includes("[object Object]"));
  assert.ok(!html.includes("<script>"));
  assert.ok(!html.includes("<b>x</b>"));
});

test("every type renders without throwing on odd input", () => {
  const types = ["array", "queue", "stack", "hashmap", "set", "matrix", "linkedlist", "tree", "heap", "priority_queue", "graph"];
  for (const type of types) {
    for (const data of [undefined, null, [], {}, "ab", 5, [[1, 2], [3]], { val: 1 }]) {
      const html = renderDataStructure(ds({ type, data, pointers: { p: 0 }, highlights: { 0: "current" } }));
      assert.ok(!html.includes("render-error"), `${type} with ${JSON.stringify(data)}: ${html}`);
    }
  }
});

test("unknown highlight states fall back to 'highlighted' and render as classes, not inline colors", () => {
  const html = renderDataStructure(ds({ type: "array", data: [1, 2], highlights: { 0: "found", 1: "#ff0000" } }));
  assert.ok(html.includes("st-found"));
  assert.ok(html.includes("st-highlighted"));
  assert.ok(!/style="[^"]*background/.test(html), "colors live in CSS");
});

test("data structure header shows label, type and size", () => {
  const html = renderDataStructure(ds({ type: "hashmap", label: "seen", data: { a: 1, b: 2 } }));
  assert.ok(html.includes('class="ds-name">seen<'));
  assert.ok(html.includes("2 items"));
});
