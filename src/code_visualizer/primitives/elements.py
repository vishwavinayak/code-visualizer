"""Factory functions for creating complete Excalidraw-compatible JSON element dicts.

IMPORTANT RENDERING NOTES:
- Bound text (text inside a container) must have its width ≤ container width - padding
- Bound text x,y must be centered within the container
- Font size for bound text should be appropriate for the container size
- The bidirectional binding (containerId ↔ boundElements) is required for correct rendering
"""

import uuid
import random
import time
from typing import Dict, Any, List, Optional


# ─── Text measurement constants ───────────────────────────────────
_CHAR_WIDTH_MULTIPLIER = {
    1: 0.55,  # Virgil (hand-drawn)
    2: 0.50,  # Helvetica (sans-serif)
    3: 0.60,  # Cascadia (monospace)
    4: 0.55,  # Comic Shanns
}
_LINE_HEIGHT_DEFAULT = 1.25
_CONTAINER_TEXT_PADDING = 10


def _measure_text_width(text: str, font_size: int, font_family: int = 1) -> float:
    """Approximate the rendered width of text in pixels."""
    multiplier = _CHAR_WIDTH_MULTIPLIER.get(font_family, 0.55)
    return len(text) * font_size * multiplier


def _measure_text_height(text: str, font_size: int) -> float:
    """Approximate the rendered height of text in pixels."""
    line_count = text.count("\n") + 1
    return font_size * _LINE_HEIGHT_DEFAULT * line_count


def _base_element(
    element_type: str, x: float, y: float, width: float, height: float, **overrides
) -> Dict[str, Any]:
    """Creates the base dict with ALL common Excalidraw properties."""
    base = {
        "id": str(uuid.uuid4())[:8],
        "type": element_type,
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "angle": 0,
        "strokeColor": "#1e1e1e",
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 2,
        "strokeStyle": "solid",
        "roughness": 1,
        "opacity": 100,
        "groupIds": [],
        "frameId": None,
        "roundness": None,
        "seed": random.randint(1, 2**31),
        "version": 1,
        "versionNonce": random.randint(1, 2**31),
        "isDeleted": False,
        "boundElements": None,
        "updated": int(time.time() * 1000),
        "link": None,
        "locked": False,
    }
    base.update(overrides)
    return base


def bind_text_to_container(
    container: Dict[str, Any], text_elem: Dict[str, Any]
) -> None:
    """Mutates both elements to establish bidirectional text-container binding."""
    container_w = container["width"]
    container_h = container["height"]
    container_x = container["x"]
    container_y = container["y"]

    text_elem["containerId"] = container["id"]
    text_elem["textAlign"] = "center"
    text_elem["verticalAlign"] = "middle"

    font_size = text_elem.get("fontSize", 20)
    text_content = text_elem.get("text", "")
    font_family = text_elem.get("fontFamily", 1)

    max_text_width = container_w - 2 * _CONTAINER_TEXT_PADDING
    measured_width = _measure_text_width(text_content, font_size, font_family)
    text_w = min(measured_width, max_text_width)
    text_h = _measure_text_height(text_content, font_size)

    text_elem["x"] = container_x + (container_w - text_w) / 2
    text_elem["y"] = container_y + (container_h - text_h) / 2
    text_elem["width"] = text_w
    text_elem["height"] = text_h
    text_elem["autoResize"] = True

    if container.get("boundElements") is None:
        container["boundElements"] = []
    if not any(el.get("id") == text_elem["id"] for el in container["boundElements"]):
        container["boundElements"].append({"id": text_elem["id"], "type": "text"})


def bind_arrow_to_shapes(
    arrow: Dict[str, Any],
    start_shape: Optional[Dict[str, Any]],
    end_shape: Optional[Dict[str, Any]],
    gap: int = 8,
) -> None:
    """Mutates all elements to establish bidirectional arrow-shape binding."""
    if start_shape:
        arrow["startBinding"] = {
            "elementId": start_shape["id"],
            "focus": 0,
            "gap": gap,
            "fixedPoint": None,
        }
        if start_shape.get("boundElements") is None:
            start_shape["boundElements"] = []
        if not any(
            el.get("id") == arrow["id"] for el in start_shape["boundElements"]
        ):
            start_shape["boundElements"].append({"id": arrow["id"], "type": "arrow"})

    if end_shape:
        arrow["endBinding"] = {
            "elementId": end_shape["id"],
            "focus": 0,
            "gap": gap,
            "fixedPoint": None,
        }
        if end_shape.get("boundElements") is None:
            end_shape["boundElements"] = []
        if not any(
            el.get("id") == arrow["id"] for el in end_shape["boundElements"]
        ):
            end_shape["boundElements"].append({"id": arrow["id"], "type": "arrow"})


def make_text(
    x: float,
    y: float,
    text: str,
    font_size: int = 20,
    font_family: int = 1,
    color: str = "#e0e0e0",
    text_align: str = "center",
    group_id: Optional[str] = None,
    **style_overrides,
) -> Dict[str, Any]:
    """Creates a standalone text element (not bound to a container)."""
    width = _measure_text_width(text, font_size, font_family)
    height = _measure_text_height(text, font_size)

    overrides = {
        "strokeColor": color,
        "backgroundColor": "transparent",
        "fontSize": font_size,
        "fontFamily": font_family,
        "textAlign": text_align,
        "verticalAlign": "top",
        "containerId": None,
        "text": text,
        "originalText": text,
        "autoResize": True,
        "lineHeight": _LINE_HEIGHT_DEFAULT,
    }
    if group_id:
        overrides["groupIds"] = [group_id]
    overrides.update(style_overrides)
    return _base_element("text", x, y, width, height, **overrides)


def _make_bound_text(
    container_x: float,
    container_y: float,
    container_w: float,
    container_h: float,
    label: str,
    font_size: int,
    font_family: int,
    color: str,
    group_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a text element specifically for binding to a container."""
    text_w = min(
        _measure_text_width(label, font_size, font_family),
        container_w - 2 * _CONTAINER_TEXT_PADDING,
    )
    text_h = _measure_text_height(label, font_size)
    text_x = container_x + (container_w - text_w) / 2
    text_y = container_y + (container_h - text_h) / 2

    overrides: Dict[str, Any] = {
        "strokeColor": color,
        "backgroundColor": "transparent",
        "fontSize": font_size,
        "fontFamily": font_family,
        "textAlign": "center",
        "verticalAlign": "middle",
        "containerId": None,
        "text": label,
        "originalText": label,
        "autoResize": True,
        "lineHeight": _LINE_HEIGHT_DEFAULT,
    }
    if group_id:
        overrides["groupIds"] = [group_id]
    return _base_element("text", text_x, text_y, text_w, text_h, **overrides)


def make_rectangle(
    x: float,
    y: float,
    width: float,
    height: float,
    fill: str = "transparent",
    stroke: str = "#1e1e1e",
    label: Optional[str] = None,
    corner_radius: int = 8,
    group_id: Optional[str] = None,
    **style_overrides,
) -> List[Dict[str, Any]]:
    """Creates a rectangle element, optionally with properly-bound text label."""
    overrides = {"backgroundColor": fill, "strokeColor": stroke}
    if corner_radius > 0:
        overrides["roundness"] = {"type": 3}
    if group_id:
        overrides["groupIds"] = [group_id]
    overrides.update(style_overrides)
    rect = _base_element("rectangle", x, y, width, height, **overrides)

    elements = [rect]
    if label is not None:
        font_size = style_overrides.get("fontSize", 20)
        font_family = style_overrides.get("fontFamily", 3)
        measured = _measure_text_width(str(label), font_size, font_family)
        max_w = width - 2 * _CONTAINER_TEXT_PADDING
        if measured > max_w and max_w > 0:
            font_size = max(10, int(font_size * max_w / measured))
        text_elem = _make_bound_text(
            x, y, width, height, str(label), font_size, font_family, stroke, group_id
        )
        bind_text_to_container(rect, text_elem)
        elements.append(text_elem)
    return elements


def make_ellipse(
    x: float,
    y: float,
    width: float,
    height: float,
    fill: str = "transparent",
    stroke: str = "#1e1e1e",
    label: Optional[str] = None,
    group_id: Optional[str] = None,
    **style_overrides,
) -> List[Dict[str, Any]]:
    """Creates an ellipse, optionally with properly-bound text label."""
    overrides = {"backgroundColor": fill, "strokeColor": stroke, "roundness": {"type": 2}}
    if group_id:
        overrides["groupIds"] = [group_id]
    overrides.update(style_overrides)
    ellipse = _base_element("ellipse", x, y, width, height, **overrides)

    elements = [ellipse]
    if label is not None:
        font_size = style_overrides.get("fontSize", 18)
        font_family = style_overrides.get("fontFamily", 2)
        effective_w = width * 0.7
        measured = _measure_text_width(str(label), font_size, font_family)
        if measured > effective_w and effective_w > 0:
            font_size = max(10, int(font_size * effective_w / measured))
        text_elem = _make_bound_text(
            x, y, width, height, str(label), font_size, font_family, stroke, group_id
        )
        bind_text_to_container(ellipse, text_elem)
        elements.append(text_elem)
    return elements


def make_diamond(
    x: float,
    y: float,
    width: float,
    height: float,
    fill: str = "transparent",
    stroke: str = "#1e1e1e",
    label: Optional[str] = None,
    group_id: Optional[str] = None,
    **style_overrides,
) -> List[Dict[str, Any]]:
    """Creates a diamond shape element, optionally with bound text."""
    overrides = {"backgroundColor": fill, "strokeColor": stroke}
    if group_id:
        overrides["groupIds"] = [group_id]
    overrides.update(style_overrides)
    diamond = _base_element("diamond", x, y, width, height, **overrides)

    elements = [diamond]
    if label is not None:
        font_size = style_overrides.get("fontSize", 18)
        font_family = style_overrides.get("fontFamily", 2)
        effective_w = width * 0.5
        measured = _measure_text_width(str(label), font_size, font_family)
        if measured > effective_w and effective_w > 0:
            font_size = max(10, int(font_size * effective_w / measured))
        text_elem = _make_bound_text(
            x, y, width, height, str(label), font_size, font_family, stroke, group_id
        )
        bind_text_to_container(diamond, text_elem)
        elements.append(text_elem)
    return elements


def make_arrow(
    start_x: float,
    start_y: float,
    end_x: float,
    end_y: float,
    stroke: str = "#e0e0e0",
    label: Optional[str] = None,
    start_arrowhead: Optional[str] = None,
    end_arrowhead: str = "arrow",
    group_id: Optional[str] = None,
    **style_overrides,
) -> List[Dict[str, Any]]:
    """Creates an arrow element, optionally with text at midpoint."""
    dx = end_x - start_x
    dy = end_y - start_y
    width = abs(dx)
    height = abs(dy)

    overrides = {
        "strokeColor": stroke,
        "backgroundColor": "transparent",
        "points": [[0, 0], [dx, dy]],
        "startBinding": None,
        "endBinding": None,
        "startArrowhead": start_arrowhead,
        "endArrowhead": end_arrowhead,
        "elbowed": False,
    }
    if group_id:
        overrides["groupIds"] = [group_id]
    overrides.update(style_overrides)
    arrow = _base_element("arrow", start_x, start_y, width, height, **overrides)

    elements = [arrow]
    if label is not None:
        mid_x = start_x + (dx / 2)
        mid_y = start_y + (dy / 2) - 15
        text_elem = make_text(mid_x, mid_y, str(label), font_size=14, color=stroke)
        if group_id:
            text_elem["groupIds"] = [group_id]
        elements.append(text_elem)
    return elements


def make_line(
    points_list: List[List[float]],
    x: float = 0,
    y: float = 0,
    stroke: str = "#e0e0e0",
    group_id: Optional[str] = None,
    **style_overrides,
) -> Dict[str, Any]:
    """Creates a line element from a list of points."""
    xs = [p[0] for p in points_list]
    ys = [p[1] for p in points_list]
    width = max(xs) - min(xs) if xs else 0
    height = max(ys) - min(ys) if ys else 0

    overrides = {"strokeColor": stroke, "backgroundColor": "transparent", "points": points_list}
    if group_id:
        overrides["groupIds"] = [group_id]
    overrides.update(style_overrides)
    return _base_element("line", x, y, width, height, **overrides)
