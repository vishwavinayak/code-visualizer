import json

from conftest import trace_payload

from code_visualizer.cli import main, parse_mapping, parse_values


def test_parse_helpers():
    assert parse_values("1, 2, x, null") == [1, 2, "x", None]
    assert parse_values("[1, [2]]") == [1, [2]]
    assert parse_mapping("0:visited,1:found") == {"0": "visited", "1": "found"}
    assert parse_mapping("l:0,r:3", int_values=True) == {"l": 0, "r": 3}


def test_trace_command(tmp_path, capsys):
    src = tmp_path / "t.json"
    src.write_text(json.dumps({"title": "CLI", "steps": [{"description": "s", "data_structures": []}]}))
    assert main(["trace", str(src), "-o", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "1 step)" in out
    html = (tmp_path / "cli_trace.html").read_text(encoding="utf-8")
    assert trace_payload(html)["title"] == "CLI"


def test_array_and_linkedlist_commands(tmp_path):
    assert main(["array", "2,7,11", "--pointers", "i:1", "-o", str(tmp_path)]) == 0
    assert main(["linkedlist", "1,2,3", "--cycle-to", "0", "-o", str(tmp_path)]) == 0
    ll = trace_payload((tmp_path / "linked_list_linkedlist.html").read_text(encoding="utf-8"))
    assert ll["steps"][0]["data_structures"][0]["connections"] == [[2, 0]]
