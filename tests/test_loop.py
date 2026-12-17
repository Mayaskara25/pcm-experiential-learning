"""Coolant loop: steady energy balance, pipe delay, step-wise energy residual, PCM tank limits."""
import numpy as np
import pytest

from pcmsim.cases import GPUStack
from pcmsim.coolant import WATER, ColdPlate, CooledGPU
from pcmsim.loop import (CoolantLoop, HeatExchanger, PCMCapsules, Pipe, run_burst, run_periodic_loop,
                         size_facility)
from pcmsim.workloads import Constant, SquareWave, Step

STACK = GPUStack()
PLATE = ColdPlate()
Q = 25e-6  # m^3/s
M_DOT = WATER.rho * Q


def mk(hx=None, pcm=None, V_res=0.5e-3, n_seg=2, **kw):
    return CoolantLoop(STACK, PLATE, WATER, Q, hx or HeatExchanger(0.7, 30.0, 56.0), V_reservoir=V_res,
                       pcm=pcm, n_seg=n_seg, **kw)


@pytest.mark.parametrize("C_fac", [56.0, float("inf")])
def test_steady_state_hx_removes_gpu_power(C_fac):
    P = 700.0
    hx = HeatExchanger(0.7, 30.0, C_fac)
    loop = mk(hx)
    loop.set_steady(P)
    res = loop.run(Constant(P), 30.0, 0.5)
    assert np.allclose(res.q_hx, P, rtol=1e-6)
    C_cool = M_DOT * WATER.cp
    C_min = min(C_cool, C_fac)
    T_hot = hx.T_facility + P / (hx.eps * C_min)
    assert res.T_in[-1] == pytest.approx(T_hot - P / C_cool, abs=1e-4)
    assert res.T_out[-1] == pytest.approx(T_hot, abs=1e-4)
    assert abs(res.T_junction[-1] - res.T_junction[0]) < 1e-3  # truly steady
    assert res.relative_residual < 1e-9


def test_size_facility_hits_target_inlet():
    C = size_facility(WATER, Q, 315.0, 35.0, 0.7, 30.0)
    loop = mk(HeatExchanger(0.7, 30.0, C))
    loop.set_steady(315.0)
    assert loop.plate_model.T_in == pytest.approx(35.0, abs=1e-6)


def test_pipe_delay_matches_transport_time():
    V = 0.1e-3
    pipe = Pipe(WATER, V, n_cells=100, h0=float(WATER.enthalpy(30.0)))
    h_hot = float(WATER.enthalpy(50.0))
    dt = 0.5 * pipe.m_cell / M_DOT
    t, out = 0.0, []
    while t < 2.0 * V / Q:
        h, _ = pipe.step(h_hot, M_DOT, dt)
        t += dt
        out.append((t, float(WATER.temperature(h))))
    ts, Ts = map(np.array, zip(*out))
    t_half = ts[np.argmax(Ts >= 40.0)]
    assert t_half == pytest.approx(V / Q, rel=0.05)
    assert Ts[ts < 0.8 * V / Q].max() < 31.0  # nothing arrives early
    assert Ts[-1] == pytest.approx(50.0, abs=0.05)


def test_pipe_conserves_energy_with_wall_loss():
    pipe = Pipe(WATER, 0.1e-3, n_cells=6, h0=float(WATER.enthalpy(40.0)), UA_wall=0.5, T_amb=20.0)
    h_in, dt = float(WATER.enthalpy(60.0)), 0.2
    for _ in range(100):
        E0 = pipe.stored
        h_out, loss = pipe.step(h_in, M_DOT, dt)
        assert pipe.stored - E0 == pytest.approx(dt * M_DOT * (h_in - h_out) - loss, abs=1e-6)


def test_energy_residual_pcm_tank_square_wave():
    pcm = PCMCapsules(0.4, 36.0, 40.0, UA=20.0)
    loop = mk(pcm=pcm, V_res=0.5e-3 / 0.6)
    wave = SquareWave(150.0, 700.0, 20.0, 0.3)
    loop.set_steady(wave.mean)
    res = loop.run(wave, 3 * wave.period, 0.25)
    assert res.relative_residual < 1e-6
    assert res.pcm_melt.max() > res.pcm_melt.min()  # PCM actually cycles


def test_zero_pcm_fraction_equals_plain_reservoir():
    wave = SquareWave(150.0, 700.0, 20.0, 0.3)
    plain = run_periodic_loop(mk(V_res=0.5e-3), wave, max_cycles=3, tol=0.0)
    zero = run_periodic_loop(mk(V_res=0.5e-3, pcm=PCMCapsules(0.0, 36.0, 40.0, UA=20.0)), wave, max_cycles=3, tol=0.0)
    assert zero.peak == pytest.approx(plain.peak, abs=1e-9)
    assert np.allclose(zero.T_in, plain.T_in, atol=1e-9)


def test_pcm_tank_slows_inlet_rise_in_a_burst():
    pcm = PCMCapsules(0.4, 36.0, 44.0, UA=80.0)
    kw = dict(V_res=0.5e-3 / 0.6)
    plain = run_burst(mk(**kw), Step(150.0, 700.0, 0.0), 150.0, 120.0, 0.5)
    buffered = run_burst(mk(pcm=pcm, **kw), Step(150.0, 700.0, 0.0), 150.0, 120.0, 0.5)
    assert buffered.T_in[-1] < plain.T_in[-1]
    assert buffered.relative_residual < 1e-6


def test_cooled_gpu_inlet_change_leaves_fixed_inlet_unchanged():
    a = CooledGPU(STACK, PLATE, WATER, Q, n_seg=2)
    b = CooledGPU(STACK, PLATE, WATER, Q, n_seg=2)
    b.set_inlet(STACK.T_coolant)  # no-op
    for sim in (a, b):
        sim.set_steady(300.0)
        sim.run(Constant(500.0), 5.0, 0.5)
    assert a._junction() == pytest.approx(b._junction(), abs=1e-12)
    b.set_inlet(45.0)
    b.run(Constant(500.0), 30.0, 0.5)
    assert b._junction() > a._junction()


def test_dt_above_stability_limit_is_rejected():
    loop = mk()
    loop.set_steady(300.0)
    with pytest.raises(ValueError):
        loop.step(10 * loop.max_dt)
