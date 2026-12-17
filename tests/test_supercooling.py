"""Supercooling (freezing hysteresis): nucleation flag, recalescence, energy balance."""
from dataclasses import replace

import numpy as np

from pcmsim.grid import Layer, stack_grid
from pcmsim.materials import Material
from pcmsim.solver import Boundary, Model

PCM = Material("pcm", rho=800, cp_s=2000, cp_l=2200, k_s=0.3, k_l=0.2, L=200e3, T_s=44, T_l=46)
SC = replace(PCM, name="pcm_sc", T_supercool=10.0)
AMBIENT, H_CONV = 20.0, 200.0


def column(mat, cells=1, T0=60.0, thickness=2e-3):
    grid = stack_grid(0.01, 1, [Layer(mat, thickness, cells)], 0.01)
    return Model(grid, [Boundary("top", "robin", h=H_CONV, T=AMBIENT)], [], T0=T0)


def cool(model, t_end, dt):
    T, resid, e_out, e_stored0 = [model.T.copy()], [], 0.0, model.stored_energy()
    while model.t < t_end:
        info = model.step(dt)
        assert info.converged
        T.append(model.T.copy())
        resid.append(info.residual)
        e_out += info.energy_out
    return np.array(T), np.array(resid), e_out, model.stored_energy() - e_stored0


def test_zero_supercool_is_bit_identical():
    """T_supercool = 0 takes the old code path: melt then freeze, identical results."""
    def run_case(mat):
        grid = stack_grid(0.01, 3, [Layer(mat, 4e-3, 8)], 0.01)
        m = Model(grid, [Boundary("top", "robin", h=300, T=70.0)], [], T0=30.0)
        out = []
        for k in range(400):
            if k == 200:
                m.set_boundary_T(20.0)
            m.step(2.0)
            out.append(m.T.copy())
        return np.array(out), m.liquid_fraction()

    a, fa = run_case(PCM)
    b, fb = run_case(replace(PCM, T_supercool=0.0))
    assert fa.max() > 0.5 or a.max() > PCM.T_l  # case really melts
    assert np.array_equal(a, b) and np.array_equal(fa, fb)


def test_supercooled_cycle_recalescence_and_energy():
    m = column(SC)
    assert m.nucleated[0] == False  # noqa: E712  fully liquid start: can supercool
    T, resid, e_out, dE = cool(m, 40000.0, 10.0)
    T = T[:, 0]
    imin = int(np.argmax(np.diff(T) > 1.0))  # last step before the recalescence jump
    assert np.diff(T)[imin] > 1.0
    dT_step = abs(T[imin] - T[imin - 1])

    # no latent plateau on the way down: it passes through the melt range smoothly
    assert T[imin] < PCM.T_s - 9.0
    assert abs(T[imin] - (PCM.T_s - SC.T_supercool)) < 2 * dT_step + 0.05
    # recalescence: sharp rise into the melting range straight after nucleation
    assert T[imin + 1] - T[imin] > 5.0
    assert PCM.T_s - 0.5 < T[imin + 1] < PCM.T_l + 0.5
    # then it freezes on the plateau and cools on as a solid
    assert m.liquid_fraction()[0] == 0.0 and T[-1] < PCM.T_s
    assert m.nucleated[0] and not m.supercooled[0]
    # energy: relative residual and global balance
    assert np.sum(np.abs(resid)) / abs(e_out) < 1e-8
    assert abs(dE + e_out) / abs(e_out) < 1e-8


def test_plain_pcm_has_no_undercooling():
    T, *_ = cool(column(PCM), 40000.0, 10.0)
    assert T.min() > PCM.T_s - 1.0 or T[-1, 0] < PCM.T_s  # monotone cooling, no rise
    assert np.all(np.diff(T[:, 0]) <= 1e-9)


def test_supercooled_mask_and_remelt_resets_flag():
    m = column(SC)
    for _ in range(300):  # cool to just below T_s but above the nucleation point
        m.step(10.0)
        if m.T[0] < 38.0:
            break
    assert m.supercooled[0] and m.liquid_fraction()[0] == 1.0
    # reheat: fully liquid again after nucleation re-arms the flag
    m.set_boundary_T(90.0)
    for _ in range(3000):
        m.step(10.0)
        if m.T[0] > 70.0:
            break
    m.step(10.0)
    assert not m.nucleated[0]


def test_partially_melted_cell_does_not_supercool():
    """A cell that is only part liquid has solid present, so it freezes without undercooling."""
    grid = stack_grid(0.01, 1, [Layer(SC, 2e-3, 1)], 0.01)
    m = Model(grid, [Boundary("top", "robin", h=H_CONV, T=AMBIENT)], [], T0=45.0)  # mushy, fl = 0.5
    assert m.nucleated[0] and 0.0 < m.liquid_fraction()[0] < 1.0
    T, resid, e_out, _ = cool(m, 40000.0, 10.0)
    assert T.min() > SC.T_s - 3.0 or T[-1, 0] < SC.T_s - 3.0  # no dip-and-rise
    assert np.all(np.diff(T[:, 0]) <= 1e-9)
    assert np.sum(np.abs(resid)) / abs(e_out) < 1e-8


def test_multicell_column_energy_and_convergence():
    m = column(SC, cells=6, thickness=6e-3)
    T, resid, e_out, dE = cool(m, 60000.0, 10.0)
    assert (np.diff(T.max(axis=1)) > 1.0).any() or (np.diff(T.min(axis=1)) > 1.0).any()  # recalescence
    assert np.sum(np.abs(resid)) / abs(e_out) < 1e-8
    assert abs(dE + e_out) / abs(e_out) < 1e-8
