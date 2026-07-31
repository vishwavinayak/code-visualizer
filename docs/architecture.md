# 🔄 System Architecture & Workflow Guide

This document explains how the **Code Visualizer MCP Server** operates — from prompt to generated `.excalidraw` diagram.

---

## 📐 Architecture Diagram

```mermaid
flowchart TD
    User["👤 User Prompt"] --> LLM["🤖 AI Assistant\n(Claude, Cursor, Gemini)"]
    LLM -- JSON-RPC over stdio --> Server["🔌 MCP Server\nserver.py"]
    
    subgraph Pipeline ["🛠️ Diagram Pipeline"]
        Server --> Tools["🧰 Tools\ntools/"]
        Tools --> Layout["📐 Layout Engine\nlayout/"]
        Tools --> Primitives["🎨 Primitives\nprimitives/"]
        Primitives --> Renderer["🖼️ Renderer\nrenderer.py"]
    end
    
    Renderer -- Write JSON --> File["📄 .excalidraw File"]
    File --> Excalidraw["✨ Excalidraw Canvas"]

    subgraph CLI ["💻 CLI Alternative"]
        Script["python examples/*.py"] --> Tools
    end
```

---

## 🔍 Execution Flow

### 1. Prompt → Tool Selection
The user types a prompt. The AI selects the appropriate MCP tool — usually `visualize_trace` for full algorithm walkthroughs.

### 2. MCP Server (`server.py`)
- Runs via `FastMCP` over stdio (stdout reserved for JSON-RPC, logs → stderr)
- Exposes 6 tools: `visualize_trace`, `visualize_array`, `visualize_linkedlist`, `visualize_tree`, `visualize_graph`, `visualize_hashmap`

### 3. Tool Logic (`tools/`)
Each tool module:
1. Parses input data and highlight/pointer specifications
2. Calls layout functions to compute (x, y) positions
3. Calls primitive factories to create Excalidraw JSON elements
4. Passes elements to the renderer

### 4. Layout Engine (`layout/`)
- `linear.py` — Arrays, matrices, strings, stacks, queues, hashmaps, sets, priority queues
- `tree_layout.py` — Binary trees (in-order traversal positioning), heaps, tries
- `graph_layout.py` — Circular graph layout using trigonometric positioning

### 5. Primitives (`primitives/`)
- `elements.py` — Factory functions: `make_rectangle`, `make_ellipse`, `make_arrow`, `make_text`, `make_line`, `make_diamond`
- `colors.py` — Semantic color palette (`current`, `highlighted`, `visited`, `found`, etc.)
- `styles.py` — Excalidraw property presets (`CELL_STYLE`, `NODE_STYLE`, `HIGHLIGHT_STYLE`, etc.)

### 6. Renderer (`renderer.py`)
Wraps all elements in the Excalidraw JSON schema and writes to `output/`:
```json
{
  "type": "excalidraw",
  "version": 2,
  "source": "https://excalidraw.com",
  "elements": [...],
  "appState": { "viewBackgroundColor": "#1e1e1e" },
  "files": {}
}
```

---

## 🛠️ How to Extend

### Add a New Color
Edit `primitives/colors.py` → add entry to `PALETTE` dict.

### Add a New Data Structure
1. Add layout function in `layout/` (returns `{cells, total_width, total_height}`)
2. Add renderer in `tools/visualize_trace.py` (`_render_<ds>_ds()`)
3. Register in `_DS_RENDERERS` dispatcher dict
4. Optionally add standalone tool in `tools/` and expose in `server.py`

### Modify Canvas Styling
Edit `primitives/styles.py` — change `roughness`, `strokeWidth`, `fontFamily`, background color.
