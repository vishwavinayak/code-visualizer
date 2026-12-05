# 🔄 System Architecture

This project provides two ways to generate interactive step-by-step LeetCode visualizations:

1. **Chrome Extension (Manifest V3 + Side Panel)** — Primary workflow directly on `leetcode.com` (no MCP required).
2. **Python HTML Generator + Optional MCP Server** — Local script/CLI and IDE assistant integration.

---

## 🧩 Chrome Extension Architecture

```mermaid
flowchart LR
    LC["LeetCode Problem Page"] -- "leetcode-extract.js\n(title, code, input)" --> SP["Side Panel UI\n(app.js)"]
    SP -- "Gemini / Ollama / OpenAI" --> LLM["LLM Provider\n(llm.js)"]
    LLM -- "Structured steps JSON" --> VIZ["Interactive Player\n(visualizer.js)"]
```

- `extension/sidepanel/leetcode-extract.js` is injected on demand (`chrome.scripting`, MAIN world) and reads the complete solution from Monaco's text model. The editor DOM only holds the lines currently on screen, so DOM scraping is kept only as a fallback and the user is warned when it is used.
- `extension/sidepanel/llm.js` sends the line-numbered code and test input to the selected provider (`gemini`, `ollama`, or `openai`), recovers the JSON even when wrapped in prose, and validates it with `normalizeTrace()`.
- `extension/sidepanel/visualizer.js` is the **single renderer**. It normalizes LLM output (type aliases, LeetCode level-order trees, adjacency lists, nested values), diffs each step against the previous one to mark changes, tracks the executing code line, and isolates render errors per data structure.

---

## 🐍 Python Package Architecture

```mermaid
flowchart TD
    Tools["tools/\n(visualize_trace, array, tree, graph, linkedlist)"] --> Renderer["html_renderer.py"]
    Colors["primitives/colors.py"] --> Renderer
    Renderer --> HTML["output/*.html\n(Self-contained player)"]
    Server["server.py (Optional FastMCP)"] --> Tools
```

Every Python tool formats its data into the shared `steps` schema and delegates to `render_trace_to_html()` in `src/code_visualizer/html_renderer.py`, which embeds the extension's `visualizer.js` and `styles.css` verbatim (wheels ship them under `code_visualizer/assets/`). There is exactly one renderer to maintain.
