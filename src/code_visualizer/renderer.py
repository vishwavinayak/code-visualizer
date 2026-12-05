"""Self-contained interactive HTML step-by-step algorithm trace renderer.

The rendering logic is NOT duplicated here: the page embeds the Chrome extension's
``visualizer.js`` and ``styles.css`` verbatim, so the standalone HTML export and the
side panel always render traces identically.
"""

from __future__ import annotations

import html
import json
import logging
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_PACKAGE_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _PACKAGE_DIR.parents[1]
_DEFAULT_OUTPUT_DIR = _REPO_ROOT / "output"

# Installed wheels ship the assets inside the package (see pyproject force-include);
# a source checkout reads them straight from the extension.
_ASSET_DIRS = (_PACKAGE_DIR / "assets", _REPO_ROOT / "extension" / "sidepanel")


def safe_filename(title: str, suffix: str, step_number: int | None = None) -> str:
    """Turn a diagram title into a filesystem-safe base filename."""
    safe = title.lower().replace(" ", "_").replace("—", "_").replace("-", "_")
    safe = "".join(c for c in safe if c.isalnum() or c == "_") or "trace"
    return f"{safe}_step_{step_number}" if step_number is not None else f"{safe}_{suffix}"


def get_html_output_path(filename: str, output_dir: str | None = None) -> Path:
    """Resolve the HTML output file path, creating directories as needed."""
    base_dir = Path(output_dir) if output_dir else _DEFAULT_OUTPUT_DIR
    base_dir.mkdir(parents=True, exist_ok=True)
    safe = filename.replace(" ", "_").replace("/", "_")
    if not safe.endswith(".html"):
        safe += ".html"
    return base_dir / safe


@lru_cache(maxsize=None)
def _load_asset(name: str) -> str:
    for directory in _ASSET_DIRS:
        path = directory / name
        if path.is_file():
            return path.read_text(encoding="utf-8")
    searched = ", ".join(str(d) for d in _ASSET_DIRS)
    raise FileNotFoundError(f"Visualizer asset {name!r} not found (searched: {searched})")


@lru_cache(maxsize=None)
def _player_script() -> str:
    js = _load_asset("visualizer.js")
    if re.search(r"</script", js, re.IGNORECASE):
        raise ValueError("visualizer.js must not contain a closing script tag")
    # Inline it as a plain module body: `export` adds nothing when nothing imports it.
    return re.sub(r"^export\s+", "", js, flags=re.MULTILINE)


def _json_for_script(value: Any) -> str:
    """Serialize to JSON that is safe inside <script> (no `</script>` breakout)."""
    return (
        json.dumps(value, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace(" ", "\\u2028")
        .replace(" ", "\\u2029")
    )


_STANDALONE_CSS = """
body { font-size: 14px; padding: 24px; }
.app.standalone { max-width: 1180px; margin: 0 auto; }
.standalone .player-header h2 { font-size: 18px; white-space: normal; }
.standalone .step-badge { font-size: 12px; }
.standalone .description-box { font-size: 14px; }
.standalone .player-body { display: flex; flex-direction: column; gap: 10px; }
.standalone .player-main { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
@media (min-width: 900px) {
  .standalone .player-body:has(.code-panel:not(.hidden)) {
    display: grid;
    grid-template-columns: minmax(280px, 420px) 1fr;
    align-items: start;
  }
  .standalone .code-panel { max-height: 72vh; position: sticky; top: 12px; }
}
"""

_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__PAGE_TITLE__</title>
<style>
__STYLES__
__STANDALONE_CSS__
</style>
</head>
<body>
  <div class="app standalone">
    <section id="playerSection" class="player">
      <div class="player-header">
        <h2 id="traceTitle">Algorithm Trace</h2>
        <span class="step-badge" id="stepBadge">Step 1 / 1</span>
      </div>
      <div class="controls">
        <button id="prevBtn" title="Previous (Left Arrow)">← Prev</button>
        <button id="playBtn" class="primary-btn" title="Play / Pause (Space)">▶ Play</button>
        <button id="nextBtn" title="Next (Right Arrow)">Next →</button>
        <input id="scrubber" type="range" min="0" max="0" value="0" aria-label="Step" />
        <select id="speedSelect" title="Playback Speed">
          <option value="1600">0.5x</option>
          <option value="950" selected>1x</option>
          <option value="450">2x</option>
        </select>
      </div>
      <div id="stepPills" class="step-pills"></div>
      <div class="player-body">
        <div id="codePanel" class="code-panel hidden"></div>
        <div class="player-main">
          <div id="descBox" class="description-box"></div>
          <main id="stage" class="stage"></main>
        </div>
      </div>
      <div id="legend" class="legend"></div>
      <p class="hint-text">Shortcuts: ← / → step · Space play/pause · Home / End jump</p>
    </section>
  </div>
<script type="module">
__PLAYER_JS__

const TRACE_DATA = __TRACE_DATA_JSON__;
const $ = (id) => document.getElementById(id);
const player = createVisualizerPlayer({
  playerSection: $("playerSection"),
  traceTitle: $("traceTitle"),
  stepBadge: $("stepBadge"),
  prevBtn: $("prevBtn"),
  playBtn: $("playBtn"),
  nextBtn: $("nextBtn"),
  scrubber: $("scrubber"),
  speedSelect: $("speedSelect"),
  stepPills: $("stepPills"),
  codePanel: $("codePanel"),
  descBox: $("descBox"),
  stage: $("stage"),
  legend: $("legend"),
});
try {
  player.load(TRACE_DATA);
} catch (err) {
  $("stage").textContent = "Could not load trace: " + (err && err.message ? err.message : err);
}
</script>
</body>
</html>
"""


def render_trace_html(title: str, steps: list[dict[str, Any]], code: str | None = None) -> str:
    """Build the standalone HTML document for a trace."""
    payload: dict[str, Any] = {"title": title, "steps": steps}
    if code:
        payload["code"] = code
    replacements = {
        "__PAGE_TITLE__": html.escape(title),
        "__STYLES__": _load_asset("styles.css"),
        "__STANDALONE_CSS__": _STANDALONE_CSS,
        "__PLAYER_JS__": _player_script(),
        "__TRACE_DATA_JSON__": _json_for_script(payload),
    }
    # Single pass so placeholder-looking text inside user data is never re-substituted.
    pattern = re.compile("|".join(re.escape(k) for k in replacements))
    return pattern.sub(lambda m: replacements[m.group(0)], _PAGE)


def render_trace_to_html(
    title: str,
    steps: list[dict[str, Any]],
    filepath: Path,
    code: str | None = None,
) -> Path:
    """Write a self-contained interactive HTML step-player for an algorithm trace."""
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(render_trace_html(title, steps, code), encoding="utf-8")
    logger.info("Wrote interactive HTML trace (%d steps) to %s", len(steps), filepath)
    return filepath.resolve()
