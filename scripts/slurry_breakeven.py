"""Break-even Nu enhancement for a phase-change slurry vs water at equal pumping power.

    python scripts/slurry_breakeven.py

For each particle fraction phi_p, latent utilisation eta and square-wave period,
finds by bisection the Coolant.nu_factor at which the slurry's periodic-steady-state
peak junction temperature equals water's (dT_peak = 0), at water's pumping power.
Also reports dT_peak at nu_factor 1, 1.5, 2 and the constant-700 W junction
temperature difference at nu_factor 1 (loss from lower h before any transient benefit).

Assumptions as in compare_coolants.py: 800 mm^2 die, no buffer layer, 50 channels
0.3 x 2 mm x 28 mm with Shah & London laminar Nu and Poiseuille number, fin efficiency
0.8, water at 1.5 L/min, 35 deg C inlet, particles rho 900, cp 2000, k 0.2, L 180 kJ/kg.
The melt band sits inside the idle/burst outlet window computed at each slurry's own
flow, cp and mass flow (15 % margin each side). Square wave 150 / 700 W, duty 0.3.
nu_factor is a placeholder for near-wall melting enhancement, not a validated value.
Writes results/slurry_breakeven.csv and results/slurry_breakeven.png.
"""
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from itertools import product
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import brentq

from pcmsim.cases import GPUStack
from pcmsim.materials import load_library
from pcmsim.coolant import WATER, ColdPlate, mpcm_particle, CooledGPU, flow_for_pumping_power, run_periodic_cooled, slurry
from pcmsim.workloads import SquareWave

OUT = Path(__file__).resolve().parents[1] / "results"
STACK = GPUStack()
PLATE = ColdPlate(n_channels=50, w_c=0.3e-3, h_c=2e-3, length=28e-3)
Q_WATER = 1.5e-3 / 60  # m^3/s
P_IDLE, P_BURST, DUTY = 150.0, 700.0, 0.3
PHIS, ETAS, PERIODS = (0.05, 0.10, 0.20), (0.5, 1.0), (1.0, 10.0)
NU_FIXED = (1.0, 1.5, 2.0)
NU_BRACKET = (0.5, 8.0)
NU_XTOL = 0.01
N_SEG = 4
# microcapsules with a Rubitherm RT35HC core (datasheet L, rho, cp); shell and core fraction assumed
PARTICLE = mpcm_particle(load_library()["rt35hc"])
PER = dict(n_seg=N_SEG, tol=0.02)


def melt_band(coolant_sensible, Q):
    """Band inside the idle/burst outlet window of this coolant at flow Q."""
    m_dot = coolant_sensible.rho * Q
    T_idle = STACK.T_coolant + P_IDLE / (m_dot * coolant_sensible.cp)
    T_burst = STACK.T_coolant + P_BURST / (m_dot * coolant_sensible.cp)
    margin = 0.15 * (T_burst - T_idle)
    return T_idle + margin, T_burst - margin


def make_slurry(phi, eta, nu_factor):
    base = slurry(phi, T_s=0.0, T_l=0.0, eta=0.0, **PARTICLE)  # sensible properties only
    Q = flow_for_pumping_power(PLATE, base, PLATE.pumping_power(WATER, Q_WATER))
    T_s, T_l = melt_band(base, Q)
    sl = slurry(phi, T_s=T_s, T_l=T_l, eta=eta, **PARTICLE)
    return replace(sl, nu_factor=nu_factor), Q


def peak_dT(phi, eta, period, nu_factor, water_peak):
    sl, Q = make_slurry(phi, eta, nu_factor)
    wave = SquareWave(P_IDLE, P_BURST, period, DUTY)
    r = run_periodic_cooled(STACK, PLATE, sl, Q, wave, **PER)
    return r.peak - water_peak


def water_peak(period):
    wave = SquareWave(P_IDLE, P_BURST, period, DUTY)
    return run_periodic_cooled(STACK, PLATE, WATER, Q_WATER, wave, **PER).peak


def steady_dT_junction(phi, eta):
    out = []
    for coolant, Q in ((WATER, Q_WATER), make_slurry(phi, eta, 1.0)):
        sim = CooledGPU(STACK, PLATE, coolant, Q, n_seg=N_SEG)
        sim.set_steady(P_BURST)
        out.append(sim._junction())
    return out[1] - out[0]


def case(args):
    phi, eta, period, wp = args
    f = lambda nu: peak_dT(phi, eta, period, nu, wp)
    d = {nu: f(nu) for nu in NU_FIXED}
    lo, hi = NU_BRACKET
    if d[NU_FIXED[0]] <= 0:
        be = brentq(f, lo, 1.0, xtol=NU_XTOL) if f(lo) > 0 else float("nan")
    else:
        be = brentq(f, 1.0, hi, xtol=NU_XTOL) if f(hi) < 0 else float("nan")
    return dict(phi_p=phi, eta=eta, period_s=period, breakeven_nu_factor=be,
                dT_nu1=d[1.0], dT_nu1p5=d[1.5], dT_nu2=d[2.0], steady_700W_dT_nu1=steady_dT_junction(phi, eta))


def main():
    t0 = time.time()
    nu_plate = PLATE.nu_value
    print(f"Plate (Shah & London): aspect {PLATE.aspect:.3f}, Nu {nu_plate:.2f}, f Re {PLATE.poiseuille_value:.1f}")
    print(f"Water at {Q_WATER * 6e4:.1f} L/min: Re = {PLATE.reynolds(WATER, Q_WATER):.0f}, "
          f"h_eff = {PLATE.h_eff(WATER, STACK.die_area):.0f} W/m2K, pump = {PLATE.pumping_power(WATER, Q_WATER) * 1e3:.1f} mW")
    print(f"n_seg = {N_SEG}, periodic tol = {PER['tol']} K, bisection xtol = {NU_XTOL}\n")
    workers = max(1, (os.cpu_count() or 2) - 1)
    with ProcessPoolExecutor(workers) as ex:
        wp = dict(zip(PERIODS, ex.map(water_peak, PERIODS)))
        jobs = [(phi, eta, per, wp[per]) for phi, eta, per in product(PHIS, ETAS, PERIODS)]
        rows = list(ex.map(case, jobs))
    for per in PERIODS:
        print(f"water peak, period {per:g} s: {wp[per]:.2f} C")
    print()
    hdr = f"{'phi_p':>5} {'eta':>4} {'period':>6} {'be nu_f':>8} {'dT@1':>7} {'dT@1.5':>7} {'dT@2':>7} {'steady dT 700W':>15}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        print(f"{r['phi_p']:5.2f} {r['eta']:4.1f} {r['period_s']:6g} {r['breakeven_nu_factor']:8.3f} {r['dT_nu1']:+7.2f} "
              f"{r['dT_nu1p5']:+7.2f} {r['dT_nu2']:+7.2f} {r['steady_700W_dT_nu1']:+15.2f}")

    OUT.mkdir(exist_ok=True)
    with open(OUT / "slurry_breakeven.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    fig, ax = plt.subplots(figsize=(7, 4.5), constrained_layout=True)
    for eta, per in product(ETAS, PERIODS):
        sel = [r for r in rows if r["eta"] == eta and r["period_s"] == per]
        ax.plot([r["phi_p"] for r in sel], [r["breakeven_nu_factor"] for r in sel], "o-" if per == 1.0 else "s--",
                label=f"eta {eta:g}, period {per:g} s")
    ax.axhline(1.0, color="k", lw=0.8, ls=":")
    ax.set_xlabel("particle volume fraction phi_p")
    ax.set_ylabel("break-even Nu enhancement factor")
    ax.set_title("Nu factor for slurry to match water peak T (equal pumping power)")
    ax.legend()
    fig.savefig(OUT / "slurry_breakeven.png", dpi=150)
    print(f"\nwrote {OUT / 'slurry_breakeven.csv'} and .png; runtime {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
