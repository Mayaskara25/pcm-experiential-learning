import numpy as np
import pytest

from pcmsim import metrics
from pcmsim.workloads import Nested, SquareWave, Step, Trace, equivalent_square_wave, resample, scale


def test_square_wave_levels_and_breakpoints():
    w = SquareWave(10, 100, period=4.0, duty=0.25, t_start=1.0)
    assert w(0.5) == 10 and w(1.5) == 100 and w(2.5) == 10 and w(5.2) == 100
    assert w.breakpoints(0.0, 6.0) == [1.0, 2.0, 5.0, 6.0][:3]
    assert w.mean == pytest.approx(32.5)
    assert np.allclose(w.burst_ends(10.0), [2.0, 6.0, 10.0])


def test_nested_and_step():
    w = Nested(SquareWave(0, 1, 100, 0.5), SquareWave(50, 300, 2, 0.5))
    assert w(0.5) == 300 and w(1.5) == 50 and w(60) == 0
    assert 1.0 in w.breakpoints(0.0, 3.0) and 2.0 in w.breakpoints(0.0, 3.0)
    assert Step(0, 5, 2.0).breakpoints(0, 3) == [2.0]


def test_trace_resample_keeps_mean_and_scale_maps_percentiles():
    t = np.arange(0, 100, 0.2)
    tr = Trace(t, 40 + 30 * (np.sin(2 * np.pi * t / 10) > 0))
    r = resample(tr, 1.0)
    assert r.P.mean() == pytest.approx(tr.P.mean(), rel=0.02)
    s = scale(tr, 300, 700)
    assert np.percentile(s.P, 5) == pytest.approx(300) and np.percentile(s.P, 99) == pytest.approx(700)


def test_equivalent_square_wave_recovers_synthetic_wave():
    w = SquareWave(100, 600, period=8.0, duty=0.25)
    t = np.arange(0, 400, 0.5)
    eq = equivalent_square_wave(Trace(t, [w(x) for x in t]))
    assert eq.period == pytest.approx(8.0, rel=0.05)
    assert eq.duty == pytest.approx(0.25, abs=0.02)
    assert eq.P_burst == pytest.approx(600) and eq.P_idle == pytest.approx(100)


def test_rainflow_astm_example():
    # ASTM E1049-85 example: -2 1 -3 5 -1 3 -4 4 -2
    cyc = metrics.rainflow([-2, 1, -3, 5, -1, 3, -4, 4, -2])
    by_range = {}
    for r, _, c in cyc:
        by_range[r] = by_range.get(r, 0) + c
    assert by_range == {3: 0.5, 4: 1.5, 6: 0.5, 8: 1.0, 9: 0.5}
    assert metrics.cycles_above([-2, 1, -3, 5, -1, 3, -4, 4, -2], 6) == 2.0


def test_peaks_steady_state_time_above_recovery():
    t = np.linspace(0, 10, 1001)
    y = 50 + 10 * np.sin(2 * np.pi * t) + 5 * np.exp(-t)
    peaks = metrics.cycle_peaks(t, y, 1.0)
    assert len(peaks) == 10
    assert metrics.periodic_steady_state(peaks, tol=0.1) is not None
    assert metrics.time_above(np.array([0, 1, 2]), np.array([0, 2, 0]), 1.0) == pytest.approx(1.0)
    fl = np.clip(1 - (t % 2), 0, 1)
    rec = metrics.recovery_times(t, fl, np.array([0.0, 2.0]), threshold=0.05)
    assert rec == pytest.approx([0.95, 0.95], abs=0.02)
