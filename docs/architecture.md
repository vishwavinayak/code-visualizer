# Architecture

One visualizer, two hosts: the Chrome side panel and standalone HTML exports.

```mermaid
flowchart LR
    LC["LeetCode tab"] -- "lib/leetcode/extract.js\n(title, code, test input)" --> SP["Side panel\n(sidepanel/main.js)"]
    SP -- "lib/llm/*\nGemini · Ollama · OpenAI" --> LLM["LLM"]
    LLM -- "trace JSON" --> SP
    SP --> VZ["visualizer/\nrenderer · player · highlight · theme · css"]
    PY["Python: diagrams.py · cli.py"] --> RD["renderer.py"]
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

- `lib/leetcode/extract.js` is injected with `chrome.scripting` in the page's MAIN world so it can read the complete solution from Monaco's text model; scraping the editor DOM is only a fallback (it holds only visible lines) and the user is warned when it is used.
- `lib/llm/prompt.js` holds the system prompt (the trace schema) and numbers code lines so steps can cite them. `providers.js` calls the selected API with an `AbortSignal` for cancelling; `parse.js` recovers JSON from fenced or prose-wrapped answers.
- `lib/storage.js` uses `chrome.storage.local`, falling back to `localStorage` so the panel can be previewed as a plain page.
- `sidepanel/main.js` owns the view state: empty → loading → trace, with the input form collapsing to a summary bar while a trace is open.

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
