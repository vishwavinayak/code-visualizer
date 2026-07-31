"""Tests for the Excalidraw element primitives."""

import json
from code_visualizer.primitives.elements import (
    make_rectangle,
    make_ellipse,
    make_diamond,
    make_text,
    make_arrow,
    make_line,
    bind_text_to_container,
    bind_arrow_to_shapes,
)
from code_visualizer.primitives.colors import PALETTE, get_color, get_step_color
from code_visualizer.primitives.styles import CELL_STYLE, NODE_STYLE


class TestMakeText:
    def test_basic_text(self):
        elem = make_text(100, 200, "Hello")
        assert elem["type"] == "text"
        assert elem["x"] == 100
        assert elem["y"] == 200
        assert elem["text"] == "Hello"
        assert elem["originalText"] == "Hello"
        assert elem["fontSize"] == 20
        assert elem["fontFamily"] == 1
        assert elem["containerId"] is None
        assert "id" in elem

    def test_text_custom_style(self):
        elem = make_text(0, 0, "Test", font_size=32, font_family=3, color="#ff0000")
        assert elem["fontSize"] == 32
        assert elem["fontFamily"] == 3
        assert elem["strokeColor"] == "#ff0000"


class TestMakeRectangle:
    def test_basic_rect(self):
        elements = make_rectangle(10, 20, 100, 50)
        assert len(elements) == 1
        rect = elements[0]
        assert rect["type"] == "rectangle"
        assert rect["x"] == 10
        assert rect["y"] == 20
        assert rect["width"] == 100
        assert rect["height"] == 50

    def test_rect_with_label(self):
        elements = make_rectangle(10, 20, 100, 50, label="42")
        assert len(elements) == 2
        rect = elements[0]
        text = elements[1]
        assert rect["type"] == "rectangle"
        assert text["type"] == "text"
        assert text["containerId"] == rect["id"]
        assert text["text"] == "42"
        # Check bidirectional binding
        assert any(b["id"] == text["id"] for b in rect["boundElements"])

    def test_rect_with_fill(self):
        elements = make_rectangle(0, 0, 60, 50, fill="#4fc3f7", stroke="#0288d1")
        rect = elements[0]
        assert rect["backgroundColor"] == "#4fc3f7"
        assert rect["strokeColor"] == "#0288d1"

    def test_rect_rounded_corners(self):
        elements = make_rectangle(0, 0, 60, 50, corner_radius=8)
        rect = elements[0]
        assert rect["roundness"] == {"type": 3}


class TestMakeEllipse:
    def test_basic_ellipse(self):
        elements = make_ellipse(10, 20, 50, 50)
        assert len(elements) == 1
        assert elements[0]["type"] == "ellipse"

    def test_ellipse_with_label(self):
        elements = make_ellipse(10, 20, 50, 50, label="A")
        assert len(elements) == 2
        assert elements[1]["type"] == "text"
        assert elements[1]["containerId"] == elements[0]["id"]


class TestMakeArrow:
    def test_basic_arrow(self):
        elements = make_arrow(0, 0, 100, 50)
        assert len(elements) == 1
        arrow = elements[0]
        assert arrow["type"] == "arrow"
        assert arrow["points"] == [[0, 0], [100, 50]]
        assert arrow["endArrowhead"] == "arrow"
        assert arrow["startArrowhead"] is None

    def test_arrow_with_label(self):
        elements = make_arrow(0, 0, 100, 0, label="next")
        assert len(elements) == 2
        assert elements[1]["type"] == "text"
        assert elements[1]["text"] == "next"


class TestMakeLine:
    def test_basic_line(self):
        elem = make_line([[0, 0], [100, 0], [100, 100]])
        assert elem["type"] == "line"
        assert elem["points"] == [[0, 0], [100, 0], [100, 100]]


class TestBindings:
    def test_bind_text_to_container(self):
        rect = make_rectangle(10, 20, 100, 50)[0]
        text = make_text(0, 0, "Hi")
        bind_text_to_container(rect, text)
        assert text["containerId"] == rect["id"]
        assert text["textAlign"] == "center"
        assert text["verticalAlign"] == "middle"
        assert any(b["id"] == text["id"] for b in rect["boundElements"])

    def test_bind_arrow_to_shapes(self):
        rect1 = make_rectangle(0, 0, 100, 50)[0]
        rect2 = make_rectangle(200, 0, 100, 50)[0]
        arrow = make_arrow(100, 25, 200, 25)[0]
        bind_arrow_to_shapes(arrow, rect1, rect2)
        assert arrow["startBinding"]["elementId"] == rect1["id"]
        assert arrow["endBinding"]["elementId"] == rect2["id"]
        assert any(b["id"] == arrow["id"] for b in rect1["boundElements"])
        assert any(b["id"] == arrow["id"] for b in rect2["boundElements"])


class TestColors:
    def test_palette_has_all_colors(self):
        expected = ["default", "highlighted", "visited", "current",
                    "pointer_a", "pointer_b", "pointer_c",
                    "success", "error", "comparing", "swapping", "found"]
        for name in expected:
            assert name in PALETTE
            assert "fill" in PALETTE[name]
            assert "stroke" in PALETTE[name]

    def test_get_color_existing(self):
        color = get_color("highlighted")
        assert color["fill"] == "#4fc3f7"

    def test_get_color_fallback(self):
        color = get_color("nonexistent")
        assert color == PALETTE["default"]

    def test_step_colors_cycle(self):
        c0 = get_step_color(0)
        c8 = get_step_color(8)
        assert c0 == c8  # Should cycle after 8


class TestExcalidrawFormat:
    """Verify generated elements are valid Excalidraw JSON."""

    def test_element_is_json_serializable(self):
        elements = make_rectangle(10, 20, 100, 50, fill="#4fc3f7", label="42")
        json_str = json.dumps(elements)
        parsed = json.loads(json_str)
        assert len(parsed) == 2

    def test_all_required_fields_present(self):
        rect = make_rectangle(0, 0, 100, 50)[0]
        required_fields = [
            "id", "type", "x", "y", "width", "height", "angle",
            "strokeColor", "backgroundColor", "fillStyle", "strokeWidth",
            "strokeStyle", "roughness", "opacity", "groupIds", "frameId",
            "roundness", "seed", "version", "versionNonce", "isDeleted",
            "boundElements", "updated", "link", "locked",
        ]
        for field in required_fields:
            assert field in rect, f"Missing field: {field}"
