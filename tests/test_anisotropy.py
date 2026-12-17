"""Direction-dependent conductivity: solver faces, boundaries and the aligned-fibre helper."""
from dataclasses import replace

import numpy as np
import pytest

from pcmsim.grid import Grid
from pcmsim.materials import (Material, aligned_fibre_composite, composite,
                              load_library, solid)
from pcmsim.solver import Boundary, HeatSource, Model, run

BASE = solid("blk", 2000, 1000, 10.0)
W, HT, DEPTH, T_C = 0.02, 0.01, 0.01, 30.0


def _block(kx_factor, nx=20, ny=10, **kw):
    mat = replace(BASE, kx_factor=kx_factor)
    g = Grid(np.linspace(0, W, nx + 1), np.linspace(0, HT, ny + 1), DEPTH, [mat])
    return Model(g, kw["boundaries"], kw["sources"], T0=T_C)


def _steady(model, t_end=2000.0, dt=100.0):
    run(model, t_end=t_end, dt=dt)
    return model


def test_isotropic_default_is_unchanged():
    assert Material("m", 1, 1, 1, 1, 1).kx_factor == 1.0
    assert BASE.kx_factor == 1.0
    grid = Grid(np.linspace(0, W, 6), np.linspace(0, HT, 5), DEPTH, [BASE])
    m = Model(grid, [Boundary("top", "robin", h=500, T=T_C), Boundary("left", "dirichlet", T=T_C)],
              [HeatSource(lambda t: 5.0, "bottom")], T0=T_C)
    kx, ky = m.props.conductivity_xy(np.linspace(0, 1, m.grid.n))
    assert np.array_equal(kx, ky)
    g_iso, gb_iso = m._conductances(ky)
    g_xy, gb_xy = m._conductances(ky, kx)
    assert np.array_equal(g_iso, g_xy) and np.array_equal(gb_iso, gb_xy)


def test_library_loads_with_and_without_factor_column(tmp_path):
    lib = load_library()
    assert all(m.kx_factor == 1.0 for m in lib.values())
    assert lib["pitch_carbon_fibre"].status == "placeholder"
    src = (tmp_path / "p.csv")
    src.write_text("name,kind,rho,cp_s,cp_l,k_s,k_l,L,T_s,T_l,T_supercool,status,source,kx_factor\n"
                   "a,solid,1,1,1,2,2,0,0,0,0,x,y,4\n")
    assert load_library(src)["a"].kx_factor == 4.0


def _spreading(kxf):
    hs = (0.45 * W, 0.55 * W)
    P = 2.0
    m = _block(kxf, boundaries=[Boundary("top", "robin", h=2000, T=T_C)],
               sources=[HeatSource(lambda t: P, "bottom", span=hs)])
    _steady(m)
    f = m.field()
    return m, f[0, f.shape[1] // 2], f[0, 0], P


def test_lateral_spreading_grows_with_kx_and_conserves_heat():
    results = [_spreading(k) for k in (0.25, 1.0, 4.0)]
    centre = [r[1] for r in results]
    edge = [r[2] for r in results]
    assert centre[0] > centre[1] > centre[2]
    assert edge[0] < edge[1] < edge[2]
    for m, _, _, P in results:
        assert abs(m.boundary_heat_out() - P) / P < 1e-6


def test_lateral_1d_depends_only_on_kx():
    # heat in on the left, Dirichlet on the right: R = L/(kx A) + half-cell of the face
    def run_case(kxf, ky_scale):
        mat = replace(BASE, k_s=BASE.k_s * ky_scale, k_l=BASE.k_s * ky_scale, kx_factor=kxf / ky_scale)
        nx, P = 40, 3.0
        g = Grid(np.linspace(0, W, nx + 1), np.array([0.0, HT]), DEPTH, [mat])
        m = Model(g, [Boundary("right", "dirichlet", T=T_C)],
                  [HeatSource(lambda t: P, "left")], T0=T_C)
        _steady(m)
        return m, P
    m, P = run_case(1.0, 1.0)
    kx = BASE.k_s
    A = HT * DEPTH
    dx = W / 40
    # cell centres span W - dx; the Dirichlet face adds dx/2
    T_left_analytic = T_C + P * ((W - dx) + dx / 2) / (kx * A)
    assert abs(m.T[0] - T_left_analytic) < 1e-6
    # varying ky at fixed kx changes nothing; varying kx scales the rise
    m2, _ = run_case(1.0, 5.0)
    assert np.allclose(m2.T, m.T, atol=1e-8)
    m3, _ = run_case(3.0, 1.0)
    assert (m3.T[0] - T_C) == pytest.approx((m.T[0] - T_C) / 3.0, rel=1e-8)


def test_vertical_1d_depends_only_on_ky():
    def run_case(kxf):
        mat = replace(BASE, kx_factor=kxf)
        ny, P = 20, 3.0
        g = Grid(np.linspace(0, W, 5), np.linspace(0, HT, ny + 1), DEPTH, [mat])
        m = Model(g, [Boundary("top", "robin", h=1000, T=T_C)],
                  [HeatSource(lambda t: P, "bottom")], T0=T_C)
        _steady(m)
        return m, P
    m, P = run_case(1.0)
    A = W * DEPTH
    dy = HT / 20
    ky = BASE.k_s
    T_bot = T_C + P / (1000 * A) + P * ((HT - dy) + dy / 2) / (ky * A)
    assert abs(m.T[0] - T_bot) < 1e-6
    m2, _ = run_case(7.0)
    assert np.allclose(m2.T, m.T, atol=1e-8)


def test_aligned_fibre_composite():
    pcm = Material("pcm", 800, 2000, 2200, 0.2, 0.15, L=2e5, T_s=40, T_l=42)
    fibre = Material("cf", 2200, 700, 700, 500, 500)
    phi = 0.2
    cy = aligned_fibre_composite(pcm, fibre, phi, axis="y", k_fibre_axial=500, k_fibre_transverse=10)
    ky = (1 - phi) * 0.2 + phi * 500
    assert cy.k_s == pytest.approx(ky)
    assert cy.k_l == pytest.approx((1 - phi) * 0.15 + phi * 500)
    kt = cy.kx_factor * cy.k_s
    assert kt < cy.k_s and kt > pcm.k_s
    cx = aligned_fibre_composite(pcm, fibre, phi, axis="x", k_fibre_axial=500, k_fibre_transverse=10)
    assert cx.kx_factor * cx.k_s == pytest.approx(ky)
    assert cx.k_s == pytest.approx(kt)
    ref = composite(pcm, fibre, phi)
    w = phi * fibre.rho / ref.rho
    assert cy.L == pytest.approx(pcm.L * (1 - w))
    assert cy.rho == pytest.approx(ref.rho) and cy.cp_s == pytest.approx(ref.cp_s)
    with pytest.raises(ValueError):
        aligned_fibre_composite(pcm, fibre, phi, axis="z")
