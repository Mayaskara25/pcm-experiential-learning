"""Benchmark cases from the literature, set up exactly as published.

singh2021: Singh, Rangarajan, Choobineh, Sammakia, IEEE TCPMT 11(11) 2021,
doi:10.1109/TCPMT.2021.3108054. 1D effective medium of n-eicosane + copper
(parallel k model) under intermittent pulses. See data/benchmarks/singh2021/README.md.
"""
import numpy as np

from .grid import Layer, stack_grid
from .materials import Material, composite, solid
from .solver import Boundary, HeatSource, Model

EICOSANE = Material("n-eicosane (Singh 2021)", rho=769, cp_s=2460, cp_l=2460, k_s=0.15, k_l=0.15,
                    L=247.3e3, T_s=36.5, T_l=37.5)
COPPER = solid("copper (Singh 2021)", 8960, 350, 387.6)
WIDTH, AREA, H_TOP, T_INIT, T_INF = 25e-3, 25e-3 * 25e-3, 10.0, 27.0, 27.0
ENERGY = {2.5: 125.0, 5.0: 250.0, 10.0: 500.0}  # J per pulse, Table III
T_OFF = {2.5: 2000.0, 5.0: 4000.0, 10.0: 8000.0}  # s, Table IV


def singh2021_medium(phi_pcm: float) -> Material:
    if phi_pcm == 0.0:
        return COPPER
    return composite(EICOSANE, COPPER, 1.0 - phi_pcm, k_model="parallel")


def singh2021_peaks(height_mm, phi_pcm, t_on, off_fraction=1.0, cycles=10, cell=0.025e-3):
    h = height_mm * 1e-3
    grid = stack_grid(WIDTH, 1, [Layer(singh2021_medium(phi_pcm), h, int(round(h / cell)))], depth=WIDTH)
    power = ENERGY[height_mm] / t_on
    state = {"P": 0.0}
    model = Model(grid, [Boundary("top", "robin", h=H_TOP, T=T_INF)],
                  [HeatSource(lambda t: state["P"], "bottom")], T0=T_INIT)
    k0 = grid.props().k_s[0]
    half = cell / 2
    t_off = off_fraction * T_OFF[height_mm]
    peaks = []
    for _ in range(cycles):
        state["P"] = power
        peak = -np.inf
        for _ in range(200):
            model.step(t_on / 200)
            # base (heated face) temperature from the bottom cell centre
            peak = max(peak, model.T[0] + power / AREA * half / k0)
        state["P"] = 0.0
        for dt in np.full(400, t_off / 400):
            model.step(dt)
        peaks.append(peak)
    return peaks
