# 🎨 LeetCode Code Visualizer

An interactive **Chrome Side Panel Extension** (Manifest V3) and **Python HTML/SVG Visualizer** for stepping through LeetCode algorithm executions visually.

---

## ✨ Features

- **Chrome Side Panel Extension** — Visualize directly alongside any `leetcode.com/problems/*` page.
- **Multi-Provider LLM Tracing** — Choose **Google Gemini API**, **Ollama (Local)**, or any **OpenAI-compatible** endpoint (OpenRouter, Groq, LM Studio).
- **Interactive Step Player** — Play/Pause, Next/Prev, timeline scrubber, speed control (`0.5x`–`2x`), and keyboard shortcuts (`←`/`→`, `Space`, `Home`/`End`).
- **11 Data Structures** — `array`, `queue`, `stack`, `hashmap`, `set`, `matrix`, `linkedlist`, `tree` (LeetCode level-order lists like `[3,9,20,null,null,15,7]`), `heap`, `priority_queue`, `graph`.
- **See what changed** — every step outlines the cells, keys, nodes and variables that changed since the previous step, and lists values that were popped or deleted.
- **Code + variables** — the solution is shown with the executing line highlighted, next to a panel of scalar variables.
- **Standalone HTML Export** — Generate self-contained `.html` algorithm traces via CLI or optional MCP server (`uv run code-visualizer`).

---

## 🧩 Chrome Extension Quick Start

1. Open Chrome and go to `chrome://extensions`.
2. Enable **Developer mode** (top right).
3. Click **Load unpacked** and select the [`extension/`](extension/) folder.
4. Open any LeetCode problem (`https://leetcode.com/problems/...`) and click the **Code Visualizer** extension icon to open the Side Panel.
5. Click **⚙ Settings** to choose your LLM provider:
   - **Google Gemini API:** Paste your API key (default model: `gemini-2.5-flash`).
   - **Ollama (Local):** Start Ollama with CORS enabled so the extension can reach it:
     ```bash
     OLLAMA_ORIGINS="*" ollama serve
     ```
     Then select **Ollama (Local)** and your local model (e.g., `qwen2.5-coder:7b`).
   - **OpenAI / Compatible:** Set your Base URL (e.g. `https://api.openai.com/v1`) and API key.
6. Click **⟳ Grab from LeetCode** → **✨ Visualize Execution** (or click **Demo** to try the built-in Sliding Window Maximum trace without an API key).

---

## 🐍 Python CLI & Optional MCP Server

```bash
# Install dependencies
uv sync

# Run tests (Python + renderer)
uv run pytest -v
node --test tests/js/

# Generate an interactive HTML trace from Python
uv run python examples/sliding_window_maximum.py
```

Generated HTML files are saved to `output/` and open directly in any browser.

---

## 🏗️ Project Structure

```
code-visualizer-mcp/
├── extension/                       # Manifest V3 Chrome Extension
│   ├── manifest.json                # MV3 config (Side Panel + LeetCode content script)
│   ├── background.js                # Opens Side Panel on action click
│   ├── icons/                       # Extension icons (16, 48, 128px)
│   └── sidepanel/
│       ├── index.html               # Side Panel UI
│       ├── styles.css               # Dark-mode styling
│       ├── app.js                   # Settings, LeetCode grabber & orchestration
│       ├── leetcode-extract.js      # Reads title, full Monaco code & test input from the tab
│       ├── llm.js                   # Gemini, Ollama & OpenAI-compatible clients
│       └── visualizer.js            # Shared renderer + step player (also embedded in HTML exports)
│
├── src/code_visualizer/             # Python HTML generator & optional MCP server
│   ├── html_renderer.py             # Wraps the shared renderer into a standalone .html
│   ├── server.py                    # FastMCP server entry point
│   ├── primitives/colors.py         # Semantic color palette
│   └── tools/                       # Array, LinkedList, Tree, Graph & Trace tools
│
├── examples/                        # CLI & trace scripts
├── tests/                           # Pytest suite + tests/js (node --test)
├── docs/architecture.md             # System architecture
└── pyproject.toml
```

---

## 📄 License

MIT — see [LICENSE](LICENSE).
