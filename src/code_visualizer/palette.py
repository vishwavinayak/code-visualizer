"""A YouTube-friendly color palette system for algorithm visualization diagrams."""

PALETTE = {
    "default": {"fill": "#2d2d2d", "stroke": "#e0e0e0"},
    "highlighted": {"fill": "#4fc3f7", "stroke": "#0288d1"},
    "visited": {"fill": "#546e7a", "stroke": "#37474f"},
    "current": {"fill": "#ff7043", "stroke": "#e64a19"},
    "pointer_a": {"fill": "#66bb6a", "stroke": "#388e3c"},
    "pointer_b": {"fill": "#ab47bc", "stroke": "#7b1fa2"},
    "pointer_c": {"fill": "#ffca28", "stroke": "#ff8f00"},
    "success": {"fill": "#4caf50", "stroke": "#2e7d32"},
    "error": {"fill": "#ef5350", "stroke": "#c62828"},
    "comparing": {"fill": "#ffa726", "stroke": "#ef6c00"},
    "swapping": {"fill": "#ec407a", "stroke": "#c2185b"},
    "found": {"fill": "#ffd54f", "stroke": "#ff8f00"},
}

BACKGROUND_DARK = "#1e1e1e"
BACKGROUND_LIGHT = "#ffffff"

# 8 distinct step colors for cycling
_STEP_COLORS = [
    {"fill": "#4fc3f7", "stroke": "#0288d1"},  # bright blue
    {"fill": "#66bb6a", "stroke": "#388e3c"},  # green
    {"fill": "#ab47bc", "stroke": "#7b1fa2"},  # purple
    {"fill": "#ffca28", "stroke": "#ff8f00"},  # yellow
    {"fill": "#ff7043", "stroke": "#e64a19"},  # orange
    {"fill": "#ec407a", "stroke": "#c2185b"},  # pink
    {"fill": "#26c6da", "stroke": "#0097a7"},  # cyan
    {"fill": "#d4e157", "stroke": "#afb42b"},  # lime
]


def get_step_color(step_index: int) -> dict:
    """Returns a color from a cycling list of 8 distinct step colors."""
    return _STEP_COLORS[step_index % len(_STEP_COLORS)]


def get_color(name: str) -> dict:
    """Looks up a color by name from PALETTE, returns default if not found."""
    return PALETTE.get(name, PALETTE["default"])
