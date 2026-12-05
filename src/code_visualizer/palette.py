"""Semantic highlight states shared by every visualization.

The browser renderer styles these states with CSS tokens (see
``extension/src/visualizer/visualizer.css``); the hex values here document the
Terminal theme colours of each state.
"""

from __future__ import annotations

from typing import TypedDict


class StateColor(TypedDict):
    fill: str
    stroke: str


PALETTE: dict[str, StateColor] = {
    "default": {"fill": "#040805", "stroke": "#334934"},
    "current": {"fill": "#7ef473", "stroke": "#7ef473"},
    "comparing": {"fill": "#101a12", "stroke": "#7ef473"},
    "highlighted": {"fill": "#062409", "stroke": "#334934"},
    "visited": {"fill": "#040805", "stroke": "#1d2a1f"},
    "found": {"fill": "#062409", "stroke": "#7ef473"},
    "success": {"fill": "#e1f1de", "stroke": "#e1f1de"},
    "error": {"fill": "#040805", "stroke": "#769676"},
    "swapping": {"fill": "#101a12", "stroke": "#7ef473"},
    "pointer_a": {"fill": "#062409", "stroke": "#334934"},
    "pointer_b": {"fill": "#062409", "stroke": "#334934"},
    "pointer_c": {"fill": "#062409", "stroke": "#334934"},
}

#: Highlight state names accepted in a step's ``highlights`` mapping.
STATES: tuple[str, ...] = tuple(name for name in PALETTE if name != "default")


def get_color(name: str) -> StateColor:
    """Return the colors of a highlight state, or the default cell colors."""
    return PALETTE.get(name, PALETTE["default"])
