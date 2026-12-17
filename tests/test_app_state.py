import numpy as np

from pcmsim.app import state


def short_form(**kw):
    kw = {"period": 4.0, "cycles": 1, "n_snapshots": 5, "compare": False, **kw}
    return state.Form(**kw)


def test_build_from_defaults():
    f = state.Form()
    stack, buf, wl = state.build_stack(f), state.build_buffer(f), state.build_workload(f)
    assert abs(stack.die_area - 800e-6) < 1e-12
    assert buf.kind == "finned" and buf.material.name == "n_eicosane"
    assert wl(0.0) == 700.0
    assert "Material T_m" in state.window_text(f)
    assert state.material_status("n_eicosane").startswith("UNVERIFIED")


def test_filler_composite():
    f = state.Form(filler="graphite_filler", phi=0.1)
    assert state.buffer_material(f).k_s > state.LIB["n_eicosane"].k_s


def test_short_run_shapes_and_residual():
    out = state.run_simulation(short_form())
    assert set(out.cases) == set(state.CASE_KEYS)
    c = out.cases["buffer"]
    n = len(c.t)
    assert len(c.T_max) == len(c.melt_fraction) == len(c.residual) == len(c.junction) == n
    assert c.snap_T.shape == (5, len(c.y_edges) - 1, len(c.x_edges) - 1)
    assert c.snap_fl.shape == c.snap_T.shape and c.mirrored
    assert c.relative_residual < 1e-6
    xe, ye, arr = state.display_field(c, c.snap_T[0])
    assert arr.shape == (len(ye) - 1, len(xe) - 1)
    assert out.cases["none"].snap_T.shape[2] == 1


def test_progress_and_compare_all_four():
    seen = []
    out = state.run_simulation(short_form(n_snapshots=3, compare=True), lambda x, m: seen.append(x))
    assert seen[-1] == 1.0 and max(seen) <= 1.0
    rows = state.comparison_rows(out)
    assert len(rows) == 4
    assert all(np.isfinite(r["peak"]) for r in rows)


def test_no_buffer_case():
    out = state.run_simulation(short_form(buffer_kind="none"))
    assert "none" in out.cases and out.comparison is None
