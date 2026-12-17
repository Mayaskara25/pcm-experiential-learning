"""UI-independent logic: form values -> case -> run -> series, snapshots and comparison.

Nothing here imports NiceGUI, so it can be unit-tested without a browser.
"""
from __future__ import annotations

import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np

from .. import design, study, workloads
from ..cases import Buffer, GPUCase, GPUStack, copper_equal_mass, copper_equal_volume
from ..materials import Material, composite, load_library

LIB = load_library()
PCM_NAMES = [n for n, m in LIB.items() if m.is_pcm]
SOLID_NAMES = [n for n, m in LIB.items() if not m.is_pcm and n not in ("silicon", "tim_grease")]
FILLER_NAMES = ["graphite_filler", "pitch_carbon_fibre", "copper", "aluminium"]
CASE_KEYS = ("buffer", "none", "cu_volume", "cu_mass")
CASE_TITLES = {"buffer": "Current case", "none": "No buffer",
               "cu_volume": "Equal-volume Cu", "cu_mass": "Equal-mass Cu"}


def material_status(name: str) -> str:
    """Status label for the UI; anything not handbook-grade is flagged."""
    s = LIB[name].status or "unknown"
    return s if s == "handbook" else f"{s.upper()}: do not cite"


@dataclass
class Form:
    """Everything the properties panel edits, in the units the UI shows."""
    # stack
    die_area_mm2: float = 800.0
    T_coolant: float = 35.0
    h_eff: float = 5e4
    pitch_mm: float = 2.0
    # buffer
    buffer_kind: str = "finned"  # none | solid | finned
    material: str = "n_eicosane"
    thickness_mm: float = 1.5
    metal_fraction: float = 0.2
    filler: str = "none"
    phi: float = 0.0
    k_model: str = "maxwell_eucken"
    # workload
    workload_kind: str = "square"  # square | trace
    P_idle: float = 100.0
    P_burst: float = 700.0
    period: float = 20.0
    duty: float = 0.5
    trace_path: str | None = None  # nvidia-smi CSV, scaled to P_idle..P_burst
    # run
    cycles: int = 3
    dt: float = 0.0  # 0 = automatic
    n_snapshots: int = 60
    start_steady: bool = True  # start from the steady state at idle power
    compare: bool = True  # also run the periodic-steady-state comparison


def buffer_material(f: Form) -> Material:
    base = LIB[f.material]
    if f.filler != "none" and f.phi > 0:
        return composite(base, LIB[f.filler], f.phi, f.k_model)
    return base


def build_stack(f: Form) -> GPUStack:
    return GPUStack(die_area=f.die_area_mm2 * 1e-6, T_coolant=f.T_coolant, h_eff=f.h_eff,
                    pitch=f.pitch_mm * 1e-3)


def build_buffer(f: Form) -> Buffer:
    if f.buffer_kind == "none":
        return Buffer("none")
    mf = f.metal_fraction if f.buffer_kind == "finned" else 0.0
    return Buffer(f.buffer_kind, f.thickness_mm * 1e-3, buffer_material(f), metal_fraction=mf)


def build_workload(f: Form):
    """Workload callable (W). A trace is scaled so its 5/99 percentiles map to idle/burst."""
    if f.workload_kind == "trace" and f.trace_path:
        return workloads.scale(workloads.load_nvidia_smi(f.trace_path), f.P_idle, f.P_burst)
    return workloads.SquareWave(f.P_idle, f.P_burst, f.period, f.duty)


def run_length(f: Form, wl) -> float:
    return wl.duration if isinstance(wl, workloads.Trace) else f.cycles * f.period


def as_square_wave(wl) -> workloads.SquareWave:
    return wl if isinstance(wl, workloads.SquareWave) else workloads.equivalent_square_wave(wl)


def window_text(f: Form) -> str:
    try:
        buf = build_buffer(f)
        if buf.kind == "none" or not buf.material.is_pcm:
            return "No PCM in the buffer"
        w = design.melting_window(build_stack(f), buf, f.P_idle, f.P_burst)
    except Exception as e:  # invalid form values
        return f"Window unavailable: {e}"
    T_m = buf.material.T_m
    hi = min(w.T_max, w.T_reach)
    ok = w.T_min <= T_m <= hi
    return (f"Usable T_m window: {w.T_min:.1f} to {hi:.1f} C "
            f"(refreeze >= {w.T_min:.1f}, clamp <= {w.T_max:.1f}, reach <= {w.T_reach:.1f}). "
            f"Material T_m = {T_m:.1f} C: {'inside' if ok else 'OUTSIDE'}.")


@dataclass
class CaseRun:
    """One transient run: time series, saved snapshots and the grid for drawing."""
    key: str
    label: str
    t: np.ndarray
    power: np.ndarray
    T_max: np.ndarray
    junction: np.ndarray
    melt_fraction: np.ndarray
    residual: np.ndarray
    snap_t: np.ndarray  # (ns,)
    snap_T: np.ndarray  # (ns, ny, nx)
    snap_fl: np.ndarray
    x_edges: np.ndarray
    y_edges: np.ndarray
    mat_id: np.ndarray
    mat_names: list[str]
    mirrored: bool  # finned cells are a half unit cell; the UI mirrors them for display
    relative_residual: float

    @property
    def peak(self) -> float:
        return float(self.T_max.max())


@dataclass
class RunOutput:
    form: Form
    cases: dict[str, CaseRun] = field(default_factory=dict)
    comparison: dict | None = None
    t_end: float = 0.0
    dt: float = 0.0
    window: str = ""


def _snapshot_times(t_end: float, n: int) -> list[float]:
    return [round(float(x), 9) for x in np.linspace(0.0, t_end, max(n, 2))]


def _run_case(key: str, stack: GPUStack, buffer: Buffer, wl, t_end: float, dt: float, f: Form,
              on_time: Callable[[float], None] | None) -> CaseRun:
    case = GPUCase(stack, buffer)
    if f.start_steady:
        case.set_steady(wl.P_idle if isinstance(wl, workloads.SquareWave) else float(wl.P[0]))

    class _Probe:  # reports progress whenever the solver evaluates the power
        def __call__(self, t):
            if on_time:
                on_time(t)
            return wl(t)

        def breakpoints(self, t0, t1):
            bp = getattr(wl, "breakpoints", None)
            return bp(t0, t1) if bp else []

    res = case.run(_Probe(), t_end, dt, snapshot_times=_snapshot_times(t_end, f.n_snapshots))
    times = sorted(res.snapshots)
    g = case.grid
    return CaseRun(
        key=key, label=buffer.label, t=res.t, power=res.power, T_max=res.T_max,
        junction=res.probes["junction"], melt_fraction=res.melt_fraction, residual=res.residual,
        snap_t=np.array(times),
        snap_T=np.array([res.snapshots[t]["T"] for t in times]),
        snap_fl=np.array([res.snapshots[t]["fl"] for t in times]),
        x_edges=g.x_edges.copy(), y_edges=g.y_edges.copy(), mat_id=np.asarray(g.mat_id).copy(),
        mat_names=[m.name for m in g.materials], mirrored=buffer.kind == "finned",
        relative_residual=res.relative_residual,
    )


def run_simulation(f: Form, progress: Callable[[float, str], None] | None = None) -> RunOutput:
    """Run the current case and the baselines, then the periodic-steady-state comparison.

    progress(fraction in [0, 1], message) is called from the worker thread.
    """
    stack, buffer, wl = build_stack(f), build_buffer(f), build_workload(f)
    t_end = run_length(f, wl)
    wave = as_square_wave(wl)
    dt = f.dt if f.dt > 0 else study.default_dt(wave)
    cases = [("buffer", buffer), ("none", Buffer("none"))]
    if buffer.kind != "none":
        cases += [("cu_volume", copper_equal_volume(buffer)), ("cu_mass", copper_equal_mass(buffer))]
    do_cmp = f.compare and buffer.kind != "none"
    n_steps = len(cases) + (1 if do_cmp else 0)
    out = RunOutput(f, t_end=t_end, dt=dt, window=window_text(f))
    for i, (key, b) in enumerate(cases):
        def on_time(t, i=i, key=key):
            if progress:
                progress((i + min(t / t_end, 1.0)) / n_steps, f"Running {CASE_TITLES[key]}")
        out.cases[key] = _run_case(key, stack, b, wl, t_end, dt, f, on_time)
    if do_cmp:
        if progress:
            progress(len(cases) / n_steps, "Periodic steady-state comparison")
        out.comparison = study.compare_with_copper(stack, buffer, wave)
    if progress:
        progress(1.0, "Done")
    return out


def comparison_rows(out: RunOutput) -> list[dict]:
    """Rows for the Compare table: peak, trough, melt fraction, and dT vs the current case.

    dT = peak(case) - peak(current); positive means the baseline is hotter than the buffer.
    """
    cmp = out.comparison
    rows = []
    if cmp is None:  # no periodic comparison: use the transient runs
        ref = out.cases["buffer"].peak
        for key, c in out.cases.items():
            rows.append({"case": CASE_TITLES[key], "peak": c.peak, "trough": float(c.T_max.min()),
                         "melt_max": float(c.melt_fraction.max()), "dT": c.peak - ref})
        return rows
    ref = cmp["buffer"]["peak"]
    for key in CASE_KEYS:
        r = cmp[key]
        rows.append({"case": CASE_TITLES[key], "peak": r["peak"], "trough": r["trough"],
                     "melt_max": r["melt_max"], "dT": r["peak"] - ref})
    return rows


def write_trace_upload(data: bytes) -> str:
    """Save an uploaded nvidia-smi CSV to a temp file and return its path."""
    p = Path(tempfile.mkdtemp(prefix="pcmsim_trace_")) / "trace.csv"
    p.write_bytes(data)
    return str(p)


def display_field(c: CaseRun, arr: np.ndarray):
    """(x_edges_mm, y_edges_mm, field) for plotting; mirrors a half cell and widens 1D columns."""
    xe, ye = c.x_edges * 1e3, c.y_edges * 1e3
    if c.mirrored and len(xe) > 2:
        xe = np.concatenate([-xe[::-1], xe[1:]])
        arr = np.concatenate([arr[:, ::-1], arr], axis=1)
    elif len(xe) == 2:  # 1D column: show a strip
        w = 0.25 * (ye[-1] - ye[0]) or 1.0
        xe = np.array([-w / 2, w / 2])
    return xe, ye, arr
