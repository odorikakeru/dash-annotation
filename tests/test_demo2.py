import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

dmc = pytest.importorskip("dash_mantine_components")
if not hasattr(dmc, "FloatingWindow"):
    pytest.skip("The demo requires DMC FloatingWindow", allow_module_level=True)

spec = importlib.util.spec_from_file_location(
    "demo_app2", Path(__file__).parents[1] / "demo" / "app2.py"
)
assert spec is not None and spec.loader is not None
app2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app2)


def test_demo_layout_and_callbacks_serialize():
    client = app2.app.server.test_client()
    layout = client.get("/_dash-layout")
    dependencies = client.get("/_dash-dependencies")
    assert layout.status_code == 200
    assert b"FloatingWindow" in layout.data
    assert dependencies.status_code == 200
    assert b"annotation-toolbox" in dependencies.data


@pytest.mark.parametrize(
    ("tool", "selected", "expected"),
    [
        ("select", None, (True, True, True)),
        ("pen", None, (False, False, True)),
        ("text", None, (False, True, False)),
        ("rectangle", None, (False, False, False)),
        ("select", {"id": "1", "type": "text"}, (False, True, False)),
        ("select", {"id": "1", "type": "rectangle"}, (False, True, True)),
        (
            "select",
            {"id": "1", "type": "rectangle", "label": {"text": "Label"}},
            (False, True, False),
        ),
    ],
)
def test_contextual_style_controls(tool, selected, expected):
    annotations = [selected] if selected else []
    assert (
        app2.update_style_controls(tool, "1" if selected else None, annotations)
        == expected
    )


def test_active_mode_and_tool_highlights():
    modes = [{"mode": mode} for mode in ("edit", "view", "hidden")]
    labels, colors = app2.highlight_mode("view", modes)
    assert labels == ["Edit", "✓ View", "Hidden"]
    assert colors == ["dark", "blue", "dark"]

    tools = [{"tool": tool} for tool in ("select", "pen", "text")]
    assert app2.highlight_tool("text", tools) == (
        ["light", "light", "filled"],
        [False, False, True],
    )


@pytest.mark.parametrize(
    ("mode", "expected"),
    [
        ("edit", ("block", False)),
        ("view", ("none", True)),
        ("hidden", ("none", True)),
    ],
)
def test_toolbox_follows_mode(mode, expected):
    assert app2.toggle_toolbox(mode, None) == expected


def test_closing_toolbox_selects_view(monkeypatch):
    monkeypatch.setattr(
        app2,
        "ctx",
        SimpleNamespace(triggered_id="close-toolbox", triggered=[{"value": 1}]),
    )
    assert app2.choose_mode([None, None, None], 1) == "view"
