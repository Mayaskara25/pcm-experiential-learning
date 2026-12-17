"""NiceGUI dashboard: project tree, viewport tabs, playback, charts and properties panel.

Everything is served locally; fonts fall back to system fonts (no Google Fonts fetch).
"""
from __future__ import annotations

import argparse

from nicegui import run, ui

from . import figures, state

TITLE = "PCM·Sim"

CSS = """
:root, body { --bg:#eceff2; --panel:#ffffff; --line:#d6dbe1; --text:#14181d; --muted:#5a6573;
  --accent:#0a62bd; --sel:#e3edf9; --ok:#1e7a3c; --tm:#a8650b; }
body.body--dark { --bg:#0f1216; --panel:#171b21; --line:#2b323c; --text:#e6e9ed; --muted:#97a2b0;
  --accent:#6aaee8; --sel:#1f2b38; --ok:#86d29f; --tm:#e0b25a; }
body, .q-field, .q-btn, .q-tab, .q-item { font-family: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', sans-serif !important; }
.mono { font-family: 'IBM Plex Mono', ui-monospace, 'DejaVu Sans Mono', monospace; }
body { background: var(--bg); color: var(--text); font-size: 13px; }
.panel { background: var(--panel); border: 1px solid var(--line); border-radius: 6px; padding: 10px; }
.sect { font-size: 11px; font-weight: 600; letter-spacing: .06em; text-transform: uppercase; color: var(--muted); margin: 8px 0 2px; }
.muted { color: var(--muted); }
.tree-item { padding: 6px 8px; border-radius: 4px; cursor: pointer; width: 100%; }
.tree-item.sel { background: var(--sel); font-weight: 600; }
.q-tab-panels, .q-tab-panel { background: transparent !important; }
"""


def num(label, obj, attr, step=None, fmt=None, on_change=None, **kw):
    el = ui.number(label, value=getattr(obj, attr), step=step, format=fmt, on_change=on_change, **kw)
    el.props("dense outlined").classes("w-full")
    el.bind_value(obj, attr)
    return el


def build_page():
    form = state.Form()
    ctx = {"out": None, "case": "buffer", "idx": 0, "tab": "Temperature", "playing": False}
    prog = {"frac": 0.0, "msg": "", "running": False}
    dark = ui.dark_mode(False)

    def theme():
        return "dark" if dark.value else "light"

    # ---------------- header ----------------
    with ui.header().classes("items-center gap-4 px-4 py-2").style(
            "background: var(--panel); color: var(--text); border-bottom: 1px solid var(--line)"):
        ui.label(TITLE).style("font-weight:700; font-size:16px")
        ui.label("Transient thermal / PCM buffer layer").classes("muted")
        ui.space()
        status = ui.label("Not run yet").classes("muted")
        ui.button(icon="dark_mode", on_click=lambda: toggle_theme()).props("flat round dense").tooltip("Light / dark")
        run_btn = ui.button("Run simulation", icon="play_arrow", on_click=lambda: start_run()).props("no-caps unelevated")
    progress = ui.linear_progress(value=0, show_value=False).props("instant-feedback").classes("w-full")
    progress.set_visibility(False)

    with ui.row().classes("w-full no-wrap items-start gap-3 p-3"):
        # ---------------- project tree ----------------
        with ui.column().classes("panel gap-1").style("width:200px; flex:none"):
            ui.label("Project").classes("sect")
            tree_box = ui.column().classes("w-full gap-0")
            ui.label("Cases").classes("sect")
            ui.label("Select a case to show it in the viewport. All four share the workload and stack.").classes("muted").style("font-size:12px")

        # ---------------- viewport ----------------
        with ui.column().classes("gap-3").style("flex:1 1 0; min-width:0; overflow:hidden"):
            with ui.column().classes("panel w-full gap-1"):
                with ui.tabs().props("dense align=left no-caps active-color=primary outside-arrows mobile-arrows") as tabs:
                    for name in ("Temperature", "Liquid fraction", "3D", "Mesh", "Compare"):
                        ui.tab(name)
                with ui.tab_panels(tabs, value="Temperature", keep_alive=True).classes("w-full") as panels:
                    with ui.tab_panel("Temperature").classes("p-0"):
                        plot_T = ui.plotly(figures.empty_fig("light")).classes("w-full")
                    with ui.tab_panel("Liquid fraction").classes("p-0"):
                        plot_fl = ui.plotly(figures.empty_fig("light")).classes("w-full")
                    with ui.tab_panel("3D").classes("p-0"):
                        plot_3d = ui.plotly(figures.empty_fig("light", height=460)).classes("w-full")
                    with ui.tab_panel("Mesh").classes("p-0"):
                        plot_mesh = ui.plotly(figures.empty_fig("light")).classes("w-full")
                    with ui.tab_panel("Compare").classes("p-0"):
                        cmp_note = ui.label("").classes("muted")
                        cmp_table = ui.table(columns=[
                            {"name": "case", "label": "Case", "field": "case", "align": "left"},
                            {"name": "peak", "label": "Peak (C)", "field": "peak"},
                            {"name": "trough", "label": "Trough (C)", "field": "trough"},
                            {"name": "melt", "label": "Max melt fraction", "field": "melt"},
                            {"name": "dT", "label": "dT vs current (K)", "field": "dT"}],
                            rows=[], row_key="case").props("dense flat").classes("w-full")
                        plot_cmp = ui.plotly(figures.empty_fig("light", height=360)).classes("w-full")
                # playback bar
                with ui.row().classes("w-full items-center no-wrap gap-2"):
                    play_btn = ui.button(icon="play_arrow", on_click=lambda: toggle_play()).props("flat round dense")
                    slider = ui.slider(min=0, max=1, step=1, value=0, on_change=lambda e: set_idx(int(e.value))).props("label").classes("grow")
                    time_lbl = ui.label("t = - s").classes("mono").style("min-width:90px")
                timer = ui.timer(0.25, lambda: advance(), active=False)

            with ui.column().classes("panel w-full gap-1"):
                ui.label("Histories (all cases; selected case in bold; dotted line = playback time)").classes("sect")
                ch_T = ui.plotly(figures.empty_fig("light", "", 230)).classes("w-full")
                ch_fl = ui.plotly(figures.empty_fig("light", "", 230)).classes("w-full")
                ch_res = ui.plotly(figures.empty_fig("light", "", 230)).classes("w-full")

        # ---------------- properties ----------------
        with ui.column().classes("panel gap-1").style("width:270px; flex:none"):
            ui.label("Properties").classes("sect")
            ui.label("Stack").classes("sect")
            num("Die area (mm2)", form, "die_area_mm2", on_change=lambda: refresh_window())
            num("Coolant T (C)", form, "T_coolant", on_change=lambda: refresh_window())
            num("h_eff (W/m2K)", form, "h_eff", on_change=lambda: refresh_window())
            num("Fin pitch (mm)", form, "pitch_mm")

            ui.label("Buffer").classes("sect")
            ui.select(["none", "solid", "finned"], label="Kind", value=form.buffer_kind,
                      on_change=lambda: refresh_window()).props("dense outlined").classes("w-full").bind_value(form, "buffer_kind")
            mat_sel = ui.select(state.PCM_NAMES + state.SOLID_NAMES, label="Material", value=form.material,
                                on_change=lambda: (refresh_status(), refresh_window())).props("dense outlined").classes("w-full")
            mat_sel.bind_value(form, "material")
            mat_status = ui.label("").style("font-size:12px; font-weight:600; color: var(--tm)")
            num("Thickness (mm)", form, "thickness_mm", on_change=lambda: refresh_window())
            num("Metal (fin) fraction", form, "metal_fraction", step=0.05, on_change=lambda: refresh_window()) \
                .bind_visibility_from(form, "buffer_kind", backward=lambda v: v == "finned")
            ui.select(["none"] + state.FILLER_NAMES, label="Filler", value=form.filler,
                      on_change=lambda: refresh_window()).props("dense outlined").classes("w-full").bind_value(form, "filler")
            with ui.column().classes("w-full gap-1").bind_visibility_from(form, "filler", backward=lambda v: v != "none"):
                num("Filler fraction phi", form, "phi", step=0.05, on_change=lambda: refresh_window())
                ui.select(["maxwell_eucken", "parallel", "series", "hs_upper"], label="k model", value=form.k_model,
                          on_change=lambda: refresh_window()).props("dense outlined").classes("w-full").bind_value(form, "k_model")
            window_lbl = ui.label("").style("font-size:12px; color: var(--tm)")

            ui.label("Workload").classes("sect")
            ui.toggle({"square": "Square wave", "trace": "nvidia-smi CSV"}, value=form.workload_kind,
                      on_change=lambda: refresh_window()).props("dense no-caps").bind_value(form, "workload_kind")
            num("Idle (W)", form, "P_idle", on_change=lambda: refresh_window())
            num("Burst (W)", form, "P_burst", on_change=lambda: refresh_window())
            with ui.column().classes("w-full gap-1").bind_visibility_from(form, "workload_kind", backward=lambda v: v == "square"):
                num("Period (s)", form, "period")
                num("Duty", form, "duty", step=0.05)
            with ui.column().classes("w-full gap-1").bind_visibility_from(form, "workload_kind", backward=lambda v: v == "trace"):
                trace_lbl = ui.label("No file uploaded").classes("muted").style("font-size:12px")
                ui.upload(label="Upload CSV", auto_upload=True, on_upload=lambda e: on_upload(e)).props("dense flat").classes("w-full")
                ui.label("Scaled so the 5th/99th percentiles map to idle/burst.").classes("muted").style("font-size:11px")

            ui.label("Run").classes("sect")
            num("Cycles", form, "cycles", step=1, precision=0, min=1)
            num("dt (s, 0 = auto)", form, "dt", step=0.05, min=0)
            ui.checkbox("Start from idle steady state").bind_value(form, "start_steady")
            ui.checkbox("Periodic steady-state comparison").bind_value(form, "compare")

    # ---------------- behaviour ----------------
    def refresh_status():
        mat_status.set_text(f"Status: {state.material_status(form.material)}")

    def refresh_window():
        window_lbl.set_text(state.window_text(form))

    async def on_upload(e):
        data = await e.file.read()
        form.trace_path = state.write_trace_upload(data)
        trace_lbl.set_text(f"Loaded {e.file.name} ({len(data)} bytes)")

    def toggle_theme():
        dark.value = not dark.value
        redraw_all()

    def current():
        out = ctx["out"]
        return None if out is None else out.cases[ctx["case"]]

    def set_tab(v):
        ctx["tab"] = v
        redraw_view()
        # plots drawn while their panel was hidden have the wrong width; ask the browser to relayout
        ui.run_javascript("setTimeout(() => window.dispatchEvent(new Event('resize')), 150)")

    def set_idx(i):
        ctx["idx"] = i
        c = current()
        if c is not None:
            time_lbl.set_text(f"t = {c.snap_t[i]:.1f} s")
            redraw_view()
            redraw_charts()

    def toggle_play():
        ctx["playing"] = not ctx["playing"]
        timer.active = ctx["playing"]
        play_btn.props(f"icon={'pause' if ctx['playing'] else 'play_arrow'}")

    def advance():
        c = current()
        if c is None:
            return
        i = ctx["idx"] + 1
        if i >= len(c.snap_t):
            toggle_play()
            return
        slider.value = i  # triggers set_idx

    def select_case(key):
        ctx["case"] = key
        draw_tree()
        redraw_view()
        redraw_charts()

    def draw_tree():
        tree_box.clear()
        out = ctx["out"]
        with tree_box:
            for key in state.CASE_KEYS:
                if out is not None and key not in out.cases:
                    continue
                with ui.row().classes("tree-item items-center justify-between no-wrap" + (" sel" if key == ctx["case"] else "")).on(
                        "click", lambda _, k=key: select_case(k)):
                    ui.label(state.CASE_TITLES[key])
                    if out is not None:
                        ui.label(f"{out.cases[key].peak:.1f} C").classes("mono muted").style("font-size:11px")
            if out is not None:
                ui.label(out.cases["buffer"].label).classes("muted").style("font-size:11px; padding:4px 8px")

    def zrange():
        out = ctx["out"]
        c = current()
        return (float(min(x.snap_T.min() for x in out.cases.values())),
                float(max(x.snap_T.max() for x in out.cases.values()))) if out else None

    def redraw_view():
        th, c, i = theme(), current(), ctx["idx"]
        if c is None:
            return
        tab = ctx["tab"]
        if tab == "Temperature":
            plot_T.update_figure(figures.field_fig(c, i, "T", th, zrange()))
        elif tab == "Liquid fraction":
            plot_fl.update_figure(figures.field_fig(c, i, "fl", th))
        elif tab == "3D":
            plot_3d.update_figure(figures.surface_fig(c, i, th, zrange()))
        elif tab == "Mesh":
            plot_mesh.update_figure(figures.mesh_fig(c, th))
        elif tab == "Compare":
            rows = state.comparison_rows(ctx["out"])
            cmp_table.rows = [{"case": r["case"], "peak": f"{r['peak']:.2f}", "trough": f"{r['trough']:.2f}",
                               "melt": f"{r['melt_max']:.2f}", "dT": f"{r['dT']:+.2f}"} for r in rows]
            cmp_table.update()
            cmp_note.set_text("Periodic steady state (study.compare_with_copper). dT > 0: baseline is hotter than the current case."
                              if ctx["out"].comparison else "Transient-run peaks (periodic comparison switched off).")
            plot_cmp.update_figure(figures.compare_fig(rows, th))

    def redraw_charts():
        out = ctx["out"]
        if out is None:
            return
        th, c = theme(), current()
        tc = float(c.snap_t[ctx["idx"]])
        for el, kind in ((ch_T, "T"), (ch_fl, "melt"), (ch_res, "res")):
            el.update_figure(figures.history_fig(out.cases, kind, th, tc, ctx["case"]))

    def redraw_all():
        if ctx["out"] is None:
            for el in (plot_T, plot_fl, plot_3d, plot_mesh, plot_cmp):
                el.update_figure(figures.empty_fig(theme()))
            return
        redraw_view()
        redraw_charts()

    async def start_run():
        if prog["running"]:
            return
        prog.update(running=True, frac=0.0, msg="Starting")
        run_btn.disable()
        progress.set_visibility(True)
        ticker.activate()
        try:
            out = await run.io_bound(state.run_simulation, state.Form(**vars(form)),
                                     lambda f, m: prog.update(frac=f, msg=m))
        except Exception as e:  # report instead of leaving the UI stuck
            ui.notify(f"Run failed: {e}", type="negative")
            status.set_text(f"Failed: {e}")
        else:
            ctx.update(out=out, idx=0, case="buffer")
            n = len(out.cases["buffer"].snap_t)
            slider._props["max"] = n - 1
            slider.value = 0
            slider.update()
            time_lbl.set_text("t = 0.0 s")
            status.set_text(f"Solved: {out.t_end:g} s, dt {out.dt:g} s, {len(out.cases)} cases")
            draw_tree()
            redraw_view()
            redraw_charts()
        finally:
            prog["running"] = False
            run_btn.enable()
            progress.set_visibility(False)
            ticker.deactivate()

    def tick():
        progress.value = prog["frac"]
        status.set_text(f"{prog['msg']} ({prog['frac']:.0%})")

    ticker = ui.timer(0.2, tick, active=False)

    tabs.on_value_change(lambda e: set_tab(e.value))
    refresh_status()
    refresh_window()
    draw_tree()


@ui.page("/")
def index():
    ui.add_css(CSS)
    ui.query("body").classes("")
    build_page()


def cli():
    ap = argparse.ArgumentParser(description="PCM simulator dashboard (offline)")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    ui.run(title=TITLE, host=a.host, port=a.port, reload=False, show=False, favicon="🌡️")
