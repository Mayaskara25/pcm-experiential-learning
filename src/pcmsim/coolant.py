"""Coupled 1D coolant channel: water vs a microencapsulated-PCM slurry (MPCS).

The flow length is split into segments. Each segment has its own 2D solid
stack (pcmsim.cases.GPUCase, die area / n_seg) whose top boundary is a Robin
condition to the local coolant temperature, and a lumped coolant control
volume fed upwind by the previous segment. Heat from the solid enters the
fluid through the step's boundary energy, so the coupled energy balance is
exact to round-off.

Assumptions (all first-order, to be refined against the literature):
- Laminar, hydrodynamically and thermally fully developed flow, constant Nu
  and Poiseuille number (Shah & London rectangular-duct values by default);
  no entrance, manifold or bend losses.
- Slurry treated as a homogeneous Newtonian fluid (no particle migration,
  shear thinning or particle-wall interaction; Nu enhancement only through
  the placeholder Coolant.nu_factor).
- Water properties are constants at about 25 deg C.
- Melting and freezing are reversible with the same band: no supercooling.
- Pump work dissipated in the fluid is neglected.
"""
from __future__ import annotations

import warnings
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import brentq

from .cases import Buffer, GPUCase, GPUStack
from .materials import k_maxwell_eucken
from .workloads import SquareWave

T_REF = 0.0  # enthalpy reference temperature, deg C


# --- coolant properties ------------------------------------------------------------

@dataclass
class Coolant:
    """Homogeneous coolant with an optional latent band.

    `latent` is the latent heat actually absorbed in the channel, J per kg of
    mixture (eta * w_p * L_p). Enthalpy h(T) is piecewise linear: slope cp
    outside the band [T_s, T_l] and cp + latent / (T_l - T_s) inside it.
    """
    name: str
    rho: float  # kg/m^3
    cp: float  # J/kg/K, sensible
    k: float  # W/m/K
    mu: float  # Pa s
    latent: float = 0.0
    T_s: float = 0.0
    T_l: float = 0.0
    nu_factor: float = 1.0

    def __post_init__(self):
        if self.latent > 0 and self.T_l <= self.T_s:
            raise ValueError("melt band needs T_l > T_s")

    def c_app(self, T):
        """Apparent heat capacity (J/kg/K)."""
        T = np.asarray(T, float)
        if self.latent <= 0:
            return np.full_like(T, self.cp)
        in_band = (T >= self.T_s) & (T < self.T_l)
        return self.cp + np.where(in_band, self.latent / (self.T_l - self.T_s), 0.0)

    def enthalpy(self, T):
        """h(T) in J/kg, zero sensible reference at T_REF."""
        T = np.asarray(T, float)
        h = self.cp * (T - T_REF)
        if self.latent > 0:
            h = h + self.latent * np.clip((T - self.T_s) / (self.T_l - self.T_s), 0.0, 1.0)
        return h

    def temperature(self, h):
        """Inverse of enthalpy()."""
        h = np.asarray(h, float)
        if self.latent <= 0:
            return T_REF + h / self.cp
        h_s = self.cp * (self.T_s - T_REF)
        h_l = h_s + self.cp * (self.T_l - self.T_s) + self.latent
        slope = self.cp + self.latent / (self.T_l - self.T_s)
        return np.where(h <= h_s, T_REF + h / self.cp,
                        np.where(h >= h_l, self.T_l + (h - h_l) / self.cp,
                                 self.T_s + (h - h_s) / slope))

    def melt_fraction(self, T):
        """Fraction of the absorbed latent heat taken up at T (0 for a pure sensible fluid)."""
        if self.latent <= 0:
            return np.zeros_like(np.asarray(T, float))
        return np.clip((np.asarray(T, float) - self.T_s) / (self.T_l - self.T_s), 0.0, 1.0)


WATER = Coolant("water", rho=997.0, cp=4180.0, k=0.6, mu=8.9e-4)


def thomas_viscosity(mu_f: float, phi: float) -> float:
    """Suspension viscosity mu_f (1 + 2.5 phi + 10.05 phi^2 + 0.00273 exp(16.6 phi)).

    Thomas (1965). A commonly used correlation for MPCS, still to be checked
    against the Chai 2018 review; valid for non-interacting spheres, phi < ~0.6.
    """
    return mu_f * (1 + 2.5 * phi + 10.05 * phi**2 + 0.00273 * np.exp(16.6 * phi))


def slurry(phi_p: float, rho_p: float, cp_p: float, k_p: float, L_p: float, T_s: float, T_l: float,
           eta: float = 1.0, base: Coolant = WATER) -> Coolant:
    """MPCS of particle volume fraction phi_p (core + shell lumped into one particle).

    rho by volume, cp sensible by mass, k Maxwell-Eucken, mu Thomas. L_p is
    J per kg of particle; eta in [0, 1] is the fraction of it absorbed in the channel.
    """
    if not 0.0 <= eta <= 1.0:
        raise ValueError("eta must be in [0, 1]")
    rho = phi_p * rho_p + (1 - phi_p) * base.rho
    w_p = phi_p * rho_p / rho
    return Coolant(
        name=f"slurry phi={phi_p:.2f} eta={eta:.2f}", rho=rho,
        cp=w_p * cp_p + (1 - w_p) * base.cp,
        k=float(k_maxwell_eucken(base.k, k_p, phi_p)),
        mu=float(thomas_viscosity(base.mu, phi_p)),
        latent=eta * w_p * L_p, T_s=T_s, T_l=T_l)


def mpcm_particle(core, core_fraction: float = 0.85, rho_shell: float = 1100.0, cp_shell: float = 1500.0,
                  k_shell: float = 0.2) -> dict:
    """Particle properties (slurry kwargs rho_p, cp_p, k_p, L_p) for a microcapsule of PCM `core` (a Material).

    core_fraction is the core MASS fraction (0.85 is typical of commercial MPCM; an assumption here).
    The shell (melamine/PMMA-like, assumed values) adds mass but no latent heat; k_p is the shell value
    because heat crosses the shell. Density by volume.
    """
    w = core_fraction
    rho_p = 1.0 / (w / core.rho + (1 - w) / rho_shell)
    return dict(rho_p=rho_p, cp_p=w * core.cp_l + (1 - w) * cp_shell, k_p=k_shell, L_p=w * core.L)


# --- channel hydraulics -------------------------------------------------------------

def poiseuille_rect(a: float) -> float:
    """Darcy f Re of a fully developed laminar rectangular duct, aspect ratio a = min/max.

    Shah & London (1978), Laminar Flow Forced Convection in Ducts: polynomial fit,
    56.9 for a square duct, 96 for parallel plates.
    """
    return 96.0 * (1 - 1.3553 * a + 1.9467 * a**2 - 1.7012 * a**3 + 0.9564 * a**4 - 0.2537 * a**5)


def nusselt_rect_h1(a: float) -> float:
    """Fully developed laminar Nu (H1, constant axial flux, four walls heated), aspect ratio a = min/max.

    Shah & London (1978): 3.61 for a square duct, 8.235 for parallel plates.
    """
    return 8.235 * (1 - 2.0421 * a + 3.0853 * a**2 - 2.4765 * a**3 + 1.0578 * a**4 - 0.1861 * a**5)


@dataclass
class ColdPlate:
    """N parallel rectangular microchannels, flow along the die.

    nu, poiseuille: None uses the Shah & London (1978), Laminar Flow Forced
    Convection in Ducts, rectangular-duct correlations at the channel aspect
    ratio (Nu for H1, four walls heated). They are fully developed values with
    no entrance effects, which would raise h. Explicit numbers override.
    area_ratio: wetted area / die area; None derives it from the channel
    perimeter (all four walls) and the die area passed to h_eff().
    fin_eff: fin efficiency applied to the wetted area.
    """
    n_channels: int = 50
    w_c: float = 0.3e-3
    h_c: float = 2e-3
    length: float = 28e-3
    nu: float | None = None
    poiseuille: float | None = None
    fin_eff: float = 0.8
    area_ratio: float | None = None

    @property
    def flow_area(self) -> float:
        """Total cross-section of all channels (m^2)."""
        return self.n_channels * self.w_c * self.h_c

    @property
    def aspect(self) -> float:
        return min(self.w_c, self.h_c) / max(self.w_c, self.h_c)

    @property
    def nu_value(self) -> float:
        return nusselt_rect_h1(self.aspect) if self.nu is None else self.nu

    @property
    def poiseuille_value(self) -> float:
        return poiseuille_rect(self.aspect) if self.poiseuille is None else self.poiseuille

    @property
    def d_h(self) -> float:
        return 2 * self.w_c * self.h_c / (self.w_c + self.h_c)

    @property
    def volume(self) -> float:
        """Fluid volume in all channels (m^3)."""
        return self.flow_area * self.length

    def wetted_area_ratio(self, die_area: float) -> float:
        if self.area_ratio is not None:
            return self.area_ratio
        return self.n_channels * 2 * (self.w_c + self.h_c) * self.length / die_area

    def velocity(self, Q: float) -> float:
        return Q / self.flow_area

    def reynolds(self, coolant: Coolant, Q: float) -> float:
        return coolant.rho * self.velocity(Q) * self.d_h / coolant.mu

    def pressure_drop(self, coolant: Coolant, Q: float) -> float:
        """Darcy-Weisbach with f = Po / Re (Pa)."""
        Re = self.reynolds(coolant, Q)
        if Re > 2300:
            warnings.warn(f"Re = {Re:.0f} > 2300: laminar correlations no longer valid")
        f = self.poiseuille_value / Re
        return f * self.length / self.d_h * coolant.rho * self.velocity(Q) ** 2 / 2

    def pumping_power(self, coolant: Coolant, Q: float) -> float:
        """dP * Q (W)."""
        return self.pressure_drop(coolant, Q) * Q

    def h_conv(self, coolant: Coolant) -> float:
        return self.nu_value * coolant.nu_factor * coolant.k / self.d_h

    def h_eff(self, coolant: Coolant, die_area: float) -> float:
        """Convective h referred to die area, W/m^2/K."""
        return self.h_conv(coolant) * self.wetted_area_ratio(die_area) * self.fin_eff


def flow_for_pumping_power(plate: ColdPlate, coolant: Coolant, W_target: float) -> float:
    """Volumetric flow Q (m^3/s) at which the plate's pumping power equals W_target."""
    def f(Q):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return plate.pumping_power(coolant, Q) - W_target
    return float(brentq(f, 1e-12, 1e-2, xtol=1e-16, rtol=1e-12))


# --- coupled transient model ----------------------------------------------------------

@dataclass
class CooledResult:
    t: np.ndarray
    power: np.ndarray  # W, mean over the step
    T_junction: np.ndarray  # max over segments of the solid maximum
    T_out: np.ndarray  # outlet (last segment) coolant temperature
    T_fluid: np.ndarray  # (n_t, n_seg)
    melt: np.ndarray  # (n_t, n_seg) coolant melt fraction
    residual: np.ndarray  # J per step, solids + fluid
    energy_in: np.ndarray  # cumulative J

    @property
    def relative_residual(self) -> float:
        """Sum of |step residuals| over total energy input."""
        return float(np.sum(np.abs(self.residual)) / max(self.energy_in[-1], 1e-300))


class CooledGPU:
    """n_seg GPU stack segments coupled through one coolant stream (upwind, implicit advection)."""

    def __init__(self, stack: GPUStack, plate: ColdPlate, coolant: Coolant, Q: float,
                 T_in: float | None = None, buffer: Buffer | None = None, n_seg: int = 8):
        self.plate, self.coolant, self.Q, self.n_seg = plate, coolant, Q, n_seg
        self.T_in = stack.T_coolant if T_in is None else T_in
        if plate.reynolds(coolant, Q) > 2300:
            warnings.warn("Re > 2300: laminar correlations no longer valid")
        self.m_dot = coolant.rho * Q
        self.m_f = coolant.rho * plate.volume / n_seg
        self.h_in = float(coolant.enthalpy(self.T_in))
        seg_stack = stack.with_(die_area=stack.die_area / n_seg, T_coolant=self.T_in,
                                h_eff=plate.h_eff(coolant, stack.die_area))
        self.cases = [GPUCase(seg_stack, buffer or Buffer("none")) for _ in range(n_seg)]
        self.ps = self.cases[0].power_scale  # model W per real W, same for every segment
        self.h_f = np.full(n_seg, self.h_in)
        self.t = 0.0

    @property
    def T_fluid(self) -> np.ndarray:
        return np.asarray(self.coolant.temperature(self.h_f))

    def set_inlet_enthalpy(self, h_in: float) -> None:
        """Change the coolant inlet enthalpy (J/kg) seen by the next step; stored state is untouched."""
        self.h_in = float(h_in)
        self.T_in = float(self.coolant.temperature(self.h_in))

    def set_inlet(self, T_in: float) -> None:
        """Change the coolant inlet temperature (deg C) seen by the next step."""
        self.set_inlet_enthalpy(float(self.coolant.enthalpy(T_in)))

    def stored_energy(self) -> float:
        """Solids plus coolant held in the channels, real J (enthalpy reference as in the solver and T_REF)."""
        return sum(c.model.stored_energy() for c in self.cases) / self.ps + self.m_f * float(np.sum(self.h_f))

    def _set_workload(self, workload) -> None:
        # each segment carries 1/n_seg of the GPU power
        n = self.n_seg
        for c in self.cases:
            c.set_workload(lambda t, w=workload, n=n: w(t) / n)

    def _junction(self) -> float:
        return max(float(c.model.T.max()) for c in self.cases)

    def set_steady(self, P: float, tol: float = 1e-7, max_iter: int = 200) -> None:
        """Jump to the coupled steady state at constant GPU power P and reset time to 0."""
        self._set_workload(lambda t: P)
        T_f = self.T_fluid.copy()
        for _ in range(max_iter):
            T_prev = [c.model.T.copy() for c in self.cases]
            q = np.empty(self.n_seg)
            for i, c in enumerate(self.cases):
                c.model.set_boundary_T(T_f[i])
                info = c.model.step(1e4)
                q[i] = info.energy_out / self.ps / 1e4
            h = self.h_in + np.cumsum(q) / self.m_dot
            T_new = np.asarray(self.coolant.temperature(h))
            change = max(np.abs(T_new - T_f).max(),
                         max(np.abs(c.model.T - tp).max() for c, tp in zip(self.cases, T_prev)))
            T_f, self.h_f = T_new, h
            if change < tol:
                break
        for c in self.cases:
            c.model.t = 0.0
        self.t = 0.0

    def step(self, dt: float) -> tuple[float, float, float]:
        """Advance every segment and the coolant by dt (workload set by run()).

        Returns (energy in, energy residual, outlet temperature); energies in real J.
        """
        T_f = self.T_fluid
        e_wall = np.empty(self.n_seg)
        res = e_in = 0.0
        for i, c in enumerate(self.cases):
            c.model.set_boundary_T(T_f[i])
            info = c.model.step(dt)
            e_wall[i] = info.energy_out / self.ps  # real J into the fluid
            res += info.residual / self.ps
            e_in += info.energy_in / self.ps
        h_old, h_new = self.h_f, np.empty(self.n_seg)
        h_prev = self.h_in
        for i in range(self.n_seg):  # sequential upwind solve of m_f (h - h_old) = dt m_dot (h_prev - h) + E
            h_new[i] = (self.m_f * h_old[i] + dt * self.m_dot * h_prev + e_wall[i]) / (self.m_f + dt * self.m_dot)
            h_prev = h_new[i]
        res += self.m_f * np.sum(h_new - h_old) - (dt * self.m_dot * (self.h_in - h_new[-1]) + e_wall.sum())
        self.h_f = h_new
        self.t += dt
        return e_in, res, float(self.coolant.temperature(h_new[-1]))

    def run(self, workload, t_end: float, dt: float) -> CooledResult:
        """Integrate for t_end seconds from the current state (workload time = self.t),
        never stepping across a workload breakpoint."""
        self._set_workload(workload)
        bp = getattr(workload, "breakpoints", None)
        t_stop = self.t + t_end
        eps = 1e-12 * max(t_stop, 1.0)
        rec = {k: [] for k in ("t", "P", "Tj", "Tout", "Tf", "melt", "res", "ein")}

        def record(P, res, ein):
            Tf = self.T_fluid
            rec["t"].append(self.t); rec["P"].append(P); rec["Tj"].append(self._junction())
            rec["Tout"].append(Tf[-1]); rec["Tf"].append(Tf)
            rec["melt"].append(self.coolant.melt_fraction(Tf)); rec["res"].append(res); rec["ein"].append(ein)

        record(workload(self.t), 0.0, 0.0)
        e_cum = 0.0
        while self.t < t_stop - eps:
            t1 = min(self.t + dt, t_stop)
            if bp is not None:
                cuts = [b for b in bp(self.t, t1) if self.t + eps < b < t1 - eps]
                if cuts:
                    t1 = min(cuts)
            h = t1 - self.t
            e_in, res, _ = self.step(h)
            e_cum += e_in
            record(e_in / h, res, e_cum)
        return CooledResult(*(np.array(rec[k]) for k in ("t", "P", "Tj", "Tout", "Tf", "melt", "res", "ein")))


@dataclass
class CooledPeriodicResult:
    label: str
    peak: float  # periodic-steady-state junction peak, deg C
    trough: float
    cycles: int
    converged: bool
    T_out_min: float
    T_out_max: float
    melt_min: float  # segment-averaged coolant melt fraction, last cycle
    melt_max: float
    pump_power: float  # W
    flow: float  # m^3/s
    t: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))  # last two cycles
    T_junction: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))
    T_out: np.ndarray = field(repr=False, default_factory=lambda: np.zeros(0))

    @property
    def T_out_swing(self) -> float:
        return self.T_out_max - self.T_out_min


def default_dt(wave: SquareWave, steps_per_phase: int = 40) -> float:
    t_off = wave.period - wave.t_on
    shortest = min(wave.t_on, t_off) if t_off > 0 else wave.t_on
    return float(np.clip(shortest / steps_per_phase, 1e-3, 2.0))


def run_periodic_cooled(stack: GPUStack, plate: ColdPlate, coolant: Coolant, Q: float, wave: SquareWave,
                        T_in: float | None = None, buffer: Buffer | None = None, n_seg: int = 8,
                        tol: float = 0.05, max_cycles: int = 40, dt: float | None = None) -> CooledPeriodicResult:
    """Start from the coupled steady state at the mean power and cycle until the peak settles."""
    sim = CooledGPU(stack, plate, coolant, Q, T_in, buffer, n_seg)
    sim.set_steady(wave.mean)
    dt = dt or default_dt(wave)
    peaks: list[float] = []
    cycles: list[CooledResult] = []
    converged = False
    while len(peaks) < max_cycles:
        res = sim.run(wave, wave.period, dt)
        cycles.append(res)
        peaks.append(float(res.T_junction.max()))
        if len(peaks) >= 2 and abs(peaks[-1] - peaks[-2]) < tol:
            converged = True
            break
    last = cycles[-1]
    keep = cycles[-2:]
    melt = last.melt.mean(axis=1)
    return CooledPeriodicResult(
        label=coolant.name, peak=peaks[-1], trough=float(last.T_junction.min()), cycles=len(peaks),
        converged=converged, T_out_min=float(last.T_out.min()), T_out_max=float(last.T_out.max()),
        melt_min=float(melt.min()), melt_max=float(melt.max()),
        pump_power=plate.pumping_power(coolant, Q), flow=Q,
        t=np.concatenate([r.t for r in keep]), T_junction=np.concatenate([r.T_junction for r in keep]),
        T_out=np.concatenate([r.T_out for r in keep]))


def compare_coolants(stack: GPUStack, plate: ColdPlate, water: Coolant, slurry_: Coolant, wave: SquareWave,
                     Q: float = 25e-6, **kw) -> dict:
    """Periodic-steady-state results for water at flow Q, the slurry at the same flow, and the
    slurry at water's pumping power. dT_* = slurry peak minus water peak (negative: slurry wins)."""
    W = plate.pumping_power(water, Q)
    Q_eq = flow_for_pumping_power(plate, slurry_, W)
    out = {
        "water": run_periodic_cooled(stack, plate, water, Q, wave, **kw),
        "slurry_same_flow": run_periodic_cooled(stack, plate, slurry_, Q, wave, **kw),
        "slurry_same_pump": run_periodic_cooled(stack, plate, slurry_, Q_eq, wave, **kw),
    }
    out["dT_peak_same_flow"] = out["slurry_same_flow"].peak - out["water"].peak
    out["dT_peak_same_pump"] = out["slurry_same_pump"].peak - out["water"].peak
    return out
