"""Laptop GPU model (pcmsim.laptop): steady state against the series-resistance answer."""
import numpy as np

from pcmsim.laptop import DIE_AREA, LaptopParams, SinkPCM, simulate
from pcmsim.materials import load_library


def test_constant_power_reaches_series_resistance_steady_state():
    p = LaptopParams(h_eff=2e4, C_s=20.0, R_s=1.0, T_amb=30.0, T_s0=30.0)
    P = 40.0
    t = np.linspace(0, 400, 401)
    tj, ts = simulate(p, t, np.full_like(t, P), dt=0.5)
    lib = load_library()
    # die cell centre is half a die cell (0.75 mm / 4 / 2) above the heated face, so count the rest of the die
    r_die = (0.75e-3 * (1 - 1 / 8)) / lib["silicon"].k_s
    r_stack = r_die + 50e-6 / lib["tim_grease"].k_s + 1e-3 / lib["copper"].k_s + 1 / p.h_eff
    assert abs(ts[-1] - (30.0 + P * p.R_s)) < 0.05
    assert abs((tj[-1] - ts[-1]) - P * r_stack / DIE_AREA) < 0.05


def test_sink_pcm_holds_sink_near_melting_point():
    p = LaptopParams(h_eff=2e4, C_s=20.0, R_s=1.0, T_amb=30.0, T_s0=30.0)
    t = np.linspace(0, 300, 301)
    P = np.full_like(t, 40.0)
    pcm = SinkPCM(load_library()["paraffin_35"].with_melting_point(50.0), mass=0.05, UA=5.0)
    _, ts0 = simulate(p, t, P, dt=0.5)
    _, ts1 = simulate(p, t, P, pcm=pcm, dt=0.5)
    assert ts0[-1] > 65  # bare sink heads to 70 C
    assert ts1[-1] < ts0[-1] - 5  # 10 kJ of latent heat still melting at 300 s
