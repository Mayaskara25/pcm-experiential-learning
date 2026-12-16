"""Melting-point window for a PCM buffer (gap M1), from 1D series resistances.

A useful PCM must
  1. refreeze at idle: T_m above the PCM's idle temperature (plus supercooling),
  2. clamp below throttle while melting: T_m + q_burst R(junction -> PCM) < T_throttle,
  3. actually reach T_m in a long burst: T_m below the PCM's steady burst temperature.
The 2D solver is the check on this estimate; it ignores spreading and transients.
"""
from __future__ import annotations

from dataclasses import dataclass

from .cases import COPPER, SILICON, Buffer, GPUStack


@dataclass
class Window:
    T_min: float  # lowest usable melting point (refreezes at idle)
    T_max: float  # highest melting point that still clamps the junction below throttle
    T_reach: float  # PCM steady temperature under continuous burst power
    R_jp: float  # junction -> PCM mid-plane, K m^2/W (per die area)
    R_pc: float  # PCM mid-plane -> coolant, K m^2/W

    @property
    def width(self) -> float:
        return min(self.T_max, self.T_reach) - self.T_min

    @property
    def feasible(self) -> bool:
        return self.width > 0


def buffer_k_vertical(buffer: Buffer, liquid: bool = False) -> float:
    m = buffer.material
    k_pcm = m.k_l if liquid else m.k_s
    if buffer.kind == "finned":
        f = buffer.metal_fraction
        return f * buffer.fin_material.k_s + (1 - f) * k_pcm
    return k_pcm


def melting_window(stack: GPUStack, buffer: Buffer, P_idle: float, P_burst: float,
                   T_throttle: float = 90.0, margin: float = 2.0) -> Window:
    """Usable melting-point range for the buffer's PCM in this stack (deg C)."""
    if buffer.kind == "none":
        raise ValueError("no buffer layer")
    k_buf = buffer_k_vertical(buffer)
    half_buf = buffer.thickness / 2 / k_buf
    R_jp = stack.t_die / SILICON.k_s + stack.t_tim / stack.tim.k_s + half_buf
    R_pc = half_buf + stack.t_lid / COPPER.k_s + 1.0 / stack.h_eff
    q_idle, q_burst = P_idle / stack.die_area, P_burst / stack.die_area
    supercool = buffer.material.T_supercool
    return Window(
        T_min=stack.T_coolant + q_idle * R_pc + margin + supercool,
        T_max=T_throttle - q_burst * R_jp - margin,
        T_reach=stack.T_coolant + q_burst * R_pc,
        R_jp=R_jp, R_pc=R_pc,
    )
