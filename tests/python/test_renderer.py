import re
import shutil
import subprocess

import pytest
from conftest import trace_payload

from code_visualizer.renderer import player_script, render_trace_html, safe_filename


def test_bundles_all_visualizer_modules_without_module_syntax():
    js = player_script()
    for marker in (
        "function createVisualizerPlayer",
        "function highlightLine",
        "function normalizeTrace",
    ):
        assert marker in js
    assert not re.search(r"^export\s", js, re.MULTILINE)
    assert not re.search(r"^import\s", js, re.MULTILINE)


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_exported_script_is_valid_javascript(tmp_path):
    html = render_trace_html("T", [{"description": "x", "data_structures": []}], code="x = 1")
    script = html.split('<script type="module">', 1)[1].split("</script>", 1)[0]
    path = tmp_path / "page.mjs"
    path.write_text(script, encoding="utf-8")
    result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_page_embeds_styles_and_trace():
    html = render_trace_html("Two Sum", [{"description": "step", "data_structures": []}], code="def f(): pass")
    assert html.startswith("<!DOCTYPE html>")
    assert "--color-accent-wash:" in html and "Martian Mono" in html  # tokens.css inlined
    assert ".vz-transport" in html  # visualizer.css inlined
    assert "@import" not in html  # relative imports are resolved by inlining
    assert "<title>Two Sum</title>" in html
    assert trace_payload(html)["code"] == "def f(): pass"
    assert "__PLAYER_JS__" not in html and "__STYLES__" not in html


def test_user_data_cannot_break_out_of_script():
    evil = "</script><img src=x onerror=alert(1)>"
    html = render_trace_html(evil, [{"description": evil, "data_structures": [{"type": "array", "data": [evil]}]}])
    assert html.count("</script>") == 1
    assert "<img" not in html
    assert trace_payload(html)["steps"][0]["description"] == evil


def test_placeholders_in_user_data_are_not_substituted():
    html = render_trace_html("__STYLES__", [{"description": "__PLAYER_JS__", "data_structures": []}])
    assert trace_payload(html) == {
        "title": "__STYLES__",
        "steps": [{"description": "__PLAYER_JS__", "data_structures": []}],
    }


def test_line_separators_are_escaped():
    html = render_trace_html("a b", [{"description": "c d", "data_structures": []}])
    script = html.split("const TRACE_DATA = ", 1)[1]
    assert " " not in script and " " not in script


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Two Sum", "two_sum_trace"),
        ("239. Sliding Window — nums=[8,7]", "239_sliding_window_nums87_trace"),
        ("///", "trace_trace"),
    ],
)
def test_safe_filename(title, expected):
    assert safe_filename(title, "trace") == expected
