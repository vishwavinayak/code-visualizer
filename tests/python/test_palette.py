from code_visualizer.palette import PALETTE, STATES, get_color


def test_palette_has_fill_and_stroke_for_every_state():
    for name in ("default", *STATES):
        assert set(PALETTE[name]) == {"fill", "stroke"}


def test_states_match_the_renderer():
    renderer = (
        __import__("pathlib").Path(__file__).resolve().parents[2] / "extension/src/visualizer/renderer.js"
    ).read_text(encoding="utf-8")
    for state in STATES:
        assert f'"{state}"' in renderer, f"{state} missing from renderer.js STATES"


def test_get_color_falls_back_to_default():
    assert get_color("nonexistent") == PALETTE["default"]
    assert get_color("found") == PALETTE["found"]
