"""Live Dash/DMC/Plotly workspace for the annotation overlay prototype."""

import json
from typing import Any
from urllib.parse import quote

import dash
import dash_mantine_components as dmc  # type: ignore
import plotly.graph_objects as go  # type: ignore
from dash import ALL, Input, Output, State, _dash_renderer, callback, ctx, dcc, html
from dash.exceptions import PreventUpdate

from dash_konva_annotation import (
    AnnotationLayer,
    AnnotationLayerAnnotation,
    AnnotationLayerMode,
    AnnotationLayerTool,
)

_dash_renderer._set_react_version("19.2.4")

if not hasattr(dmc, "FloatingWindow"):
    raise RuntimeError(
        "This demo requires a Dash Mantine Components prerelease build with "
        "FloatingWindow. Build both its JavaScript and Python components first."
    )


def build_figure() -> go.Figure:
    """Build and return the initial Plotly figure."""
    figure = go.Figure(
        data=[
            go.Scatter(
                x=[1, 2, 3, 4, 5, 6],
                y=[3, 5, 4, 8, 6, 9],
                mode="lines+markers",
                line={"color": "#228be6", "width": 3},
                marker={"size": 9},
                name="Measured response",
            )
        ]
    )
    figure.update_layout(
        title="Live Plotly response chart",
        margin={"l": 35, "r": 20, "t": 55, "b": 35},
        paper_bgcolor="rgba(255,255,255,0)",
        plot_bgcolor="rgba(255,255,255,0)",
        dragmode="zoom",
    )
    return figure


app = dash.Dash(__name__, title="Dash Konva Annotation MVP")

TOOLS = {
    "select": ("Select", '<path d="M5 3l13 9-6 1-3 6z"/>'),
    "pen": ("Pen", '<path d="M4 20l4-1L19 8l-3-3L5 16z"/><path d="M14 7l3 3"/>'),
    "arrow": ("Arrow", '<path d="M4 20L20 4M12 4h8v8"/>'),
    "line": ("Line", '<path d="M4 20L20 4"/>'),
    "highlighter": (
        "Highlighter",
        '<path d="M4 18l9-9 4 4-9 9H4zM12 8l3-3 4 4-3 3M3 22h10"/>',
    ),
    "rectangle": ("Rectangle", '<rect x="4" y="6" width="16" height="12" rx="1"/>'),
    "ellipse": ("Ellipse", '<ellipse cx="12" cy="12" rx="9" ry="6"/>'),
    "text": ("Text", '<path d="M4 6h16M12 6v13M9 19h6"/>'),
    "pin": (
        "Pin",
        '<path d="M12 21s-6-6-6-11a6 6 0 1112 0c0 5-6 11-6 11z"/><circle cx="12" cy="10" r="2"/>',
    ),
    "callout": ("Callout", '<path d="M4 5h16v11H9l-5 4z"/><path d="M7 9h10M7 12h7"/>'),
}


def tool_icon(paths: str) -> html.Img:
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="22" height="22" '
        'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
        f"{paths}</svg>"
    )
    return html.Img(src="data:image/svg+xml," + quote(svg), alt="", width=22, height=22)


def toolbox() -> dmc.FloatingWindow:
    return dmc.FloatingWindow(
        [
            dmc.Group(
                [
                    dmc.Text("Annotation toolbox", fw=600),
                    dmc.Tooltip(
                        dmc.ActionIcon(
                            "×",
                            id="close-toolbox",
                            variant="subtle",
                            **{"aria-label": "Close toolbox"},
                        ),
                        label="Close toolbox",
                    ),
                ],
                justify="space-between",
                className="annotation-toolbox-handle",
                px="md",
                py="xs",
                style={"cursor": "move", "borderBottom": "1px solid #dee2e6"},
            ),
            dmc.Stack(
                [
                    dmc.Text("Tools", size="sm", fw=600),
                    dmc.Group(
                        [
                            dmc.Tooltip(
                                dmc.ActionIcon(
                                    tool_icon(paths),
                                    id={"type": "annotation-tool", "tool": name},
                                    variant="filled" if name == "pen" else "light",
                                    size="lg",
                                    **{
                                        "aria-label": label,
                                        "aria-pressed": name == "pen",
                                    },
                                ),
                                label=label,
                            )
                            for name, (label, paths) in TOOLS.items()
                        ],
                        gap="xs",
                    ),
                    dmc.Accordion(
                        [
                            dmc.AccordionItem(
                                [
                                    dmc.AccordionControl("Style options"),
                                    dmc.AccordionPanel(
                                        dmc.Stack(
                                            [
                                                dmc.Text(
                                                    "Color and text size update the selection and "
                                                    "defaults. Stroke width applies to new "
                                                    "annotations only.",
                                                    size="xs",
                                                    c="dimmed",
                                                ),
                                                dmc.ColorInput(
                                                    id="color-control",
                                                    label="Color",
                                                    value="#e03131",
                                                ),
                                                dmc.Stack(
                                                    [
                                                        dmc.Text(
                                                            "Stroke width (new annotations)",
                                                            size="sm",
                                                        ),
                                                        dmc.Slider(
                                                            id="stroke-control",
                                                            min=1,
                                                            max=12,
                                                            step=1,
                                                            value=3,
                                                            thumbLabel="Stroke width for new "
                                                                       "annotations",
                                                        ),
                                                    ],
                                                    gap=2,
                                                ),
                                                dmc.Stack(
                                                    [
                                                        dmc.Text(
                                                            "Font size", size="sm"
                                                        ),
                                                        dmc.Slider(
                                                            id="font-size-control",
                                                            min=10,
                                                            max=48,
                                                            step=1,
                                                            value=18,
                                                            thumbLabel="Font size",
                                                        ),
                                                    ],
                                                    gap=2,
                                                ),
                                            ],
                                            gap="sm",
                                        )
                                    ),
                                ],
                                value="style",
                            )
                        ],
                        value=None,
                        keepMounted=True,
                    ),
                    dmc.Group(
                        [
                            dmc.Button(
                                "Undo",
                                id="undo-button",
                                variant="light",
                                disabled=True,
                                size="xs",
                            ),
                            dmc.Button(
                                "Redo",
                                id="redo-button",
                                variant="light",
                                disabled=True,
                                size="xs",
                            ),
                        ],
                        gap="xs",
                    ),
                ],
                p="md",
                gap="sm",
            ),
        ],
        id="annotation-toolbox",
        initialPosition={"right": 20, "top": 80},
        dragHandleSelector=".annotation-toolbox-handle",
        excludeDragHandleSelector="button",
        constrainToViewport=True,
        w=320,
        mah="calc(100vh - 90px)",
        style={"overflowY": "auto"},
        withBorder=True,
        shadow="lg",
        radius="md",
    )


app.layout = dmc.MantineProvider(
    dmc.AppShell(
        [
            dcc.Store(id="mode-control", data="edit"),
            dcc.Store(id="tool-control", data="pen"),
            dmc.AppShellHeader(
                dmc.Group(
                    [
                        dmc.Title("Dash Konva Annotation MVP", order=3),
                        dmc.Menu(
                            [
                                dmc.MenuTarget(
                                    dmc.Button("Annotations", variant="light")
                                ),
                                dmc.MenuDropdown(
                                    [
                                        dmc.MenuLabel("Annotation mode"),
                                        *[
                                            dmc.MenuItem(
                                                label,
                                                id={
                                                    "type": "annotation-mode",
                                                    "mode": mode,
                                                },
                                            )
                                            for mode, label in [
                                                ("edit", "Edit"),
                                                ("view", "View"),
                                                ("hidden", "Hidden"),
                                            ]
                                        ],
                                        dmc.MenuDivider(),
                                        dmc.MenuItem("Open toolbox", id="open-toolbox"),
                                        dmc.MenuDivider(),
                                        dmc.MenuItem(
                                            "Clear All", id="clear-button", color="red"
                                        ),
                                    ]
                                ),
                            ],
                            position="bottom-end",
                        ),
                    ],
                    justify="space-between",
                    h="100%",
                    px="md",
                )
            ),
            toolbox(),
            dmc.AppShellMain(
                [
                    dmc.Text(
                        "Choose Edit, View, or Hidden from the annotation menu.",
                        c="dimmed",
                        mb="md",
                    ),
                    html.Div(
                        [
                            html.Div(
                                dmc.Grid(
                                    [
                                        dmc.GridCol(
                                            dmc.Card(
                                                [
                                                    dmc.Group(
                                                        [
                                                            dmc.Title(
                                                                "Workspace status",
                                                                order=4,
                                                            ),
                                                            dmc.Badge(
                                                                "LIVE", color="green"
                                                            ),
                                                        ],
                                                        justify="space-between",
                                                        mb="sm",
                                                    ),
                                                    dmc.Text(
                                                        "System: ADAMS-04",
                                                        id="system-label",
                                                        mb=4,
                                                    ),
                                                    dmc.Text(
                                                        "Operator: Demonstration User",
                                                        mb=4,
                                                    ),
                                                    dmc.Text(
                                                        "Last update: just now",
                                                        c="dimmed",
                                                        mb="md",
                                                    ),
                                                    dmc.Button(
                                                        "Increment live counter",
                                                        id="counter-button",
                                                    ),
                                                    dmc.Text(
                                                        "Button clicks: 0",
                                                        id="counter-label",
                                                        mt="sm",
                                                    ),
                                                ],
                                                withBorder=True,
                                                shadow="sm",
                                                radius="md",
                                            ),
                                            span={"base": 12, "md": 5},
                                        ),
                                        dmc.GridCol(
                                            dmc.Card(
                                                dcc.Graph(
                                                    id="response-graph",
                                                    figure=build_figure(),
                                                    config={"displayModeBar": True},
                                                    style={"height": 330},
                                                ),
                                                withBorder=True,
                                                shadow="sm",
                                                radius="md",
                                                p="sm",
                                            ),
                                            span={"base": 12, "md": 7},
                                        ),
                                        dmc.GridCol(
                                            dmc.Card(
                                                [
                                                    dmc.Title(
                                                        "Interactive controls",
                                                        order=4,
                                                        mb="sm",
                                                    ),
                                                    dmc.Select(
                                                        id="workspace-select",
                                                        label="Active subsystem",
                                                        value="cooling",
                                                        data=[
                                                            {
                                                                "value": "cooling",
                                                                "label": "Cooling loop",
                                                            },
                                                            {
                                                                "value": "power",
                                                                "label": "Power unit",
                                                            },
                                                            {
                                                                "value": "sensors",
                                                                "label": "Sensor array",
                                                            },
                                                        ],
                                                        mb="md",
                                                    ),
                                                    dmc.Switch(
                                                        id="monitor-switch",
                                                        label="Live monitoring",
                                                        checked=True,
                                                        mb="md",
                                                    ),
                                                    dmc.Accordion(
                                                        [
                                                            dmc.AccordionItem(
                                                                [
                                                                    dmc.AccordionControl(
                                                                        "Additional system details"
                                                                    ),
                                                                    dmc.AccordionPanel(
                                                                        "This panel changes the "
                                                                        "workspace layout and "
                                                                        "exercises ResizeObserver."
                                                                    ),
                                                                ],
                                                                value="details",
                                                            )
                                                        ],
                                                        value=None,
                                                    ),
                                                    dmc.Text(
                                                        "Selected subsystem: Cooling loop",
                                                        id="selection-label",
                                                        mt="sm",
                                                        c="dimmed",
                                                    ),
                                                ],
                                                withBorder=True,
                                                shadow="sm",
                                                radius="md",
                                            ),
                                            span=12,
                                        ),
                                    ],
                                    gap="md",
                                ),
                                className="demo-workspace",
                            ),
                            AnnotationLayer(
                                id="annotation-layer",
                                mode="edit",
                                tool="pen",
                                annotations=[],
                                color="#e03131",
                                strokeWidth=3,
                                fontSize=18,
                                selectedId=None,
                                persistence=True,
                            ),
                        ],
                        className="annotatable-region",
                    ),
                    dmc.Title("Annotation JSON", order=4, mt="lg", mb="xs"),
                    html.Pre(
                        "[]",
                        id="annotation-json",
                        className="annotation-json",
                    ),
                ],
                style={"maxWidth": 1440, "margin": "0 auto", "paddingInline": 24},
            ),
        ],
        header={"height": 60},
        padding="md",
    )
)


@callback(
    Output("mode-control", "data"),
    Input({"type": "annotation-mode", "mode": ALL}, "n_clicks"),
    Input("close-toolbox", "n_clicks"),
    prevent_initial_call=True,
)
def choose_mode(_clicks: list[int | None], _close: int | None) -> str:
    if not ctx.triggered[0]["value"] or not ctx.triggered_id:
        raise PreventUpdate
    if ctx.triggered_id == "close-toolbox":
        return "view"
    return ctx.triggered_id["mode"]


@callback(
    Output({"type": "annotation-mode", "mode": ALL}, "children"),
    Output({"type": "annotation-mode", "mode": ALL}, "color"),
    Input("mode-control", "data"),
    State({"type": "annotation-mode", "mode": ALL}, "id"),
)
def highlight_mode(mode: str, ids: list[dict[str, str]]) -> tuple[list[str], list[str]]:
    return (
        [
            f"{'✓ ' if item['mode'] == mode else ''}{item['mode'].title()}"
            for item in ids
        ],
        ["blue" if item["mode"] == mode else "dark" for item in ids],
    )


@callback(
    Output("annotation-toolbox", "display"),
    Output("open-toolbox", "disabled"),
    Input("mode-control", "data"),
    Input("open-toolbox", "n_clicks"),
)
def toggle_toolbox(mode: str, _open: int | None) -> tuple[str, bool]:
    if mode != "edit":
        return "none", True
    return "block", False


@callback(
    Output("tool-control", "data"),
    Input({"type": "annotation-tool", "tool": ALL}, "n_clicks"),
    prevent_initial_call=True,
)
def choose_tool(_clicks: list[int | None]) -> str:
    if not ctx.triggered[0]["value"] or not ctx.triggered_id:
        raise PreventUpdate
    return ctx.triggered_id["tool"]


@callback(
    Output({"type": "annotation-tool", "tool": ALL}, "variant"),
    Output({"type": "annotation-tool", "tool": ALL}, "aria-pressed"),
    Input("tool-control", "data"),
    State({"type": "annotation-tool", "tool": ALL}, "id"),
)
def highlight_tool(
    tool: str, ids: list[dict[str, str]]
) -> tuple[list[str], list[bool]]:
    return (
        ["filled" if item["tool"] == tool else "light" for item in ids],
        [item["tool"] == tool for item in ids],
    )


@callback(
    Output("color-control", "disabled"),
    Output("stroke-control", "disabled"),
    Output("font-size-control", "disabled"),
    Input("tool-control", "data"),
    Input("annotation-layer", "selectedId"),
    Input("annotation-layer", "annotations"),
)
def update_style_controls(
    tool: str,
    selected_id: str | None,
    annotations: list[AnnotationLayerAnnotation] | None,
) -> tuple[bool, bool, bool]:
    selected = next(
        (item for item in annotations or [] if item["id"] == selected_id), None
    )
    selected_has_text = bool(
        selected
        and (
            selected["type"] in ("text", "callout")
            or (selected["type"] in ("rectangle", "ellipse") and selected.get("label"))
        )
    )
    return (
        tool == "select" and selected is None,
        tool in ("select", "text"),
        tool not in ("text", "callout", "rectangle", "ellipse")
        and not selected_has_text,
    )


@callback(
    Output("annotation-layer", "mode"),
    Input("mode-control", "data"),
)
def update_mode(mode: AnnotationLayerMode) -> AnnotationLayerMode:
    return mode


@callback(
    Output("annotation-layer", "tool"),
    Input("tool-control", "data"),
)
def update_tool(tool: AnnotationLayerTool) -> AnnotationLayerTool:
    return tool


@callback(
    Output("annotation-layer", "color"),
    Input("color-control", "value"),
)
def update_color(color: str) -> str:
    return color


@callback(
    Output("annotation-layer", "strokeWidth"),
    Input("stroke-control", "value"),
)
def update_stroke_width(width: float) -> float:
    return width


@callback(
    Output("annotation-layer", "fontSize"),
    Input("font-size-control", "value"),
)
def update_font_size(size: float) -> float:
    return size


@callback(
    Output("annotation-layer", "annotations"),
    Input("clear-button", "n_clicks"),
    prevent_initial_call=True,
)
def clear_annotations(_clicks) -> list[dict[str, Any]]:
    return []


@callback(
    Output("annotation-layer", "undoRequest"),
    Input("undo-button", "n_clicks"),
    prevent_initial_call=True,
)
def request_undo(clicks: int) -> int:
    return clicks


@callback(
    Output("annotation-layer", "redoRequest"),
    Input("redo-button", "n_clicks"),
    prevent_initial_call=True,
)
def request_redo(clicks: int) -> int:
    return clicks


@callback(
    Output("undo-button", "disabled"),
    Output("redo-button", "disabled"),
    Input("annotation-layer", "canUndo"),
    Input("annotation-layer", "canRedo"),
)
def update_history_buttons(
    can_undo: bool | None,
    can_redo: bool | None,
) -> tuple[bool, bool]:
    undo_available = bool(can_undo)
    redo_available = bool(can_redo)
    return not undo_available, not redo_available


@callback(
    Output("annotation-json", "children"),
    Input("annotation-layer", "annotations"),
)
def show_annotations(annotations: list[AnnotationLayerAnnotation] | None) -> str:
    return json.dumps(annotations or [], indent=2)


@callback(
    Output("counter-label", "children"),
    Input("counter-button", "n_clicks"),
)
def show_counter(clicks: int | None) -> str:
    return f"Button clicks: {clicks or 0}"


@callback(
    Output("selection-label", "children"),
    Input("workspace-select", "value"),
)
def show_selection(value: str | None) -> str:
    return f"Selected subsystem: {value.title() if value else 'None'}"


if __name__ == "__main__":
    app.run(debug=True)
