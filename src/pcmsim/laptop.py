"""A real GPU as a test case: the GTX 1650 Mobile in this laptop, driven by a local LLM.

The die/TIM/contact-block stack is the 1D (nx = 1) GPUCase with an optional buffer layer. Its top
face sees an effective h_eff to a lumped heat-sink node (heat pipes, fin stack), which a fan cools
to ambient through R_s:
    C_s dT_s/dt = Q_die - (T_s - T_amb)/R_s - Q_pcm
or, with a slow second node (C_2 > 0), through R_s to it and from it to ambient through R_2.
Optionally a PCM mass sits on the sink node and exchanges heat through UA (a "sink-side" PCM).
Fitted to an nvidia-smi trace (power in, temperature.gpu out) by scripts/gtx1650_llm_validation.py.

Assumptions (state them with any result): TU117 die about 200 mm^2 (published die size), bare die
(no lid), 0.75 mm silicon, 50 um grease, 1 mm copper contact block; everything between the block and
the air is the fitted lump (h_eff, C_s, R_s). The heat pipes are shared with the CPU, and the fan speed
follows its own curve (not reported on this laptop), so R_s is an average.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np

from .cases import Buffer, GPUCase, GPUStack
from .materials import Material
from .workloads import Trace

DIE_AREA = 200e-6  # m^2, TU117


def load_gpu_trace(path: str | Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(t, power W, temperature C) from an nvidia-smi CSV with timestamp, power.draw, temperature.gpu."""
    t, P, T = [], [], []
    with open(path, newline="") as f:
        reader = csv.reader(f)
        head = [h.strip().lower() for h in next(reader)]
        it, ip, iT = (next(i for i, h in enumerate(head) if h.startswith(k))
                      for k in ("timestamp", "power.draw", "temperature.gpu"))
        for row in reader:
            try:
                stamp = datetime.strptime(row[it].strip(), "%Y/%m/%d %H:%M:%S.%f").timestamp()
                p, temp = float(row[ip]), float(row[iT])
            except (ValueError, IndexError):
                continue
            t.append(stamp)
            P.append(p)
            T.append(temp)
    t = np.array(t)
    return t - t[0], np.array(P), np.array(T)


@dataclass
class SinkPCM:
    """PCM lumped on the heat-sink node: mass m (kg), UA to the sink (W/K)."""
    material: Material
    mass: float
    UA: float

    def T_from_H(self, H):
        m, p = self.mass, self.material
        Cs, Cl, L = m * p.cp_s, m * p.cp_l, m * p.L
        if H < 0:
            return p.T_s + H / Cs
        if H <= L:
            return p.T_s + (p.T_l - p.T_s) * H / L
        return p.T_l + (H - L) / Cl

    def H_from_T(self, T):
        m, p = self.mass, self.material
        if T < p.T_s:
            return m * p.cp_s * (T - p.T_s)
        if T <= p.T_l:
            return m * p.L * (T - p.T_s) / max(p.T_l - p.T_s, 1e-9)
        return m * p.L + m * p.cp_l * (T - p.T_l)


@dataclass
class LaptopParams:
    h_eff: float  # W/m^2K per die area, contact block to sink node
    C_s: float  # J/K, sink node
    R_s: float  # K/W, sink node to ambient (fan)
    T_amb: float  # C
    T_s0: float  # C, sink node at t = 0
    C_2: float = 0.0  # J/K, optional slow node (chassis, CPU side of shared heat pipes); 0 = off
    R_2: float = 0.0  # K/W, slow node to ambient; with C_2 > 0, R_s links sink and slow node
    T_20: float | None = None  # C, slow node at t = 0 (default T_s0)


def simulate(p: LaptopParams, t: np.ndarray, P: np.ndarray, buffer: Buffer | None = None,
             pcm: SinkPCM | None = None, dt: float = 0.2, T_die0: float | None = None,
             stack: GPUStack | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Junction temperature at the times t for the power samples P (zero-order hold).

    Returns (T_junction, T_sink) at t. The die starts uniform at T_die0 (default T_s0); the sink
    boundary is lagged one step (dt is far below the sink time constant).
    """
    stack = stack or GPUStack(die_area=DIE_AREA, t_die=0.75e-3, t_tim=50e-6, t_lid=1.0e-3,
                              h_eff=p.h_eff, T_coolant=p.T_s0, cells_die=4, cells_tim=1, cells_lid=3)
    case = GPUCase(stack, buffer or Buffer(), T0=p.T_s0 if T_die0 is None else T_die0)
    trace = Trace(t, P)
    case.set_workload(trace)
    model, scale = case.model, case.power_scale
    probe = 0  # GPUCase.junction: bottom die cell at x = 0
    Ts = p.T_s0
    T2 = p.T_s0 if p.T_20 is None else p.T_20
    Hp = pcm.H_from_T(p.T_s0) if pcm else 0.0
    n = int(np.ceil(t[-1] / dt))
    tj, ts, tt = np.empty(n + 1), np.empty(n + 1), np.arange(n + 1) * dt
    tj[0], ts[0] = model.T[probe], Ts
    for i in range(n):
        model.set_boundary_T(Ts)
        model.step(dt)
        Q = model.boundary_heat_out() / scale  # GPU watts into the sink node
        Tp = pcm.T_from_H(Hp) if pcm else 0.0
        UA = pcm.UA if pcm else 0.0
        if p.C_2 > 0:
            # backward Euler on sink + slow node: [a b; c d] [Ts, T2] = rhs
            g1, g2 = 1 / p.R_s, 1 / p.R_2
            a, b = p.C_s / dt + g1 + UA, -g1
            c, d = -g1, p.C_2 / dt + g1 + g2
            r1 = p.C_s / dt * Ts + Q + UA * Tp
            r2 = p.C_2 / dt * T2 + g2 * p.T_amb
            det = a * d - b * c
            Ts_new, T2 = (r1 * d - b * r2) / det, (a * r2 - c * r1) / det
        else:
            Ts_new = (p.C_s * Ts + dt * (Q + p.T_amb / p.R_s + UA * Tp)) / (p.C_s + dt / p.R_s + dt * UA)
        if pcm:
            Hp += pcm.UA * (Ts_new - Tp) * dt
        Ts = Ts_new
        tj[i + 1], ts[i + 1] = model.T[probe], Ts
    return np.interp(t, tt, tj), np.interp(t, tt, ts)
