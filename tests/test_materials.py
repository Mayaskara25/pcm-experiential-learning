import numpy as np
import pytest

from pcmsim.grid import Grid
from pcmsim.materials import (CellProps, Material, composite, effective_k, load_library, solid)

PCM = Material("pcm", 800, 2000, 2200, 0.3, 0.2, 200e3, 44, 46)


def test_enthalpy_round_trip_and_liquid_fraction():
    props = CellProps([PCM, solid("cu", 8933, 385, 401)], np.array([0, 0, 0, 1, 1]))
    T = np.array([20.0, 45.0, 70.0, 20.0, 70.0])
    H = props.H_from_T(T)
    assert np.allclose(props.T_from_H(H), T)
    fl = props.liquid_fraction(H)
    assert fl[0] == 0 and fl[1] == pytest.approx(0.5) and fl[2] == 1
    assert np.all(fl[3:] == 0)
    # latent + sensible across the melting range
    assert H[2] - H[0] == pytest.approx(800 * (2000 * 24 + 2100 * 2 + 200e3 + 2200 * 24))


def test_conductivity_models_are_ordered():
    km, kf = 0.2, 150.0
    for phi in (0.05, 0.2, 0.4):
        ks = [effective_k(km, kf, phi, m) for m in ("series", "maxwell_eucken", "hs_upper", "parallel")]
        assert np.all(np.diff(ks) > 0)
    assert effective_k(km, kf, 0.2, "maxwell_eucken", knockdown=0.0) == km


def test_composite_latent_heat_is_mass_based():
    cu = solid("cu", 8933, 385, 401)
    c = composite(PCM, cu, 0.1)
    w = 0.1 * 8933 / (0.9 * 800 + 0.1 * 8933)
    assert c.L == pytest.approx(200e3 * (1 - w))
    assert c.rho == pytest.approx(0.9 * 800 + 0.1 * 8933)


def test_library_loads_and_marks_status():
    lib = load_library()
    assert lib["copper"].k_s == 401
    assert all(m.status for m in lib.values())
    shifted = lib["paraffin_70"].with_melting_point(55)
    assert shifted.T_m == pytest.approx(55)


def test_grid_paint_and_locate():
    g = Grid(np.linspace(0, 1, 5), np.linspace(0, 1, 3), depth=1.0, materials=[PCM])
    g.paint(solid("cu", 8933, 385, 401), x0=0, x1=0.3)
    assert g.mat_id[:, 0].tolist() == [1, 1] and g.mat_id[:, 2].tolist() == [0, 0]
    assert g.locate(0.9, 0.1) == (0, 3)
