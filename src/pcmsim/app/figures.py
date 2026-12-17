"""Plotly figure builders for the dashboard (pure functions of CaseRun data)."""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from . import state
from .state import CaseRun

FONT = "IBM Plex Sans, system-ui, -apple-system, Segoe UI, sans-serif"
CASE_COLORS = {
    "light": {"buffer": "#0a62bd", "none": "#d4490f", "cu_volume": "#1d2228", "cu_mass": "#7a8696"},
    "dark": {"buffer": "#6aaee8", "none": "#ef8f52", "cu_volume": "#dfe3e8", "cu_mass": "#8a95a5"},
}
THEMES = {
    "light": {"paper": "#ffffff", "plot": "#f6f7f9", "text": "#14181d", "grid": "#d6dbe1"},
    "dark": {"paper": "#171b21", "plot": "#11141a", "text": "#e6e9ed", "grid": "#2b323c"},
}


def _layout(theme: str, height: int, **kw) -> dict:
    th = THEMES[theme]
    base = dict(height=height, margin=dict(l=55, r=15, t=30, b=40), paper_bgcolor=th["paper"],
                plot_bgcolor=th["plot"], font=dict(family=FONT, size=12, color=th["text"]),
                legend=dict(orientation="h", y=1.12))
    base.update(kw)
    return base


def _axes(fig, theme):
    g = THEMES[theme]["grid"]
    fig.update_xaxes(gridcolor=g, zerolinecolor=g)
    fig.update_yaxes(gridcolor=g, zerolinecolor=g)
    return fig


def _centres(e: np.ndarray) -> np.ndarray:
    return 0.5 * (e[1:] + e[:-1])


def empty_fig(theme: str, text: str = "Press Run simulation", height: int = 420) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(**_layout(theme, height, xaxis=dict(visible=False), yaxis=dict(visible=False),
                                annotations=[dict(text=text, showarrow=False, font=dict(size=14))]))
    return fig


def field_fig(c: CaseRun, idx: int, what: str, theme: str, zrange: tuple[float, float] | None = None,
              height: int = 420) -> go.Figure:
    """2D heatmap. what = "T" (turbo, melt front as a white line) or "fl" (liquid fraction)."""
    T = c.snap_T[idx]
    fl = c.snap_fl[idx]
    arr = T if what == "T" else fl
    xe, ye, z = state.display_field(c, arr)
    xc, yc = _centres(xe), _centres(ye)
    fig = go.Figure()
    if what == "T":
        zmin, zmax = zrange if zrange else (float(T.min()), float(T.max()))
        fig.add_heatmap(x=xc, y=yc, z=z, colorscale="Turbo", zmin=zmin, zmax=zmax,
                        colorbar=dict(title="T (C)"), hovertemplate="x %{x:.2f} mm<br>y %{y:.3f} mm<br>%{z:.2f} C<extra></extra>")
        if np.nanmin(fl) < 0.5 < np.nanmax(fl):
            _, _, zf = state.display_field(c, fl)
            _add_front(fig, xc, yc, zf)
    else:
        fig.add_heatmap(x=xc, y=yc, z=z, colorscale="Blues", zmin=0, zmax=1,
                        colorbar=dict(title="liquid"), hovertemplate="x %{x:.2f} mm<br>y %{y:.3f} mm<br>%{z:.2f}<extra></extra>")
        if np.nanmin(fl) < 0.5 < np.nanmax(fl):
            _add_front(fig, xc, yc, state.display_field(c, fl)[2], color="#c98a00")
    wide = len(xc) > 1
    fig.update_layout(**_layout(theme, height, xaxis=dict(title="x (mm)", constrain="domain"),
                                yaxis=dict(title="y (mm)", **(dict(scaleanchor="x") if wide else {})),
                                title=dict(text=f"{c.label}: t = {c.snap_t[idx]:.1f} s", font=dict(size=13))))
    return _axes(fig, theme)


def _add_front(fig, xc, yc, zf, color="#ffffff"):
    if len(xc) < 2:
        return
    fig.add_contour(x=xc, y=yc, z=zf, showscale=False, contours=dict(start=0.5, end=0.5, size=1, coloring="lines"),
                    line=dict(color=color, width=2.5), colorscale=[[0, color], [1, color]],
                    hoverinfo="skip", name="melt front")


def surface_fig(c: CaseRun, idx: int, theme: str, zrange=None, height: int = 460) -> go.Figure:
    """Temperature as a surface over the (x, y) cross-section."""
    xe, ye, z = state.display_field(c, c.snap_T[idx])
    xc, yc = _centres(xe), _centres(ye)
    if z.shape[1] == 1:  # 1D column: extrude to two columns
        xc, z = xe, np.repeat(z, 2, axis=1)
    zmin, zmax = zrange if zrange else (float(z.min()), float(z.max()))
    fig = go.Figure(go.Surface(x=xc, y=yc, z=z, colorscale="Turbo", cmin=zmin, cmax=zmax,
                               colorbar=dict(title="T (C)")))
    th = THEMES[theme]
    fig.update_layout(**_layout(theme, height, scene=dict(
        xaxis=dict(title="x (mm)", backgroundcolor=th["plot"], gridcolor=th["grid"]),
        yaxis=dict(title="y (mm)", backgroundcolor=th["plot"], gridcolor=th["grid"]),
        zaxis=dict(title="T (C)", range=[zmin, zmax], backgroundcolor=th["plot"], gridcolor=th["grid"]),
        aspectmode="manual", aspectratio=dict(x=1.2, y=1.2, z=0.8)),
        title=dict(text=f"{c.label}: t = {c.snap_t[idx]:.1f} s", font=dict(size=13))))
    return fig


def mesh_fig(c: CaseRun, theme: str, height: int = 420) -> go.Figure:
    """Material map with the cell edges drawn as grid lines."""
    xe, ye, ids = state.display_field(c, c.mat_id.astype(float))
    xc, yc = _centres(xe), _centres(ye)
    n = len(c.mat_names)
    palette = ["#c27b40", "#9ba6b4", "#86b8e3", "#e3b84a", "#7bb98d", "#b08bd0", "#d98a8a", "#6aaee8"]
    # discrete colours: one flat band per material index
    scale = []
    for i in range(n):
        col = palette[i % len(palette)]
        scale += [[i / n, col], [(i + 1) / n, col]]
    names = np.array(c.mat_names, dtype=object)[ids.astype(int)]
    fig = go.Figure(go.Heatmap(x=xc, y=yc, z=ids, zmin=0, zmax=n, colorscale=scale, showscale=False,
                               xgap=1, ygap=1, customdata=names,
                               hovertemplate="x %{x:.2f} mm<br>y %{y:.3f} mm<br>%{customdata}<extra></extra>"))
    # legend entries for materials that appear in the map
    used = sorted({int(i) for i in np.unique(ids)})
    for i in used:
        fig.add_scatter(x=[None], y=[None], mode="markers", marker=dict(size=10, color=palette[i % len(palette)], symbol="square"),
                        name=c.mat_names[i])
    fig.update_layout(**_layout(theme, height, xaxis=dict(title="x (mm)"), yaxis=dict(title="y (mm)"),
                                title=dict(text=f"{len(xc)} x {len(yc)} cells", font=dict(size=13))))
    return _axes(fig, theme)


def compare_fig(rows: list[dict], theme: str, height: int = 360) -> go.Figure:
    names = [r["case"] for r in rows]
    cols = CASE_COLORS[theme]
    fig = go.Figure()
    fig.add_bar(x=names, y=[r["peak"] for r in rows], name="peak", marker_color=cols["buffer"],
                text=[f"{r['peak']:.1f}" for r in rows], textposition="outside")
    fig.add_bar(x=names, y=[r["trough"] for r in rows], name="trough", marker_color=cols["cu_mass"],
                text=[f"{r['trough']:.1f}" for r in rows], textposition="outside")
    lo = min(r["trough"] for r in rows)
    fig.update_layout(**_layout(theme, height, barmode="group", yaxis=dict(title="junction T (C)", range=[max(lo - 10, 0), None])))
    return _axes(fig, theme)


def history_fig(cases: dict[str, CaseRun], kind: str, theme: str, t_cursor: float | None = None,
                selected: str = "buffer", height: int = 230) -> go.Figure:
    """kind: "T" (junction T_max), "melt" or "res" (energy residual, log)."""
    cols = CASE_COLORS[theme]
    fig = go.Figure()
    for key, c in cases.items():
        if kind == "T":
            y, t = c.T_max, c.t
        elif kind == "melt":
            if not c.melt_fraction.any() and key != "buffer":
                continue  # baselines without PCM have no melt fraction
            y, t = c.melt_fraction, c.t
        else:
            y, t = np.maximum(np.abs(c.residual[1:]), 1e-18), c.t[1:]
        fig.add_scatter(x=t, y=y, mode="lines", name=state.CASE_TITLES[key],
                        line=dict(color=cols[key], width=2.5 if key == selected else 1.2))
    if t_cursor is not None:
        fig.add_vline(x=t_cursor, line=dict(color=THEMES[theme]["text"], width=1, dash="dot"))
    ytitle = {"T": "T_max (C)", "melt": "melt fraction", "res": "|residual| (J)"}[kind]
    fig.update_layout(**_layout(theme, height, xaxis=dict(title="t (s)"),
                                yaxis=dict(title=ytitle, type="log" if kind == "res" else "linear",
                                           **({"range": [-0.02, 1.02]} if kind == "melt" else {})),
                                showlegend=kind == "T"))
    return _axes(fig, theme)
