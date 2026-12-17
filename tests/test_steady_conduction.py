"""Steady conduction through a layered stack against the series-resistance solution."""
import numpy as np

from pcmsim.grid import Layer, stack_grid
from pcmsim.materials import solid
from pcmsim.solver import Boundary, HeatSource, Model, run

SI = solid("si", 2330, 712, 148)
TIM = solid("tim", 2500, 1000, 5)
CU = solid("cu", 8933, 385, 401)
LAYERS = [Layer(SI, 0.8e-3, 8), Layer(TIM, 50e-6, 2), Layer(CU, 3e-3, 12)]
W, DEPTH, P, H, T_COOL = 0.02, 0.02, 300.0, 2e4, 35.0


def analytic_base_temperature():
    area = W * DEPTH
    r = sum(layer.thickness / layer.material.k_s for layer in LAYERS) / area + 1 / (H * area)
    return T_COOL + P * r


def _steady(nx):
    grid = stack_grid(W, nx, LAYERS, DEPTH)
    model = Model(grid, [Boundary("top", "robin", h=H, T=T_COOL)],
                  [HeatSource(lambda t: P, "bottom")], T0=T_COOL)
    run(model, t_end=200.0, dt=20.0)
    return model


def test_1d_stack_matches_series_resistance():
    model = _steady(nx=1)
    # the bottom cell centre sits half a cell above the heated face
    half_cell = LAYERS[0].thickness / LAYERS[0].cells / 2
    T_face = model.T[0] + P * half_cell / (SI.k_s * W * DEPTH)
    assert abs(T_face - analytic_base_temperature()) < 1e-3


def test_uniform_heating_in_2d_stays_one_dimensional():
    model = _steady(nx=6)
    assert np.ptp(model.field(), axis=1).max() < 1e-9
    assert abs(model.boundary_heat_out() - P) / P < 1e-6


def test_contact_resistance_adds_in_series():
    rc = 2e-5  # K m^2/W at both TIM faces (si-tim and tim-cu)
    grid = stack_grid(W, 1, LAYERS, DEPTH)
    model = Model(grid, [Boundary("top", "robin", h=H, T=T_COOL)], [HeatSource(lambda t: P, "bottom")],
                  T0=T_COOL, contact={("si", "tim"): rc, ("cu", "tim"): rc})
    run(model, t_end=200.0, dt=20.0)
    half_cell = LAYERS[0].thickness / LAYERS[0].cells / 2
    T_face = model.T[0] + P * half_cell / (SI.k_s * W * DEPTH)
    assert abs(T_face - (analytic_base_temperature() + P * 2 * rc / (W * DEPTH))) < 1e-3
