# Leetcode Visualizer

Step through your LeetCode solution one line at a time and watch every pointer, node and data structure change.

![Invert Binary Tree: the popped node is highlighted, its swapped children are marked, and the queue shows what is next](docs/screenshots/invert-binary-tree.png)

Code Visualizer ships as:

- a **browser extension** for **Chrome** (side panel) and **Firefox / Zen** (sidebar) that reads your Python solution and test case from `leetcode.com` and **runs it in the browser**, recording the real state after every line. Every value is exact, there is nothing to set up, and your code never leaves the browser;
- a **Python package** that exports the same player as a self-contained `.html` file, with a `codeviz` CLI that can run a solution and trace it (`codeviz run`).

Both use one shared visualizer, so a trace looks identical everywhere.

## Screenshots

<table>
  <tr>
    <td width="34%" valign="top">
      <img src="docs/screenshots/side-panel.png" alt="The Chrome side panel tracing Sliding Window Maximum: step 4 of 8, the code with line 10 highlighted, variables r and nums[r] shown as -old +new, the nums array with l and r pointers, and the deque" />
      <p><b>Side panel</b><br />239. Sliding Window Maximum, next to your LeetCode tab.</p>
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
- **Real execution, no AI**: traces come from running the code under a tracer, so values, pointers and branches are what Python actually did. Only Python solutions are supported.
- **Tolerant trace input**: hand-written trace JSON may use type aliases (`dict`, `deque`, `grid`...), and malformed structures are normalized instead of crashing.

## Browser extension

### Chrome, Edge, Brave and other Chromium browsers

1. Run `npm install` once in the repo. It bundles Pyodide (Python for the browser, about 12 MB) and the tracer into `extension/vendor/`, which running Python solutions needs.
2. Open `chrome://extensions` and turn on **Developer mode**.
3. Click **Load unpacked** and select the [`extension/`](extension/) folder.

### Firefox and Zen (128 or newer)

The Firefox build uses the same sources with its own manifest (a sidebar instead of Chrome's side panel). Build it first:

```bash
npm install                # once: bundles Pyodide into extension/vendor
npm run package:firefox    # writes dist/firefox/ and dist/code-visualizer-firefox.xpi
```

> Do not load the `extension/` folder or `extension/manifest.json` in Firefox or Zen. That is the Chrome manifest, and Firefox refuses it.

**Zen, installed for good** (Zen accepts unsigned add-ons once you allow them):

1. Open `about:config`, search for `xpinstall.signatures.required` and set it to `false`.
2. Open `about:addons`, click the gear icon, choose **Install Add-on From File...** and pick `dist/code-visualizer-firefox.xpi`.
3. Click **Add** when Zen asks.

**Firefox, or Zen for a quick try** (removed when the browser restarts):

1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on...** and pick `dist/firefox/manifest.json` or `dist/code-visualizer-firefox.xpi`.

Regular Firefox only installs signed add-ons for good. To keep it installed there, sign the `.xpi` on [addons.mozilla.org](https://addons.mozilla.org/developers/) as an unlisted add-on.

If the browser asks for access to `leetcode.com`, allow it. The panel opens in the sidebar from the toolbar icon; in Zen, if the icon is hidden, pin it from the extensions menu (the puzzle piece).

### Using it

1. Open a problem on `leetcode.com/problems/...` and click the **Code Visualizer** toolbar icon.
2. In LeetCode, set the editor's language to **Python3**, pick a test case in the Testcase tab, and click **Grab from the LeetCode tab**.
3. Click **Trace this solution** (`⌘/Ctrl + Enter`).

The panel runs your solution on that test input in the browser and records the state after every executed line. Nothing is sent anywhere, and the trace is usually ready in a second or two. The test input uses LeetCode's format (`nums = [2,7,11,15], target = 9`); you can also paste a solution and type an input yourself.

Only Python is supported: other languages can't run in the browser, so the panel says so instead of guessing. **Play the demo trace** loads a built-in *Sliding Window Maximum* trace.

## Python: HTML export and CLI

### Trace a solution by running it

`codeviz run` runs a LeetCode Python solution on one input and writes the trace player as `.html`:

```bash
uv sync
uv run codeviz run examples/solutions/two_sum.py --input "nums = [2,7,11,15], target = 9" --open
uv run codeviz run examples/solutions/reverse_linked_list.py -i "head = [1,2,3,4,5]"
uv run codeviz run examples/solutions/linked_list_cycle.py -i "head = [3,2,0,-4], pos = 1"
uv run codeviz run examples/solutions/invert_binary_tree.py -i "root = [4,2,7,1,3,6,9]"
uv run codeviz run examples/solutions/number_of_islands.py -i 'grid = [["1","1","0"],["1","0","0"],["0","0","1"]]'
```

Paste the class as LeetCode shows it: `List`, `Optional`, `ListNode`, `TreeNode`, `deque`, `heapq` and the rest of LeetCode's imports are already there. Arguments annotated `ListNode` or `TreeNode` are built from the input lists, and `pos` links a cycle. Each step is the state after one executed line:

- numbers, strings and booleans are **variables**; lists are **arrays** (a **matrix** for grids, a **heap** when used with `heapq`, a **stack** when named so), deques **queues**, dicts **hashmaps**, sets **sets**;
- linked lists and trees are drawn whole, and every variable on one of their nodes (`slow`, `fast`, `prev`, the `root` of the current recursive call) is a **pointer**;
- ints used as indexes (`nums[r]`, `for i, x in enumerate(nums)`) are pointers into that array;
- each step says what changed (`seen[2] = 0`, `dq.pop() → 0`, `target - x in seen is true`).

Runs longer than `--max-steps` (default 80) keep the loop iterations and the steps that change a structure. A solution that raises ends with an error step; one that loops forever stops after 200,000 lines. `--json trace.json` also saves the trace.

### Hand-written traces and snapshots

```bash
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
npm install              # dev dependencies; also copies Pyodide and the tracer into extension/vendor
npm run vendor           # recopy them after editing src/code_visualizer/tracer.py
npm test                 # JavaScript tests (node --test)
npm run check            # syntax-check every extension module
npm run package          # dist/code-visualizer-chrome.zip and dist/code-visualizer-firefox.xpi
npm run build:firefox    # dist/firefox/, the unpacked Firefox / Zen extension
npm run lint:firefox     # Mozilla's web-ext lint on the Firefox build (fetched with npx)
uv run pytest            # Python tests
uv run ruff check src tests examples && uv run ruff format --check src tests examples
```

To work on the side panel without reloading the extension, serve the repo (`python -m http.server`) and open `/extension/src/sidepanel/index.html`: it runs in preview mode with everything except **Grab** working (run `npm install` first so Python can start). Add `?demo&step=4` to open the demo trace at step 4.

The screenshots in `docs/screenshots/` are captured from those pages with headless Chrome at 2× scale.

## Project structure

```
code-visualizer/
├── extension/                    browser extension (Manifest V3, Chrome manifest)
│   ├── manifest.json
│   ├── icons/
│   └── src/
│       ├── background.js         toolbar click opens the side panel (Chrome) or sidebar (Firefox)
│       ├── visualizer/           shared player, also embedded in HTML exports
│       │   ├── renderer.js       normalize, diff and render data structures (pure)
│       │   ├── player.js         step player UI and playback
│       │   ├── highlight.js      tiny syntax highlighter
│       │   ├── tokens.css        Terminal theme tokens
│       │   ├── base.css          base rules
│       │   └── visualizer.css    player styles
│       ├── lib/
│       │   ├── python/           runs Python solutions in a Pyodide worker
│       │   ├── leetcode/         reads title, code and test input from the tab
│       │   └── ext.js            the extension API (chrome or browser)
│       └── sidepanel/            panel markup, styles, controller, demo
│   └── vendor/                   Pyodide + tracer.py, copied by npm install (not in git)
├── src/code_visualizer/          Python package
│   ├── tracer.py                 runs a solution under sys.settrace and builds the trace
│   ├── renderer.py               bundles the visualizer into a standalone .html
│   ├── diagrams.py               trace and snapshot builders
│   ├── cli.py                    `codeviz` command
│   └── palette.py                highlight states
├── examples/                     hand-written traces; solutions/ holds LeetCode solutions for codeviz run
├── tests/
│   ├── js/                       node --test suites
│   └── python/                   pytest suites
├── docs/
│   ├── architecture.md
│   └── screenshots/
├── scripts/
│   ├── build-firefox.mjs         derives the Firefox manifest and builds dist/firefox
│   └── vendor-pyodide.mjs        copies Pyodide and the tracer into extension/vendor
├── package.json                  JS scripts (test, check, build, package)
└── pyproject.toml
```

## License

MIT, see [LICENSE](LICENSE).
