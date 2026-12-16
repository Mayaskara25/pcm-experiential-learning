"""Heat-load profiles P(t) in watts.

Every workload is callable (P = w(t)) and lists its jumps through
breakpoints(t0, t1), so the solver never steps across a power change.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class Constant:
    P: float

    def __call__(self, t: float) -> float:
        return self.P

    def breakpoints(self, t0, t1):
        return []


@dataclass
class Step:
    P0: float
    P1: float
    t_on: float = 0.0

    def __call__(self, t):
        return self.P1 if t >= self.t_on else self.P0

    def breakpoints(self, t0, t1):
        return [self.t_on] if t0 < self.t_on < t1 else []


@dataclass
class SquareWave:
    """Bursts of P_burst for duty*period, then P_idle, starting at t_start."""
    P_idle: float
    P_burst: float
    period: float
    duty: float
    t_start: float = 0.0

    def __post_init__(self):
        if not 0.0 < self.duty <= 1.0:
            raise ValueError("duty must be in (0, 1]")

    @property
    def t_on(self) -> float:
        return self.duty * self.period

    @property
    def mean(self) -> float:
        return self.P_idle + self.duty * (self.P_burst - self.P_idle)

    def __call__(self, t):
        if t < self.t_start:
            return self.P_idle
        return self.P_burst if (t - self.t_start) % self.period < self.t_on else self.P_idle

    def breakpoints(self, t0, t1):
        if t1 <= self.t_start:
            return []
        k0 = max(int(np.floor((t0 - self.t_start) / self.period)), 0)
        k1 = int(np.ceil((t1 - self.t_start) / self.period))
        starts = self.t_start + self.period * np.arange(k0, k1 + 1)
        marks = np.sort(np.concatenate([starts, starts + self.t_on]))
        return [float(m) for m in marks if t0 < m < t1]

    def burst_ends(self, t_end: float) -> np.ndarray:
        n = int(np.ceil((t_end - self.t_start) / self.period))
        ends = self.t_start + self.period * np.arange(n) + self.t_on
        return ends[ends <= t_end]


@dataclass
class Nested:
    """Job-scale bursts whose ON phase is itself an iteration-scale square wave.

    Models AI training: compute/communication swings (inner) inside
    training jobs separated by idle gaps (outer).
    """
    outer: SquareWave
    inner: SquareWave

    def __call__(self, t):
        if self.outer(t) == self.outer.P_burst and t >= self.outer.t_start:
            return self.inner(t)
        return self.outer.P_idle

    def breakpoints(self, t0, t1):
        return sorted(set(self.outer.breakpoints(t0, t1)) | set(self.inner.breakpoints(t0, t1)))


@dataclass
class Trace:
    """Zero-order-hold power trace (P[i] holds on [t[i], t[i+1]))."""
    t: np.ndarray
    P: np.ndarray

    def __post_init__(self):
        self.t = np.asarray(self.t, float)
        self.P = np.asarray(self.P, float)

    def __call__(self, t):
        i = np.searchsorted(self.t, t, side="right") - 1
        return float(self.P[np.clip(i, 0, len(self.P) - 1)])

    def breakpoints(self, t0, t1):
        lo, hi = np.searchsorted(self.t, [t0, t1], side="right")
        return [float(x) for x in self.t[lo:hi] if t0 < x < t1]

    @property
    def duration(self) -> float:
        return float(self.t[-1] - self.t[0])


# --- trace handling --------------------------------------------------------------

def load_nvidia_smi(path: str | Path) -> Trace:
    """Read a CSV from `nvidia-smi --query-gpu=timestamp,power.draw,... --format=csv,nounits`."""
    from datetime import datetime

    times, power = [], []
    with open(path, newline="") as f:
        reader = csv.reader(f)
        header = [h.strip().lower() for h in next(reader)]
        it = next(i for i, h in enumerate(header) if h.startswith("timestamp"))
        ip = next(i for i, h in enumerate(header) if h.startswith("power.draw"))
        for row in reader:
            if len(row) <= max(it, ip):
                continue
            try:
                stamp = datetime.strptime(row[it].strip(), "%Y/%m/%d %H:%M:%S.%f")
                power.append(float(row[ip]))
            except ValueError:
                continue  # "[N/A]" samples or malformed lines
            times.append(stamp.timestamp())
    t = np.array(times)
    return Trace(t - t[0], np.array(power))


def resample(trace: Trace, dt: float) -> Trace:
    """Block-average a trace onto a uniform grid of step dt (keeps energy)."""
    edges = np.arange(trace.t[0], trace.t[-1] + dt, dt)
    fine = np.linspace(trace.t[0], trace.t[-1], max(20 * len(edges), len(trace.t) * 4))
    vals = np.array([trace(x) for x in fine])
    which = np.clip(np.searchsorted(edges, fine, side="right") - 1, 0, len(edges) - 2)
    sums = np.bincount(which, vals, len(edges) - 1)
    counts = np.maximum(np.bincount(which, minlength=len(edges) - 1), 1)
    return Trace(edges[:-1] - edges[0], sums / counts)


def scale(trace: Trace, P_idle: float, P_peak: float, lo_pct: float = 5, hi_pct: float = 99) -> Trace:
    """Map the trace's lo/hi percentiles onto P_idle/P_peak, keeping its shape."""
    lo, hi = np.percentile(trace.P, [lo_pct, hi_pct])
    P = P_idle + (trace.P - lo) * (P_peak - P_idle) / max(hi - lo, 1e-12)
    return Trace(trace.t.copy(), np.clip(P, 0.0, None))


def time_scale(trace: Trace, factor: float) -> Trace:
    return Trace(trace.t * factor, trace.P.copy())


def equivalent_square_wave(trace: Trace, dt: float | None = None) -> SquareWave:
    """Two-level square wave with the trace's mean, burst level and dominant period.

    Levels: mean of samples above / below the midpoint of the 5-95 percentile
    range. Duty: chosen so the mean power matches. Period: the strongest
    non-zero peak of the power spectrum.
    """
    tr = resample(trace, dt or float(np.median(np.diff(trace.t))))
    P = tr.P
    lo, hi = np.percentile(P, [5, 95])
    mid = 0.5 * (lo + hi)
    P_burst = P[P >= mid].mean() if np.any(P >= mid) else hi
    P_idle = P[P < mid].mean() if np.any(P < mid) else lo
    duty = float(np.clip((P.mean() - P_idle) / max(P_burst - P_idle, 1e-12), 1e-3, 1.0))
    step = tr.t[1] - tr.t[0]
    spec = np.abs(np.fft.rfft(P - P.mean()))
    freqs = np.fft.rfftfreq(len(P), step)
    k = 1 + int(np.argmax(spec[1:])) if len(spec) > 1 else 0
    period = 1.0 / freqs[k] if k > 0 else tr.duration
    return SquareWave(P_idle, P_burst, period, duty)
