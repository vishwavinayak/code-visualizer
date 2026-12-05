"""Standalone HTML export of algorithm traces.

Rendering logic is NOT duplicated in Python: the exported page embeds the Chrome
extension's visualizer modules (``extension/src/visualizer``) verbatim, so a trace
looks and behaves identically in the side panel and in an exported ``.html`` file.
"""

from __future__ import annotations

import html
import json
import logging
import re
from functools import cache
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_PACKAGE_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _PACKAGE_DIR.parents[1]

#: Default directory for generated files when no ``output_dir`` is given.
DEFAULT_OUTPUT_DIR = _REPO_ROOT / "output"

# Installed wheels ship the assets inside the package (see pyproject force-include);
# a source checkout reads them straight from the extension.
_ASSET_DIRS = (_PACKAGE_DIR / "assets", _REPO_ROOT / "extension" / "src" / "visualizer")

# Concatenated in dependency order into one inline module.
_JS_MODULES = ("renderer.js", "highlight.js", "player.js")
# Stylesheets inlined in cascade order; their relative @import lines are dropped.
_CSS_FILES = ("tokens.css", "base.css", "visualizer.css")
_FONTS_URL = "https://fonts.googleapis.com/css2?family=Martian+Mono:wdth,wght@75..112.5,400..700&display=swap"

_IMPORT_RE = re.compile(r"^import\s[^;]*?;[ \t]*$", re.MULTILINE)
_EXPORT_RE = re.compile(r"^export\s+", re.MULTILINE)
_CSS_IMPORT_RE = re.compile(r"^@import\s+url\([\"']?\./[^)]*\);[ \t]*\n?", re.MULTILINE)


def safe_filename(title: str, suffix: str, step_number: int | None = None) -> str:
    """Turn a diagram title into a filesystem-safe base filename."""
    safe = re.sub(r"[\s\-—]+", "_", title.lower())
    safe = re.sub(r"[^a-z0-9_]", "", safe).strip("_") or "trace"
    safe = re.sub(r"_+", "_", safe)
    return f"{safe}_step_{step_number}" if step_number is not None else f"{safe}_{suffix}"


def get_html_output_path(filename: str, output_dir: str | Path | None = None) -> Path:
    """Resolve the output file path inside ``output_dir``, creating it if needed."""
    base_dir = Path(output_dir) if output_dir else DEFAULT_OUTPUT_DIR
    base_dir.mkdir(parents=True, exist_ok=True)
    safe = filename.replace(" ", "_").replace("/", "_")
    if not safe.endswith(".html"):
        safe += ".html"
    return base_dir / safe


@cache
def _load_asset(name: str) -> str:
    for directory in _ASSET_DIRS:
        path = directory / name
        if path.is_file():
            return path.read_text(encoding="utf-8")
    searched = ", ".join(str(d) for d in _ASSET_DIRS)
    raise FileNotFoundError(f"Visualizer asset {name!r} not found (searched: {searched})")


@cache
def player_script() -> str:
    """The visualizer modules bundled into one inline script body."""
    parts = []
    for name in _JS_MODULES:
        js = _load_asset(name)
        if re.search(r"</script", js, re.IGNORECASE):
            raise ValueError(f"{name} must not contain a closing script tag")
        js = _IMPORT_RE.sub("", js)
        parts.append(f"// ---- {name} ----\n" + _EXPORT_RE.sub("", js))
    return "\n".join(parts)


@cache
def player_styles() -> str:
    """The visualizer stylesheets inlined into one style body."""
    parts = [_CSS_IMPORT_RE.sub("", _load_asset(name)) for name in _CSS_FILES]
    # Keep the visualizer's leading header comments (the design stamp) first in the bundle.
    header = re.match(r"(?:\s*/\*.*?\*/)+\s*", parts[-1], re.DOTALL)
    if header:
        parts = [header.group(0).strip(), *parts[:-1], parts[-1][header.end() :]]
    return "\n".join(parts) + "\n" + _PAGE_CSS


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


# Page chrome around the wide player; every value goes through the visualizer tokens.
_PAGE_CSS = """
.page-bar {
  display: flex;
  align-items: baseline;
  gap: var(--space-md);
  max-width: 1360px;
  margin: 0 auto;
  padding: var(--space-md) var(--space-lg);
  border-bottom: var(--rule-hair) solid var(--color-rule);
}
.wordmark { font-size: var(--text-sm); font-weight: 500; font-stretch: var(--stretch-display); color: var(--color-ink); }
.kbd-hint { margin-left: auto; color: var(--color-muted); font-size: var(--text-xs); }
.kbd-hint kbd { font: inherit; color: var(--color-ink-2); }
.page-main { max-width: 1360px; margin: 0 auto; padding: var(--space-lg) var(--space-lg) var(--space-xl); }
.vz-error { padding: var(--space-md); border: var(--rule-hair) solid var(--color-rule-2); background: var(--color-paper-2); }
.vz-error::before { content: "error: "; color: var(--color-accent); }
@media (max-width: 640px) {
  .kbd-hint { display: none; }
  .page-bar, .page-main { padding-inline: var(--space-md); }
}
"""

_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<meta name="color-scheme" content="dark" />
<meta name="description" content="__PAGE_DESCRIPTION__" />
<title>__PAGE_TITLE__</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link rel="stylesheet" href="__FONTS_URL__" />
<style>
__STYLES__
</style>
</head>
<body class="vz-page">
  <header class="page-bar">
    <span class="wordmark">Code Visualizer</span>
    <span class="kbd-hint"><kbd>left</kbd> <kbd>right</kbd> step, <kbd>space</kbd> play</span>
  </header>
  <main id="app" class="page-main"></main>
<script type="module">
__PLAYER_JS__

const TRACE_DATA = __TRACE_DATA_JSON__;
const $ = (id) => document.getElementById(id);
const player = createVisualizerPlayer($("app"), { layout: "wide" });
try {
  player.load(TRACE_DATA);
  // Deep link: page.html#step=5 opens the trace at step 5.
  const deepLink = /^#step=([0-9]+)$/.exec(location.hash);
  if (deepLink) player.show(Number(deepLink[1]) - 1);
} catch (err) {
  $("app").innerHTML = '<div class="vz-error"></div>';
  $("app").firstChild.textContent = "Could not load trace: " + (err && err.message ? err.message : err);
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
        "__PAGE_DESCRIPTION__": html.escape(f"Step-by-step execution trace: {title}"),
        "__FONTS_URL__": html.escape(_FONTS_URL),
        "__STYLES__": player_styles(),
        "__PLAYER_JS__": player_script(),
        "__TRACE_DATA_JSON__": _json_for_script(payload),
    }
    # Single pass so placeholder-looking text inside user data is never re-substituted.
    pattern = re.compile("|".join(re.escape(k) for k in replacements))
    return pattern.sub(lambda m: replacements[m.group(0)], _PAGE)


def render_trace_to_html(
    title: str,
    steps: list[dict[str, Any]],
    filepath: str | Path,
    code: str | None = None,
) -> Path:
    """Write a self-contained interactive HTML step player for a trace."""
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    filepath.write_text(render_trace_html(title, steps, code), encoding="utf-8")
    logger.info("Wrote interactive HTML trace (%d steps) to %s", len(steps), filepath)
    return filepath.resolve()
