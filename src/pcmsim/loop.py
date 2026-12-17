"""Closed coolant loop around the cold plate: pipes, a reservoir (optionally with a PCM buffer) and a heat exchanger.

    cold plate -> hot pipe -> reservoir -> heat exchanger -> cold pipe -> cold-plate inlet

The cold plate is the coupled CooledGPU of pcmsim.coolant. Every other element works in
specific enthalpy h(T) of the same Coolant, so a slurry carries its latent heat through all
loop volumes. All energy flows are bookkept per step against the total stored energy of
solids, coolant and PCM, so the loop residual is at round-off.

Assumptions:
- Pipes are plug flow discretised into well-mixed cells (upwind, implicit in time), so the
  transport delay is V / Q with numerical diffusion that shrinks with more cells. Walls are
  adiabatic unless UA_wall is given (explicit loss to T_amb).
- Reservoir is perfectly mixed; the outlet is at the tank temperature. Heat conduction and
  mixing between capsules and fluid are lumped into one UA; each capsule population has one
  temperature (no internal gradients) and the PCM enthalpy is piecewise linear in T with the
  same melt band for melting and freezing (no supercooling), cp_s = cp_l.
- The heat exchanger has fixed effectiveness: Q = eps C_min (T_hot - T_facility), with the
  coolant capacity rate m_dot cp (sensible cp, latent heat ignored) and a facility capacity
  rate C_facility (infinity: C_min is the coolant side). No HX volume or dynamics.
- Constant flow rate; pump heat, parasitic heat gain and the plate's inlet/outlet manifolds
  are neglected.
- Coupling: the cold-plate inlet enthalpy in a step is the cold-pipe outlet cell at the start
  of the step (one-step lag), and the last cold-pipe cell takes that same value as its outflow
  (explicit), so the lag does not break energy conservation. That cell is stable only if
  dt <= V_cell / Q; CoolantLoop.max_dt gives the limit.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import brentq

from .cases import Buffer, GPUStack
from .coolant import Coolant, ColdPlate, CooledGPU, default_dt
from .workloads import SquareWave


# --- components ---------------------------------------------------------------------

@dataclass
class HeatExchanger:
    """Effectiveness-NTU exchanger to a facility stream at T_facility (deg C)."""
    eps: float = 0.7
    T_facility: float = 30.0
    C_facility: float = math.inf  # W/K, facility capacity rate

    def duty(self, T_hot: float, C_cool: float) -> float:
        """Heat removed from the loop (W)."""
        return self.eps * min(C_cool, self.C_facility) * (T_hot - self.T_facility)


def size_facility(coolant: Coolant, Q: float, P: float, T_in: float, eps: float = 0.7,
                  T_facility: float = 30.0) -> float:
    """Facility capacity rate C_facility (W/K) for which steady power P gives cold-plate inlet T_in.

    Needs C_facility < the coolant capacity rate, otherwise the inlet is fixed by eps alone.
    """
    m_dot = coolant.rho * Q
    T_hot = float(coolant.temperature(coolant.enthalpy(T_in) + P / m_dot))
    C_fac = P / (eps * (T_hot - T_facility))
    if C_fac >= m_dot * coolant.cp:
        raise ValueError("target inlet needs facility capacity above the coolant capacity rate")
    return float(C_fac)


@dataclass
class PCMCapsules:
    """Encapsulated PCM inside a reservoir, exchanging heat with the coolant through UA.

    fraction: PCM volume / tank volume. UA: whole-tank capsule-to-coolant conductance (W/K).
    Enthalpy is piecewise linear in T with the latent heat spread over [T_s, T_l].
    """
    fraction: float
    T_s: float
    T_l: float
    UA: float
    rho: float = 800.0
    cp: float = 2000.0
    L: float = 200e3  # J/kg

    def __post_init__(self):
        if not 0.0 <= self.fraction < 1.0:
            raise ValueError("fraction must be in [0, 1)")
        self._mat = Coolant("pcm", self.rho, self.cp, 0.2, 1.0, latent=self.L, T_s=self.T_s, T_l=self.T_l)

    def enthalpy(self, T: float) -> float:
        return float(self._mat.enthalpy(T))

    def temperature(self, h: float) -> float:
        return float(self._mat.temperature(h))

    def melt_fraction(self, T: float) -> float:
        return float(self._mat.melt_fraction(T))


class Pipe:
    """Plug-flow pipe as n well-mixed cells, fed upwind; cell enthalpies h in J/kg."""

    def __init__(self, coolant: Coolant, volume: float, n_cells: int = 5, h0: float = 0.0,
                 UA_wall: float = 0.0, T_amb: float = 25.0):
        self.coolant, self.n = coolant, n_cells
        self.m_cell = coolant.rho * volume / n_cells
        self.UA_cell = UA_wall / n_cells
        self.T_amb = T_amb
        self.h = np.full(n_cells, float(h0))

    def set_uniform(self, h: float) -> None:
        self.h[:] = h

    @property
    def stored(self) -> float:
        return self.m_cell * float(np.sum(self.h))

    @property
    def h_out(self) -> float:
        return float(self.h[-1])

    def step(self, h_in: float, m_dot: float, dt: float, explicit_last: bool = False) -> tuple[float, float]:
        """Advance dt. Returns (outflow enthalpy credited to the next element, wall loss in J).

        explicit_last: the last cell passes on its old enthalpy (needs dt m_dot <= m_cell).
        """
        old = self.h.copy()
        loss = np.zeros(self.n)
        if self.UA_cell > 0:
            loss = dt * self.UA_cell * (np.asarray(self.coolant.temperature(old)) - self.T_amb)
        h_prev = h_in
        for i in range(self.n):
            if explicit_last and i == self.n - 1:
                self.h[i] = old[i] + (dt * m_dot * (h_prev - old[i]) - loss[i]) / self.m_cell
            else:
                self.h[i] = (self.m_cell * old[i] + dt * m_dot * h_prev - loss[i]) / (self.m_cell + dt * m_dot)
            h_prev = self.h[i]
        return (float(old[-1]) if explicit_last else float(self.h[-1])), float(loss.sum())


class Reservoir:
    """Well-mixed tank of total volume `volume`, optionally holding PCM capsules.

    The coolant occupies volume (1 - fraction). Per step the coolant enthalpy and the capsule
    temperature are solved together (implicit in both; monotone scalar root in the capsule T).
    """

    def __init__(self, coolant: Coolant, volume: float, pcm: PCMCapsules | None = None, h0: float = 0.0):
        self.coolant, self.volume, self.pcm = coolant, volume, pcm
        frac = pcm.fraction if pcm else 0.0
        self.m_fluid = coolant.rho * volume * (1 - frac)
        self.m_pcm = pcm.rho * volume * frac if pcm else 0.0
        self.h = float(h0)
        self.h_pcm = pcm.enthalpy(float(coolant.temperature(h0))) if pcm else 0.0

    @property
    def T(self) -> float:
        return float(self.coolant.temperature(self.h))

    @property
    def T_pcm(self) -> float:
        return self.pcm.temperature(self.h_pcm) if self.pcm else self.T

    @property
    def melt_fraction(self) -> float:
        return self.pcm.melt_fraction(self.T_pcm) if self.pcm else 0.0

    @property
    def stored(self) -> float:
        return self.m_fluid * self.h + self.m_pcm * self.h_pcm

    def set_uniform(self, h: float) -> None:
        self.h = float(h)
        if self.pcm:
            self.h_pcm = self.pcm.enthalpy(float(self.coolant.temperature(h)))

    def step(self, h_in: float, m_dot: float, dt: float) -> float:
        """Advance dt with inflow enthalpy h_in; returns the outflow enthalpy (tank state)."""
        M, h_old, a = self.m_fluid, self.h, dt * m_dot
        pcm = self.pcm
        if pcm is None or self.m_pcm == 0.0 or pcm.UA <= 0.0:
            self.h = (M * h_old + a * h_in) / (M + a)
            return self.h
        cool, hp_old, Mp = self.coolant, self.h_pcm, self.m_pcm

        def fluid_state(T_p):
            hp = pcm.enthalpy(T_p)
            Q = Mp * (hp - hp_old) / dt  # W into the capsules
            h = float(cool.enthalpy(T_p + Q / pcm.UA))
            return hp, Q, h

        def resid(T_p):
            hp, Q, h = fluid_state(T_p)
            return M * (h - h_old) - a * (h_in - h) + Q * dt

        T_ref = [float(cool.temperature(h_old)), pcm.temperature(hp_old), float(cool.temperature(h_in))]
        lo, hi = min(T_ref) - 1.0, max(T_ref) + 1.0
        T_p = brentq(resid, lo, hi, xtol=1e-13, rtol=1e-14)
        self.h_pcm, _, self.h = fluid_state(T_p)
        return self.h


# --- loop ---------------------------------------------------------------------------

@dataclass
class LoopResult:
    t: np.ndarray
    power: np.ndarray  # W, mean over the step
    T_junction: np.ndarray
    T_in: np.ndarray  # cold-plate inlet
    T_out: np.ndarray  # cold-plate outlet
    T_tank: np.ndarray
    T_pcm: np.ndarray
    pcm_melt: np.ndarray
    q_hx: np.ndarray  # W
    residual: np.ndarray  # J per step, whole loop
    energy_in: np.ndarray  # cumulative J

    @property
    def relative_residual(self) -> float:
        """Sum of |step residuals| over total energy input."""
        return float(np.sum(np.abs(self.residual)) / max(self.energy_in[-1], 1e-300))


class CoolantLoop:
    """Cold plate + hot pipe + reservoir + HX + cold pipe, advanced one common step at a time."""

    def __init__(self, stack: GPUStack, plate: ColdPlate, coolant: Coolant, Q: float, hx: HeatExchanger,
                 V_reservoir: float = 0.5e-3, pcm: PCMCapsules | None = None,
                 V_hot: float = 0.1e-3, V_cold: float = 0.1e-3, n_pipe: int = 5, n_seg: int = 4,
                 UA_wall: float = 0.0, T_amb: float = 25.0, buffer: Buffer | None = None):
        self.coolant, self.Q, self.hx = coolant, Q, hx
        self.m_dot = coolant.rho * Q
        self.C_cool = self.m_dot * coolant.cp
        self.plate_model = CooledGPU(stack, plate, coolant, Q, buffer=buffer, n_seg=n_seg)
        self.hot = Pipe(coolant, V_hot, n_pipe, UA_wall=UA_wall, T_amb=T_amb)
        self.cold = Pipe(coolant, V_cold, n_pipe, UA_wall=UA_wall, T_amb=T_amb)
        self.tank = Reservoir(coolant, V_reservoir, pcm)
        self.t = 0.0
        self._E = self.stored_energy()

    @property
    def max_dt(self) -> float:
        """Largest stable step (the explicit last cold-pipe cell), s."""
        return self.cold.m_cell / self.m_dot

    def stored_energy(self) -> float:
        return (self.plate_model.stored_energy() + self.hot.stored + self.tank.stored + self.cold.stored)

    @property
    def T_junction(self) -> float:
        return self.plate_model._junction()

    def set_steady(self, P: float) -> None:
        """Jump to the periodic-free steady state at constant GPU power P and reset time to 0."""
        co, m = self.coolant, self.m_dot
        T_fac = self.hx.T_facility

        def f(h_in):
            return self.hx.duty(float(co.temperature(h_in + P / m)), self.C_cool) - P

        h_in = brentq(f, float(co.enthalpy(T_fac)) - P / m - 1e3, float(co.enthalpy(T_fac + 100.0)), xtol=1e-9)
        h_hot = h_in + P / m
        self.cold.set_uniform(h_in)
        self.hot.set_uniform(h_hot)
        self.tank.set_uniform(h_hot)
        self.plate_model.set_inlet_enthalpy(h_in)
        self.plate_model.set_steady(P)
        self.t = 0.0
        self._E = self.stored_energy()

    def step(self, dt: float) -> dict:
        """One coupled step; the workload must already be set on the plate model."""
        if dt > self.max_dt * (1 + 1e-9):
            raise ValueError(f"dt = {dt:g} s exceeds the stable limit {self.max_dt:g} s (add pipe cells or shorten dt)")
        pm, m = self.plate_model, self.m_dot
        h_lag = self.cold.h_out
        pm.set_inlet_enthalpy(h_lag)
        T_in = pm.T_in
        e_in, _, _ = pm.step(dt)
        h_p, loss_h = self.hot.step(float(pm.h_f[-1]), m, dt)
        h_t = self.tank.step(h_p, m, dt)
        T_t = self.tank.T
        q = self.hx.duty(T_t, self.C_cool)
        _, loss_c = self.cold.step(h_t - q / m, m, dt, explicit_last=True)
        E = self.stored_energy()
        res = (E - self._E) - (e_in - q * dt - loss_h - loss_c)
        self._E = E
        self.t += dt
        return dict(e_in=e_in, q_hx=q, res=res, T_in=T_in, T_out=float(pm.T_fluid[-1]), T_tank=T_t)

    def run(self, workload, t_end: float, dt: float) -> LoopResult:
        """Integrate t_end seconds from the current state, never stepping across a workload breakpoint."""
        dt = min(dt, self.max_dt)
        pm = self.plate_model
        pm._set_workload(workload)
        bp = getattr(workload, "breakpoints", None)
        t_stop = self.t + t_end
        eps = 1e-12 * max(t_stop, 1.0)
        keys = ("t", "P", "Tj", "Tin", "Tout", "Ttank", "Tpcm", "melt", "q", "res", "ein")
        rec = {k: [] for k in keys}

        def record(P, Tin, Tout, q, res, ein):
            rec["t"].append(self.t); rec["P"].append(P); rec["Tj"].append(self.T_junction)
            rec["Tin"].append(Tin); rec["Tout"].append(Tout); rec["Ttank"].append(self.tank.T)
            rec["Tpcm"].append(self.tank.T_pcm); rec["melt"].append(self.tank.melt_fraction)
            rec["q"].append(q); rec["res"].append(res); rec["ein"].append(ein)

        record(workload(self.t), float(self.coolant.temperature(self.cold.h_out)),
               float(pm.T_fluid[-1]), self.hx.duty(self.tank.T, self.C_cool), 0.0, 0.0)
        e_cum = 0.0
        while self.t < t_stop - eps:
            t1 = min(self.t + dt, t_stop)
            if bp is not None:
                cuts = [b for b in bp(self.t, t1) if self.t + eps < b < t1 - eps]
                if cuts:
                    t1 = min(cuts)
            h = t1 - self.t
            s = self.step(h)
            e_cum += s["e_in"]
            record(s["e_in"] / h, float(self.coolant.temperature(self.cold.h_out)), s["T_out"], s["q_hx"], s["res"], e_cum)
        return LoopResult(*(np.array(rec[k]) for k in keys))


# --- drivers ------------------------------------------------------------------------

@dataclass
class LoopPeriodicResult:
    label: str
    peak: float  # periodic-steady-state junction peak, deg C
    trough: float
    cycles: int
    converged: bool
    T_in_min: float  # cold-plate inlet over the last cycle
    T_in_max: float
    T_tank_min: float
    T_tank_max: float
    pcm_melt_min: float
    pcm_melt_max: float
    rel_residual: float  # sum |step residual| / energy in, over the whole run
    t: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))  # last two cycles
    T_junction: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))
    T_in: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))

    @property
    def T_in_swing(self) -> float:
        return self.T_in_max - self.T_in_min


def run_periodic_loop(loop: CoolantLoop, wave: SquareWave, tol: float = 0.05, max_cycles: int = 80,
                      dt: float | None = None, label: str = "") -> LoopPeriodicResult:
    """Start from the loop's steady state at the mean power and cycle until the peak settles."""
    loop.set_steady(wave.mean)
    dt = min(dt or default_dt(wave), loop.max_dt)
    peaks: list[float] = []
    cycles: list[LoopResult] = []
    abs_res = e_total = 0.0
    converged = False
    while len(peaks) < max_cycles:
        res = loop.run(wave, wave.period, dt)
        cycles.append(res)
        abs_res += float(np.sum(np.abs(res.residual)))
        e_total += float(res.energy_in[-1])
        peaks.append(float(res.T_junction.max()))
        if len(peaks) >= 2 and abs(peaks[-1] - peaks[-2]) < tol:
            converged = True
            break
    last = cycles[-1]
    keep = cycles[-2:]
    return LoopPeriodicResult(
        label=label, peak=peaks[-1], trough=float(last.T_junction.min()), cycles=len(peaks), converged=converged,
        T_in_min=float(last.T_in.min()), T_in_max=float(last.T_in.max()),
        T_tank_min=float(last.T_tank.min()), T_tank_max=float(last.T_tank.max()),
        pcm_melt_min=float(last.pcm_melt.min()), pcm_melt_max=float(last.pcm_melt.max()),
        rel_residual=abs_res / max(e_total, 1e-300),
        t=np.concatenate([r.t for r in keep]), T_junction=np.concatenate([r.T_junction for r in keep]),
        T_in=np.concatenate([r.T_in for r in keep]))


def run_burst(loop: CoolantLoop, workload, P_start: float, t_end: float, dt: float = 1.0) -> LoopResult:
    """Steady state at P_start, then run the workload (e.g. a Step at t = 0) for t_end seconds."""
    loop.set_steady(P_start)
    return loop.run(workload, t_end, dt)
