"""1D two-phase Stefan problem against the Neumann similarity solution."""
import numpy as np
from scipy.optimize import brentq
from scipy.special import erf, erfc

from pcmsim.grid import Layer, stack_grid
from pcmsim.materials import Material
from pcmsim.solver import Boundary, Model, run

T_M = 36.4
PCM = Material("stefan_pcm", rho=800.0, cp_s=1920.0, cp_l=2460.0, k_s=0.42, k_l=0.15,
               L=247e3, T_s=T_M - 0.05, T_l=T_M + 0.05)
T_WALL, T_INIT = T_M + 10.0, T_M - 5.0


def neumann_lambda(m, T_w, T_i, T_m):
    a_l = m.k_l / (m.rho * m.cp_l)
    a_s = m.k_s / (m.rho * m.cp_s)
    st_l = m.cp_l * (T_w - T_m) / m.L
    st_s = m.cp_s * (T_m - T_i) / m.L
    nu = np.sqrt(a_l / a_s)

    def f(lam):
        return (st_l / (np.exp(lam**2) * erf(lam))
                - st_s / (nu * np.exp(nu**2 * lam**2) * erfc(nu * lam))
                - lam * np.sqrt(np.pi))

    return brentq(f, 1e-6, 5.0), a_l


def melt_front(y, fl):
    """Position where the liquid fraction crosses 0.5 (fl decreases with y)."""
    k = np.argmax(fl < 0.5)
    return np.interp(0.5, [fl[k], fl[k - 1]], [y[k], y[k - 1]])


def test_front_position_and_liquid_profile():
    t_end = 3600.0
    grid = stack_grid(width=0.01, nx=1, layers=[Layer(PCM, 0.12, 400)], depth=0.01)
    model = Model(grid, [Boundary("bottom", "dirichlet", T=T_WALL)], [], T0=T_INIT)
    run(model, t_end, dt=1.0)

    lam, a_l = neumann_lambda(PCM, T_WALL, T_INIT, T_M)
    s_exact = 2 * lam * np.sqrt(a_l * t_end)
    s_num = melt_front(grid.yc, model.liquid_fraction())
    assert abs(s_num - s_exact) / s_exact < 0.02, (s_num, s_exact)

    y = grid.yc
    liquid = y < 0.8 * s_exact
    T_exact = T_WALL - (T_WALL - T_M) * erf(y[liquid] / (2 * np.sqrt(a_l * t_end))) / erf(lam)
    assert np.max(np.abs(model.T[liquid] - T_exact)) < 0.15
