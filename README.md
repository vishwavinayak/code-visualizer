# Leetcode Visualizer

Step through your LeetCode solution one line at a time and watch every pointer, node and data structure change.

![Invert Binary Tree: the popped node is highlighted, its swapped children are marked, and the queue shows what is next](docs/screenshots/invert-binary-tree.png)

Code Visualizer ships as:

- a **Chrome side-panel extension** that reads the problem and your code from `leetcode.com` and asks an LLM (Gemini, Ollama or any OpenAI-compatible API) to trace it;
- a **Python package** that exports the same player as a self-contained `.html` file, with a `codeviz` CLI.

Both use one shared visualizer, so a trace looks identical everywhere.

## Screenshots

<table>
  <tr>
    <td width="34%" valign="top">
      <img src="docs/screenshots/side-panel.png" alt="The Chrome side panel tracing Sliding Window Maximum: step 4 of 8, the code with line 10 highlighted, variables r and nums[r] shown as -old +new, the nums array with l and r pointers, and the deque" />
      <p><b>Chrome side panel</b><br />239. Sliding Window Maximum, next to your LeetCode tab.</p>
    </td>
    <td width="66%" valign="top">
      <img src="docs/screenshots/reverse-linked-list.png" alt="Reverse Linked List at step 7: the remaining list 4 then 5 with curr on 4, and the reversed list 3, 2, 1 with prev on 3" />
      <p><b>206. Reverse Linked List</b><br />The list being consumed from <code>curr</code> and the reversed list growing behind <code>prev</code>.</p>
      <img src="docs/screenshots/linked-list-cycle.png" alt="Linked List Cycle at step 4: slow and fast both point at node -4 and the tail links back to node 1" />
      <p><b>141. Linked List Cycle</b><br />Floyd's <code>slow</code> and <code>fast</code> pointers meeting on the loop; the tail's back link is drawn as <code>#1</code>.</p>
    </td>
  </tr>
</table>

![Sliding Window Maximum exported as a standalone page: the solution on the left, the step, variables, array, deque and output on the right](docs/screenshots/sliding-window-maximum.png)

## Features

- **Interactive player**: play and pause, step, jump, a clickable timeline, 0.5× to 2× speed and keyboard shortcuts (`←` `→` `Space` `Home` `End`).
- **Source with line tracking**: syntax-highlighted code that follows the executing line as you step.
- **Every change as a diff**: a variable or map entry that changed prints `-old +new`, changed cells and nodes are underlined or ringed, and popped or deleted values stay listed.
- **11 data structures**: `array`, `queue`, `stack`, `hashmap`, `set`, `matrix`, `linkedlist` (with cycles), `tree` (LeetCode level-order lists such as `[3,9,20,null,null,15,7]`), `heap`, `priority_queue`, `graph` (weighted, directed or undirected).
- **Terminal theme**: one dark theme in Martian Mono with a single phosphor green.
- **Tolerant of LLM output**: type aliases (`dict`, `deque`, `grid`...), fenced or prose-wrapped JSON, and malformed structures are normalized instead of crashing.

## Chrome extension

1. Open `chrome://extensions` and turn on **Developer mode**.
2. Click **Load unpacked** and select the [`extension/`](extension/) folder.
3. Open a problem on `leetcode.com/problems/...` and click the **Code Visualizer** toolbar icon.
4. Open settings (the sliders icon) and pick a provider:
   - **Gemini**: paste an API key from [aistudio.google.com](https://aistudio.google.com) (default model `gemini-2.5-flash`).
   - **Ollama**: run Ollama with CORS enabled, then pick your local model (for example `qwen2.5-coder:7b`):
     ```bash
     OLLAMA_ORIGINS="*" ollama serve
     ```
   - **OpenAI API**: any `/v1/chat/completions` endpoint (OpenAI, OpenRouter, Groq, LM Studio) with its base URL and key.
5. Click **Grab from the LeetCode tab**, then **Trace this solution** (`⌘/Ctrl + Enter`).

No API key yet? **Play the demo trace** loads a built-in *Sliding Window Maximum* trace.

API keys are stored with `chrome.storage.local` in your browser and sent only to the provider you chose.

## Python: HTML export and CLI

```bash
uv sync

# Examples (written to output/)
uv run python examples/sliding_window_maximum.py   # array + deque
uv run python examples/reverse_linked_list.py      # two linked lists with prev / curr / nxt
uv run python examples/linked_list_cycle.py        # slow and fast pointers on a cycle
uv run python examples/invert_binary_tree.py       # binary tree + BFS queue
uv run python examples/data_structures_tour.py     # every data structure type

# CLI
uv run codeviz trace my_trace.json --open
uv run codeviz array 2,7,11,15 --highlights 0:visited,1:found --pointers i:1
uv run codeviz tree "[3,9,20,null,null,15,7]"
uv run codeviz linkedlist 3,2,0,-4 --cycle-to 1
```

Files open in any browser, offline. Add `#step=N` to an exported file's URL to open it at step N.

From Python:

```python
from code_visualizer import visualize_trace_diagram

visualize_trace_diagram(
    title="1. Two Sum, nums=[2,7,11,15], target=9",
    code=source,
    steps=[{
        "line": 4,
        "description": "i=1: complement 2 is in seen, return [0, 1]",
        "variables": {"i": 1, "x": 7},
        "data_structures": [
            {"type": "array", "label": "nums", "data": [2, 7, 11, 15], "pointers": {"i": 1}, "highlights": {"0": "found", "1": "found"}},
            {"type": "hashmap", "label": "seen", "data": {"2": 0}},
        ],
    }],
)
```

The full trace schema is documented in [docs/architecture.md](docs/architecture.md#trace-schema).

## Development

```bash
npm test                 # JavaScript tests (node --test)
npm run check            # syntax-check every extension module
npm run package          # dist/code-visualizer-extension.zip for the Chrome Web Store
uv run pytest            # Python tests
uv run ruff check src tests examples && uv run ruff format --check src tests examples
```

To work on the side panel without reloading the extension, serve the repo (`python -m http.server`) and open `/extension/src/sidepanel/index.html`: it runs in preview mode with settings in `localStorage` and everything except **Grab** working. Add `?demo&step=4` to open the demo trace at step 4.

The screenshots in `docs/screenshots/` are captured from those pages with headless Chrome at 2× scale.

## Project structure

```
code-visualizer/
├── extension/                    Chrome extension (Manifest V3)
│   ├── manifest.json
│   ├── icons/
│   └── src/
│       ├── background.js         opens the side panel on toolbar click
│       ├── visualizer/           shared player, also embedded in HTML exports
│       │   ├── renderer.js       normalize, diff and render data structures (pure)
│       │   ├── player.js         step player UI and playback
│       │   ├── highlight.js      tiny syntax highlighter
│       │   ├── tokens.css        Terminal theme tokens
│       │   ├── base.css          base rules
│       │   └── visualizer.css    player styles
│       ├── lib/
│       │   ├── llm/              prompt, providers (Gemini/Ollama/OpenAI), JSON recovery
│       │   ├── leetcode/         reads title, code and test input from the tab
│       │   └── storage.js        chrome.storage with a localStorage fallback
│       └── sidepanel/            panel markup, styles, controller, settings, demo
├── src/code_visualizer/          Python package
│   ├── renderer.py               bundles the visualizer into a standalone .html
│   ├── diagrams.py               trace and snapshot builders
│   ├── cli.py                    `codeviz` command
│   └── palette.py                highlight states
├── examples/                     sliding window, linked lists, binary tree, tour
├── tests/
│   ├── js/                       node --test suites
│   └── python/                   pytest suites
├── docs/
│   ├── architecture.md
│   └── screenshots/
├── package.json                  JS scripts (test, check, package)
└── pyproject.toml
```

## License

MIT, see [LICENSE](LICENSE).
