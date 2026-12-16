"""Energy-balance residual during repeated melting and freezing in 2D."""
import numpy as np

from pcmsim.grid import Layer, stack_grid
from pcmsim.materials import Material, solid
from pcmsim.solver import Boundary, HeatSource, Model, run

CU = solid("cu", 8933, 385, 401)
PCM = Material("pcm", rho=800, cp_s=2000, cp_l=2200, k_s=0.3, k_l=0.2, L=200e3, T_s=44, T_l=46)
PERIOD, DUTY = 20.0, 0.5


def square(t):
    return 2.0 if (t % PERIOD) < DUTY * PERIOD else 0.0


def breakpoints(t0, t1):
    starts = np.arange(np.floor(t0 / PERIOD) * PERIOD, t1 + PERIOD, PERIOD)
    marks = np.concatenate([starts, starts + DUTY * PERIOD])
    return [m for m in marks if t0 < m < t1]


def test_residual_small_with_phase_change():
    grid = stack_grid(0.01, 10, [Layer(CU, 1e-3, 4), Layer(PCM, 3e-3, 12), Layer(CU, 1e-3, 4)], 0.01)
    grid.paint(CU, x0=0.0, x1=0.002, y0=1e-3, y1=4e-3)  # copper fin through the PCM
    model = Model(grid, [Boundary("top", "robin", h=2000, T=40)],
                  [HeatSource(square, "bottom", span=(0.0, 0.006))], T0=40)
    res = run(model, t_end=200.0, dt=0.5, breakpoints=breakpoints)

    assert res.melt_fraction.max() > 0.05, "test should exercise melting"
    assert res.melt_fraction[-1] < res.melt_fraction.max(), "and freezing"
    assert res.relative_residual < 1e-6
    assert res.iterations.max() < model.max_iter
