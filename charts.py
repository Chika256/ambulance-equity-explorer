"""Charts for the dashboard. One blue for magnitude, orange for the chosen service."""

import pandas as pd
import plotly.graph_objects as go

from measures import Measure, show

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#b8b8b8"
DARK = "#6b6b6b"  # the England figure, when it stands among grey bars
ENGLAND = "England (all regions)"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
BLUES = [[0, "#dceafb"], [0.5, "#79b0ee"], [1, "#0f4c96"]]


def base_layout(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 8, "r": 16, "t": 8, "b": 8},
        plot_bgcolor="white",
        paper_bgcolor="white",
        font={"family": "system-ui, Segoe UI, sans-serif", "size": 13, "color": INK},
        showlegend=False,
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont_color=MUTED, automargin=True)
    return fig


def scaled(values: pd.Series | float, measure: Measure) -> pd.Series | float:
    return values * 100 if measure.unit == "%" else values


def suffix(measure: Measure) -> str:
    return "%" if measure.unit == "%" else (" min" if measure.unit == "min" else "")


def service_map(table: pd.DataFrame, shapes: dict, key: str, measure: Measure) -> go.Figure:
    text = [
        f"{n}<br>{show(v, measure.unit)}" for n, v in zip(table["service"], table[key], strict=True)
    ]
    fig = go.Figure(
        go.Choropleth(
            geojson=shapes,
            featureidkey="properties.service_code",
            locations=table.index,
            z=scaled(table[key], measure),
            colorscale=BLUES,
            marker={"line": {"color": "white", "width": 1.2}},
            colorbar={
                "orientation": "h",
                "y": -0.02,
                "yanchor": "top",
                "thickness": 10,
                "len": 0.7,
                "ticksuffix": suffix(measure),
                "nticks": 5,
            },
            text=text,
            hovertemplate="%{text}<extra></extra>",
        )
    )
    fig.update_geos(visible=False, projection_type="mercator", fitbounds="locations")
    base_layout(fig, 540)
    fig.update_layout(dragmode=False, margin={"l": 0, "r": 0, "t": 0, "b": 40})
    return fig


def ranking(table: pd.DataFrame, key: str, measure: Measure) -> go.Figure:
    """Services from lowest to highest, with England in grey among them."""
    ordered = table.sort_values(key)
    fig = bars(
        list(ordered["service"]),
        list(scaled(ordered[key], measure)),
        [show(value, measure.unit) for value in ordered[key]],
        {"England"},
    )
    fig.update_layout(height=540)
    return fig


def trend(monthly: pd.DataFrame, code: str, name: str, key: str) -> go.Figure:
    fig = go.Figure()
    for service, label, colour in (("ENG", "England", GREY), (code, name, ORANGE)):
        line = monthly[monthly["service_code"] == service]
        fig.add_scatter(
            x=line["month"],
            y=line[key],
            name=label,
            mode="lines",
            line={"color": colour, "width": 2.5},
            hovertemplate="%{y:.1f} min<extra>" + label + "</extra>",
        )
    base_layout(fig, 380)
    fig.update_layout(
        hovermode="x unified",
        showlegend=True,
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0},
        margin_t=40,
    )
    fig.update_yaxes(ticksuffix=" min", rangemode="tozero")
    return fig


def label_positions(
    x: pd.Series, y: pd.Series, names: pd.Series, line_x: float, line_y: float
) -> list[str]:
    """Pick a side for each label, away from other names and points and, if possible, the lines."""

    def unit(values: pd.Series, line: float) -> tuple[list[float], float]:
        low, spread = values.min(), (values.max() - values.min()) or 1
        return ((values - low) / spread).tolist(), (line - low) / spread

    (across, down_line), (up, over_line) = unit(x, line_x), unit(y, line_y)
    points = list(zip(across, up, strict=True))
    sides = {"top center": (0, 0.05), "bottom center": (0, -0.05),
             "middle right": (1, 0), "middle left": (-1, 0)}  # fmt: skip
    placed: list[tuple[float, float, float]] = []
    chosen = []
    for (px, py), name in zip(points, names, strict=True):
        half = 0.0085 * len(name)
        best = None
        for side, (dx, dy) in sides.items():
            cx, cy = px + dx * (half + 0.02), py + dy
            clash = sum(abs(cx - ox) < half + oh and abs(cy - oy) < 0.055 for ox, oy, oh in placed)
            clash += sum(abs(cx - ox) < half + 0.01 and abs(cy - oy) < 0.035 for ox, oy in points)
            clash += 0.4 * (abs(cx - down_line) < half) + 0.4 * (abs(cy - over_line) < 0.025)
            clash += 2 * (cx - half < -0.12 or cx + half > 1.12)
            if best is None or clash < best[0]:
                best = (clash, side, (cx, cy, half))
        placed.append(best[2])
        chosen.append(best[1])
    return chosen


def scatter(
    table: pd.DataFrame, england: pd.Series, x: str, y: str, across: Measure, up: Measure
) -> go.Figure:
    """One dot for each service, with dashed lines at the England figures."""
    xs, ys = scaled(table[x], across), scaled(table[y], up)
    england_x, england_y = scaled(england[x], across), scaled(england[y], up)
    hover = [
        f"<b>{row.service}</b><br>{across.label}: {show(row_x, across.unit)}"
        f"<br>{up.label}: {show(row_y, up.unit)}<br>Rural: {show(row.share_rural, '%')}"
        f"<br>Incidents per 1,000 people: {row.incidents_per_1000:.0f}"
        f"<br>Average handover: {show(row.handover_mean_min, 'min')}"
        for row, row_x, row_y in zip(table.itertuples(), table[x], table[y], strict=True)
    ]
    fig = go.Figure(
        go.Scatter(
            x=xs,
            y=ys,
            mode="markers+text",
            text=table["service"],
            textposition=label_positions(xs, ys, table["service"], england_x, england_y),
            marker={"size": 12, "color": BLUE, "line": {"color": "white", "width": 2}},
            customdata=hover,
            hovertemplate="%{customdata}<extra></extra>",
            cliponaxis=False,
        )
    )
    base_layout(fig, 500)
    fig.update_layout(margin={"t": 28, "r": 76})
    line = {"color": "#999999", "width": 1.2, "dash": "dash"}
    label = {"showarrow": False, "font": {"color": MUTED, "size": 12}}
    fig.add_vline(x=england_x, line=line, layer="below")
    fig.add_hline(y=england_y, line=line, layer="below")
    # The names sit outside the plot, where they cannot cover a service.
    fig.add_annotation(
        label,
        x=england_x,
        y=1,
        yref="paper",
        yanchor="bottom",
        text=f"England {show(england[x], across.unit)}",
    )
    fig.add_annotation(
        label,
        x=1,
        y=england_y,
        xref="paper",
        xanchor="left",
        xshift=4,
        align="left",
        text=f"England<br>{show(england[y], up.unit)}",
    )
    for update, values, measure in (
        (fig.update_xaxes, pd.concat([xs, pd.Series([england_x])]), across),
        (fig.update_yaxes, pd.concat([ys, pd.Series([england_y])]), up),
    ):
        pad = 0.14 * ((values.max() - values.min()) or 1)
        update(
            title=measure.label,
            ticksuffix=suffix(measure),
            range=[values.min() - pad, values.max() + pad],
        )
    return fig


def bars(names: list[str], values: list[float], text: list[str], muted: set[str]) -> go.Figure:
    fig = go.Figure(
        go.Bar(
            y=names,
            x=values,
            orientation="h",
            marker={"color": [GREY if name in muted else BLUE for name in names]},
            text=text,
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{text}<extra></extra>",
        )
    )
    base_layout(fig, 50 + 34 * len(names))
    fig.update_xaxes(range=[0, 1.2 * max(values)], showticklabels=False, showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_color=INK)
    fig.update_layout(bargap=0.35)
    return fig


def unrecorded(missing: pd.Series, area: str) -> go.Figure:
    """Every region, highest first: the chosen area in blue and England in dark grey."""
    ranked = missing.sort_values(ascending=False).rename({"England": ENGLAND})
    chosen = ENGLAND if area == "England" else area
    fig = shares(list(ranked.index), list(ranked), set(ranked.index) - {chosen})
    if chosen != ENGLAND:
        colours = [
            DARK if name == ENGLAND else colour
            for name, colour in zip(ranked.index, fig.data[0].marker.color, strict=True)
        ]
        fig.update_traces(marker_color=colours)
    return fig


def shares(names: list[str], values: list[float], muted: set[str]) -> go.Figure:
    return bars(names, values, [f"{100 * value:.1f}%" for value in values], muted)
