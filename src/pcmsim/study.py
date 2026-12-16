"""Run cases to periodic steady state and compare against copper baselines (gap N1)."""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from . import metrics
from .cases import Buffer, GPUCase, GPUStack, copper_equal_mass, copper_equal_volume
from .workloads import SquareWave


@dataclass
class PeriodicResult:
    label: str
    peak: float  # periodic-steady-state junction peak, deg C
    trough: float
    cycles: int  # cycles run
    converged: bool
    drift: float  # first-cycle peak minus steady peak (K, negative = peaks rise over cycles)
    melt_max: float  # max PCM melt fraction in the last cycle
    melt_min: float
    time_above: float  # s per cycle above T_crit in the last cycle
    swing: float  # peak - trough in the last cycle (K)

    def as_dict(self):
        return asdict(self)


def default_dt(wave: SquareWave, steps_per_phase: int = 40) -> float:
    t_off = wave.period - wave.t_on
    shortest = min(wave.t_on, t_off) if t_off > 0 else wave.t_on
    return float(np.clip(shortest / steps_per_phase, 1e-3, 2.0))


def run_periodic(stack: GPUStack, buffer: Buffer, wave: SquareWave, T_crit: float = 85.0,
                 tol: float = 0.05, max_cycles: int = 300, dt: float | None = None,
                 batch: int = 5) -> PeriodicResult:
    """Start from the steady state at the mean power, then cycle until peaks settle.

    Starting at the mean-power steady state puts the PCM close to its final
    state, so far fewer cycles are needed than starting cold.
    """
    case = GPUCase(stack, buffer)
    case.set_steady(wave.mean)
    dt = dt or default_dt(wave)
    peaks: list[float] = []
    converged = False
    last = None
    while len(peaks) < max_cycles:
        res = case.run(wave, batch * wave.period, dt)
        t0 = res.t[0]
        p = metrics.cycle_peaks(res.t, res.T_max, wave.period, t_start=t0)
        peaks.extend(p.tolist())
        last = res
        if len(peaks) >= 2 and abs(peaks[-1] - peaks[-2]) < tol:
            converged = True
            break
    # last full cycle of the last batch
    t_last0 = last.t[-1] - wave.period
    sel = last.t >= t_last0 - 1e-9
    T_cyc, fl_cyc = last.T_max[sel], last.melt_fraction[sel]
    return PeriodicResult(
        label=buffer.label, peak=float(peaks[-1]), trough=float(T_cyc.min()),
        cycles=len(peaks), converged=converged, drift=float(peaks[0] - peaks[-1]),
        melt_max=float(fl_cyc.max()), melt_min=float(fl_cyc.min()),
        time_above=metrics.time_above(last.t[sel], T_cyc, T_crit),
        swing=float(T_cyc.max() - T_cyc.min()),
    )


def compare_with_copper(stack: GPUStack, buffer: Buffer, wave: SquareWave, **kw) -> dict:
    """Periodic-steady-state peaks for the buffer, equal-volume Cu, equal-mass Cu and no buffer.

    dT_* = peak(buffer) - peak(baseline); negative means the buffer wins.
    """
    runs = {
        "buffer": run_periodic(stack, buffer, wave, **kw),
        "cu_volume": run_periodic(stack, copper_equal_volume(buffer), wave, **kw),
        "cu_mass": run_periodic(stack, copper_equal_mass(buffer), wave, **kw),
        "none": run_periodic(stack, Buffer("none"), wave, **kw),
    }
    out = {name: r.as_dict() for name, r in runs.items()}
    for base in ("cu_volume", "cu_mass", "none"):
        out[f"dT_{base}"] = runs["buffer"].peak - runs[base].peak
    return out
