"""Coolant properties, channel hydraulics and the coupled channel model."""
import numpy as np
import pytest

from pcmsim.cases import GPUStack
from pcmsim.coolant import (WATER, ColdPlate, CooledGPU, compare_coolants, flow_for_pumping_power,
                            run_periodic_cooled, slurry)
from pcmsim.workloads import SquareWave

PARTICLE = dict(rho_p=900.0, cp_p=2000.0, k_p=0.2, L_p=180e3)
STACK = GPUStack()
PLATE = ColdPlate()
Q = 25e-6  # m^3/s (1.5 L/min)


def mk(phi=0.1, eta=1.0, Ts=38.0, Tl=42.0):
    return slurry(phi, T_s=Ts, T_l=Tl, eta=eta, **PARTICLE)


def test_slurry_viscosity_rises_with_phi():
    mus = [mk(p).mu for p in (0.0, 0.05, 0.1, 0.2)]
    assert mus[0] == pytest.approx(WATER.mu * (1 + 0.00273))
    assert all(a < b for a, b in zip(mus, mus[1:]))
    assert mus[1] > WATER.mu


def test_c_app_integrates_to_band_enthalpy():
    c = mk(eta=0.7)
    T = np.linspace(c.T_s, c.T_l, 200001)
    ca = c.c_app(T)
    integral = np.sum(0.5 * (ca[1:] + ca[:-1]) * np.diff(T))
    assert integral == pytest.approx(c.cp * (c.T_l - c.T_s) + c.latent, rel=1e-4)
    assert float(c.enthalpy(c.T_l) - c.enthalpy(c.T_s)) == pytest.approx(c.cp * (c.T_l - c.T_s) + c.latent)
    assert c.latent == pytest.approx(0.7 * (0.1 * 900 / c.rho) * 180e3)


def test_enthalpy_round_trip():
    c = mk()
    T = np.linspace(20, 60, 81)
    assert np.allclose(c.temperature(c.enthalpy(T)), T, atol=1e-9)
    assert np.allclose(WATER.temperature(WATER.enthalpy(T)), T)


def test_pressure_drop_linear_and_flow_for_power():
    c = mk()
    dp1, dp2 = PLATE.pressure_drop(c, Q), PLATE.pressure_drop(c, 2 * Q)
    assert dp2 / dp1 == pytest.approx(2.0, rel=1e-9)
    W = PLATE.pumping_power(WATER, Q)
    Qs = flow_for_pumping_power(PLATE, c, W)
    assert PLATE.pumping_power(c, Qs) == pytest.approx(W, rel=1e-8)
    assert Qs < Q  # viscous slurry gets less flow for the same power


def _steady_outlet_rise(coolant, P=500.0, n_seg=4):
    sim = CooledGPU(STACK, PLATE, coolant, Q, n_seg=n_seg)
    sim.set_steady(P)
    return sim.T_fluid[-1] - sim.T_in, sim


def test_steady_energy_water():
    P = 500.0
    rise, sim = _steady_outlet_rise(WATER, P)
    assert rise == pytest.approx(P / (WATER.rho * Q * WATER.cp), rel=1e-3)


def test_eta_zero_slurry_is_sensible_fluid():
    c = mk(eta=0.0)
    P = 500.0
    rise, _ = _steady_outlet_rise(c, P)
    assert rise == pytest.approx(P / (c.rho * Q * c.cp), rel=1e-3)


def test_transient_energy_balance_slurry():
    c = mk(Ts=37.0, Tl=41.0)
    wave = SquareWave(150.0, 700.0, 1.0, 0.3)
    sim = CooledGPU(STACK, PLATE, c, Q, n_seg=4)
    sim.set_steady(wave.mean)
    res = sim.run(wave, 3.0, 0.02)
    assert res.relative_residual < 1e-6
    assert res.melt.max() > 0.0  # the band is actually exercised


def test_periodic_and_compare_run():
    wave = SquareWave(150.0, 700.0, 1.0, 0.3)
    r = run_periodic_cooled(STACK, PLATE, WATER, Q, wave, n_seg=3, dt=0.05)
    assert r.converged and r.peak > r.trough > STACK.T_coolant
    out = compare_coolants(STACK, PLATE, WATER, mk(Ts=37.0, Tl=41.0), wave, Q, n_seg=3, dt=0.05)
    assert out["slurry_same_pump"].flow < Q
    assert out["slurry_same_pump"].pump_power == pytest.approx(out["water"].pump_power, rel=1e-6)


def test_shah_london_limits():
    from pcmsim.coolant import nusselt_rect_h1, poiseuille_rect
    assert poiseuille_rect(1.0) == pytest.approx(56.9, abs=0.1)
    assert nusselt_rect_h1(1.0) == pytest.approx(3.61, abs=0.01)
    assert poiseuille_rect(0.0) == 96.0
    assert nusselt_rect_h1(0.0) == 8.235
    p = ColdPlate(w_c=1e-3, h_c=1e-3)
    assert p.poiseuille_value == pytest.approx(56.9, abs=0.1) and p.nu_value == pytest.approx(3.61, abs=0.01)
    assert ColdPlate(nu=4.36, poiseuille=64.0).nu_value == 4.36
    assert ColdPlate(nu=4.36, poiseuille=64.0).poiseuille_value == 64.0


def test_nu_factor_scales_h():
    from dataclasses import replace
    c2 = replace(WATER, nu_factor=2.0)
    assert PLATE.h_conv(c2) == pytest.approx(2 * PLATE.h_conv(WATER))
    assert PLATE.h_eff(c2, STACK.die_area) == pytest.approx(2 * PLATE.h_eff(WATER, STACK.die_area))


def test_mpcm_particle_from_datasheet_core():
    from pcmsim.coolant import mpcm_particle
    from pcmsim.materials import load_library
    core = load_library()["rt35hc"]
    p = mpcm_particle(core, core_fraction=0.85)
    assert abs(p["L_p"] - 0.85 * core.L) < 1e-9
    assert core.rho < p["rho_p"] < 1100.0  # shell is denser than paraffin
    assert p["k_p"] == 0.2
