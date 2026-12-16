"""Post-processing: peaks, periodic steady state, recovery, rainflow, dimensionless groups."""
from __future__ import annotations

import numpy as np


def cycle_peaks(t: np.ndarray, y: np.ndarray, period: float, t_start: float = 0.0) -> np.ndarray:
    """Maximum of y within each complete period."""
    n = int(np.floor((t[-1] - t_start) / period + 1e-9))
    peaks = []
    for c in range(n):
        sel = (t >= t_start + c * period - 1e-9) & (t <= t_start + (c + 1) * period + 1e-9)
        peaks.append(y[sel].max())
    return np.array(peaks)


def periodic_steady_state(peaks: np.ndarray, tol: float = 0.1) -> int | None:
    """Index of the first cycle whose peak differs from the previous one by less than tol (K)."""
    d = np.abs(np.diff(peaks))
    hit = np.nonzero(d < tol)[0]
    return int(hit[0] + 1) if len(hit) else None


def time_above(t: np.ndarray, y: np.ndarray, threshold: float) -> float:
    """Total time with y above threshold (trapezoid on the indicator, linear crossings)."""
    total = 0.0
    for a, b, ya, yb in zip(t[:-1], t[1:], y[:-1], y[1:]):
        if ya > threshold and yb > threshold:
            total += b - a
        elif (ya > threshold) != (yb > threshold):
            frac = (threshold - ya) / (yb - ya)
            total += (b - a) * ((1 - frac) if yb > threshold else frac)
    return total


def recovery_times(t: np.ndarray, melt_fraction: np.ndarray, burst_ends: np.ndarray,
                   threshold: float = 0.05) -> np.ndarray:
    """Time after each burst end until melt fraction falls to threshold (nan if it never does
    before the next burst end)."""
    out = []
    ends = list(burst_ends) + [np.inf]
    for e, nxt in zip(ends[:-1], ends[1:]):
        sel = (t >= e) & (t < nxt)
        below = np.nonzero(melt_fraction[sel] <= threshold)[0]
        out.append(t[sel][below[0]] - e if len(below) else np.nan)
    return np.array(out)


def _reversals(y: np.ndarray) -> np.ndarray:
    y = np.asarray(y, float)
    d = np.diff(y)
    keep = np.nonzero(d)[0]
    if len(keep) == 0:
        return y[:1]
    y = np.concatenate([y[keep], y[-1:]])
    d = np.diff(y)
    turn = np.nonzero(d[:-1] * d[1:] < 0)[0] + 1
    return y[np.concatenate([[0], turn, [len(y) - 1]])]


def rainflow(y: np.ndarray) -> list[tuple[float, float, float]]:
    """Rainflow cycle count (ASTM E1049 three-point method).

    Returns (range, mean, count) with count 1.0 for full and 0.5 for half cycles.
    """
    stack: list[float] = []
    cycles = []
    for x in _reversals(y):
        stack.append(x)
        while len(stack) >= 3:
            X = abs(stack[-1] - stack[-2])
            Y = abs(stack[-2] - stack[-3])
            if X < Y:
                break
            if len(stack) == 3:
                cycles.append((Y, 0.5 * (stack[-2] + stack[-3]), 0.5))
                stack.pop(0)
            else:
                cycles.append((Y, 0.5 * (stack[-2] + stack[-3]), 1.0))
                last = stack.pop()
                stack.pop()
                stack.pop()
                stack.append(last)
    for a, b in zip(stack[:-1], stack[1:]):
        cycles.append((abs(b - a), 0.5 * (a + b), 0.5))
    return cycles


def cycles_above(y: np.ndarray, min_range: float) -> float:
    """Number of temperature cycles with range >= min_range (half cycles count 0.5)."""
    return float(sum(c for r, _, c in rainflow(y) if r >= min_range))


def dimensionless(k: float, rho: float, cp: float, L: float, thickness: float, h: float,
                  t_on: float, duty: float, dT_melt: float, pulse_energy_per_area: float) -> dict:
    """Groups for the regime map (lengths in m, energies per unit heated area)."""
    alpha = k / (rho * cp)
    return {
        "Fo_on": alpha * t_on / thickness**2,
        "duty": duty,
        "Ste": cp * dT_melt / L if L > 0 else np.inf,
        "Bi": h * thickness / k,
        "energy_ratio": pulse_energy_per_area / (rho * L * thickness) if L > 0 else np.inf,
    }
