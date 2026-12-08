# Architecture

One visualizer, two hosts: the extension panel (Chrome side panel, Firefox and Zen sidebar) and standalone HTML exports.

```mermaid
flowchart LR
    LC["LeetCode tab"] -- "lib/leetcode/extract.js\n(title, code, test input)" --> SP["Side panel\n(sidepanel/main.js)"]
    SP -- "lib/python/worker.js\n(Pyodide)" --> TR["tracer.py"]
    TR -- "trace JSON" --> SP
    SP --> VZ["visualizer/\nrenderer · player · highlight · theme · css"]
    CLI["codeviz run (cli.py)"] --> TR
    CLI --> RD["renderer.py"]
    PY["diagrams.py"] --> RD
    RD -- "bundles verbatim" --> VZ
    RD --> HTML["output/*.html"]
```

## Shared visualizer (`extension/src/visualizer/`)

| File | Role |
| --- | --- |
| `renderer.js` | Pure functions. `normalizeTrace()` validates and repairs raw traces (type aliases, string/`null` data, level-order trees, adjacency lists, unknown states). `diffDs()` compares a structure with the same-labelled one from the previous step. Renderers return HTML strings that carry **state classes** (`st st-found`, `ptr-2`) rather than colors. |
| `player.js` | `createVisualizerPlayer(mount, { layout })` builds the whole player inside `mount`: code panel, step card, stage, timeline, transport and legend. `layout` is `"compact"` (side panel) or `"wide"` (export, two columns ≥ 960px). |
| `highlight.js` | Line-based syntax highlighter for LeetCode languages; returns escaped HTML. |
| `visualizer.css` | Design tokens defined once with `light-dark()`, and every player style. |

Rules that keep the files embeddable (enforced by `tests/python/test_renderer.py`):

- no dependencies and no `document` access at module load;
- each `import` on a single line, no closing script tag anywhere;
- top-level names unique across the folder.

`src/code_visualizer/renderer.py` concatenates `renderer.js`, `highlight.js` and `player.js`, strips `import`/`export`, and inlines them with the CSS (`tokens.css`, `base.css`, `visualizer.css`) and the trace JSON into one page. Trace data is serialized so it cannot break out of the `<script>` element. Wheels ship the folder as `code_visualizer/assets/`.

## Side panel (`extension/src/sidepanel/`, `extension/src/lib/`)

- `lib/leetcode/extract.js` is injected with `scripting.executeScript` in the page's MAIN world so it can read the complete solution from Monaco's text model; scraping the editor DOM is only a fallback (it holds only visible lines) and the user is warned when it is used.
- `lib/python/run.js` starts `worker.js` (a module worker), which loads Pyodide and `tracer.py` from `extension/vendor/` and runs the solution; Cancel terminates the worker. Only Python is accepted: `isPython()` checks the LeetCode language or, for pasted code, looks for a Python `class Solution`.
- `lib/ext.js` exports `ext`, the extension API (`browser` in Firefox and Zen, `chrome` in Chrome). Without it the panel runs as a plain page for previewing, with everything but **Grab**.
- The extension asks for `leetcode.com` only and sends nothing anywhere: the Firefox manifest declares `data_collection_permissions: none`.

## Firefox and Zen

Both browsers run the same `extension/src` files. Only the manifest differs, and `scripts/build-firefox.mjs` derives it from `extension/manifest.json` (tested in `tests/js/firefox-manifest.test.mjs`):

| Chrome | Firefox / Zen |
| --- | --- |
| `side_panel` + `sidePanel` permission | `sidebar_action` |
| `background.service_worker` | `background.scripts` (event page) |
| `minimum_chrome_version: 123` | `browser_specific_settings.gecko`: fixed add-on ID, `strict_min_version: 128.0` (first release with `executeScript` in the MAIN world) |

`background.js` checks which API exists: Chrome gets `sidePanel.setPanelBehavior`, Firefox toggles the sidebar from `action.onClicked`. Firefox may hold back host permissions until the user agrees, so the panel calls `permissions.request` at the start of the **Grab** click; it resolves at once when access is already granted.
- `sidepanel/main.js` owns the view state: empty → loading → trace, with the input form collapsing to a summary bar while a trace is open.

## The tracer (`src/code_visualizer/tracer.py`)

Traces come from running the solution. `trace_solution(code, test_input)`:

1. runs LeetCode's implicit imports and `ListNode` / `TreeNode`, then the solution;
2. parses the input (`nums = [2,7], target = 9`, or one value per line), picks the `Solution` method whose parameters match, and builds linked lists and trees for arguments annotated with those types (`pos` links a cycle);
3. calls the method under `sys.settrace`, taking a snapshot of every user frame after each line, call and return, with limits on lines (200,000) and time (10 s);
4. maps each snapshot to the trace schema: containers by type and use (`heapq` calls make a heap, grids a matrix), node structures drawn whole with every variable on one of their nodes as a pointer, ints used as subscripts or loop indexes as array pointers. A structure keeps its name while the variable it is named after still points into it;
5. keeps at most `max_steps` steps (loop iterations and structure changes first) and writes each description from the difference with the step before.

The same file runs in two places. The CLI (`codeviz run`) imports it. The extension runs it in Pyodide inside a module worker (`extension/src/lib/python/`), so a long run never blocks the panel and Cancel terminates the worker. `npm install` copies Pyodide and `tracer.py` into `extension/vendor/` (`scripts/vendor-pyodide.mjs`); extension pages allow WebAssembly through `'wasm-unsafe-eval'` in the manifest's CSP.

## Trace schema

```jsonc
{
  "title": "Two Sum — nums=[2,7,11,15], target=9",
  "code": "optional source; step.line highlights it",
  "steps": [
    {
      "line": 4,                       // 1-based line of `code`
      "description": "What this step did, with concrete values",
      "variables": { "i": 1, "x": 7 }, // scalars
      "data_structures": [
        {
          "type": "array",             // see below
          "label": "nums",             // keep stable across steps: diffs match on type + label
          "data": [2, 7, 11, 15],
          "pointers": { "i": 1 },      // index; -1 or len(data) shows off the edge
          "highlights": { "0": "found", "1": "current" }
        }
      ]
    }
  ]
}
```

| `type` | `data` | Notes |
| --- | --- | --- |
| `array`, `queue`, `stack`, `set` | list | queue front = index 0, stack top = last |
| `hashmap` | object | highlights keyed by key |
| `matrix` | list of rows | highlights `"r,c"` or `"r"`; pointers `[r, c]` |
| `linkedlist` | list of values | `connections: [[tail, target]]` draws a cycle |
| `tree` | level-order list or nested `{val,left,right}` | highlights/pointers by list position; `current_node` |
| `heap`, `priority_queue` | heap array | drawn as a tree plus the array |
| `graph` | `nodes`, `edges: [{from,to,weight}]` or adjacency list | `directed`, `highlighted_edges: [[from,to]]` |

Highlight states: `current`, `comparing`, `highlighted`, `visited`, `found`, `success`, `error`, `swapping`, `pointer_a`, `pointer_b`, `pointer_c` (see `palette.py`). Unknown states become `highlighted`.
