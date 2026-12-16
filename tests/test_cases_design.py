import numpy as np
import pytest

from pcmsim.cases import Buffer, GPUCase, GPUStack, copper_equal_mass, copper_equal_volume
from pcmsim.design import melting_window
from pcmsim.materials import load_library
from pcmsim.study import run_periodic
from pcmsim.workloads import SquareWave

LIB = load_library()


def test_steady_junction_matches_series_resistance_without_buffer():
    st = GPUStack()
    case = GPUCase(st, Buffer("none"))
    case.set_steady(500.0)
    q = 500.0 / st.die_area
    r = st.t_die / 148 + st.t_tim / st.tim.k_s + st.t_lid / 401 + 1 / st.h_eff
    half_cell = st.t_die / st.cells_die / 2
    T_face = case.model.T[0] + q * half_cell / 148
    assert T_face == pytest.approx(st.T_coolant + q * r, abs=1e-3)


def test_baselines_have_equal_volume_and_mass():
    buf = Buffer("finned", 2e-3, LIB["paraffin_70"], metal_fraction=0.3)
    assert copper_equal_volume(buf).thickness == buf.thickness
    assert copper_equal_mass(buf).mass_per_area == pytest.approx(buf.mass_per_area)


def test_finned_grid_has_requested_metal_fraction():
    st = GPUStack(nx=10)
    case = GPUCase(st, Buffer("finned", 1e-3, LIB["paraffin_70"], metal_fraction=0.3))
    layer = case.grid.mat_id[st.cells_die + st.cells_tim]
    cu = case.grid.materials.index(LIB["copper"])
    assert np.mean(layer == cu) == pytest.approx(0.3)


def test_melting_window_narrows_once_throttle_limit_binds():
    buf = Buffer("finned", 1e-3, LIB["paraffin_70"], metal_fraction=0.3)
    widths = [melting_window(GPUStack(T_coolant=Tc), buf, 150, 700).width for Tc in (35, 50, 60)]
    # at 35 C the window is set by idle refreeze vs burst reach, both coolant-relative;
    # warmer coolant pushes the reach past the throttle limit and the window shrinks
    assert widths[0] >= widths[1] > widths[2]
    assert not melting_window(GPUStack(T_coolant=75), buf, 150, 700).feasible


def test_periodic_run_converges_and_melts_partially():
    st = GPUStack(h_eff=3e3, pitch=3e-4)
    buf = Buffer("finned", 1e-3, LIB["fields_metal"], metal_fraction=0.3)
    r = run_periodic(st, buf, SquareWave(30, 150, 5.0, 0.3))
    assert r.converged
    assert 0.0 < r.melt_max <= 1.0 and r.melt_min < r.melt_max
