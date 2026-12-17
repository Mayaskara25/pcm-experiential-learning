"""Check Hoe et al. 2022's closed-form optimal metal fraction, then show where it fails under repeated pulses.

    python scripts/hoe2022_check.py

Hoe, Barako, Tamraparni, Zhang, Elwany, Felts, Shamberger, "Objective oriented phase change material composite heat
sink design", Appl. Therm. Eng. 209 (2022) 118235, doi:10.1016/j.applthermaleng.2022.118235 (NSF PAR 10344206).
Cartesian, applied heat flux q0, objective: minimum heated-face temperature at t' (their Sec. 3.3.1). Homogeneous
composite with parallel k (Eq. 4), quasi-steady melt front, start at T_m, single melt:
  rate limited    phi_opt = (k_m - 2 k_p) / (2 (k_m - k_p))        (Eq. 17)
  volume limited  phi_opt = 1 - q0 t' / (y_f L_v,PCM)               (Eq. 19)
  optimum = the lower of the two (Sec. 3.1.1); phi is the METAL volume fraction.

A. Single melt, their materials (octadecane / AlSi12, Table 1), 5 mm, 7.3 W/cm2 (their experimental flux), our 1D
   enthalpy solver from T_m, adiabatic far side: numerical optimum of T(t') over phi vs the formula, t' = 2..10 s.
B. Repeated pulses: Singh et al. 2021 (n-eicosane / Cu, same effective medium) 10 ON/OFF cycles, full and reduced
   OFF-time. Hoe's single-melt optimum vs the cyclic optimum from the same solver.
Writes results/hoe2022_check.csv and .png.
"""
import csv
import itertools
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pcmsim.benchmarks import COPPER as SINGH_CU, EICOSANE, ENERGY, AREA, singh2021_peaks
from pcmsim.grid import Layer, stack_grid
from pcmsim.materials import Material, composite, solid
from pcmsim.solver import HeatSource, Model

OUT = Path(__file__).resolve().parents[1] / "results"
OCTADECANE = Material("octadecane (Hoe 2022)", rho=712, cp_s=2200, cp_l=2200, k_s=0.36, k_l=0.15,
                      L=1.74e8 / 712, T_s=27.95, T_l=28.05)
ALSI12 = solid("AlSi12 (Hoe 2022)", 2700, 900, 80)
Q0, YF = 7.3e4, 5e-3  # W/m2, m
T_PRIMES = (2.0, 4.0, 6.0, 8.0, 10.0)
PHIS_A = np.round(np.arange(0.05, 0.96, 0.025), 3)
PHIS_B = np.round(np.arange(0.0, 0.951, 0.05), 3)  # PCM fraction for the Singh cases


def hoe_phi(k_m, k_p, q0, t, yf, Lv):
    rate = (k_m - 2 * k_p) / (2 * (k_m - k_p))
    vol = 1 - q0 * t / (yf * Lv)
    return min(rate, vol), rate, vol


def face_T_single(args):
    """Heated-face temperature at t' for metal fraction phi (A)."""
    phi, t_end = args
    m = composite(OCTADECANE, ALSI12, phi, k_model="parallel")
    n = 400
    grid = stack_grid(1e-3, 1, [Layer(m, YF, n)], depth=1e-3)
    # solid at the bottom of the (0.1 K) melting band, i.e. at T_m as Hoe assume; 1 mm x 1 mm face
    model = Model(grid, [], [HeatSource(lambda t: Q0 * 1e-6, "bottom")], T0=OCTADECANE.T_s)
    for _ in range(400):
        model.step(t_end / 400)
    k = model.props.conductivity(model.liquid_fraction())[0]
    return float(model.T[0] + Q0 * (YF / n / 2) / k)


def cyclic(args):
    h, t_on, off, phi_pcm = args
    return max(singh2021_peaks(h, phi_pcm, t_on, off_fraction=off))


def main():
    rows = []
    # --- A ---
    jobs = list(itertools.product(PHIS_A, T_PRIMES))
    with ProcessPoolExecutor(max_workers=7) as pool:
        TA = dict(zip(jobs, pool.map(face_T_single, jobs)))
    Lv = OCTADECANE.rho * OCTADECANE.L
    print("A. single melt, octadecane/AlSi12, 5 mm, 7.3 W/cm2 (metal fraction)")
    print(" t'   Hoe(rate)  Hoe(vol)  Hoe opt   ours opt   T(ours opt)  T(at Hoe opt)")
    curvesA = {}
    for t in T_PRIMES:
        Ts = np.array([TA[(p, t)] for p in PHIS_A])
        i = int(np.argmin(Ts))
        h, rate, vol = hoe_phi(ALSI12.k_s, OCTADECANE.k_l, Q0, t, YF, Lv)
        T_h = float(np.interp(h, PHIS_A, Ts))
        curvesA[t] = Ts
        print(f"{t:4.0f}   {rate:7.3f}   {vol:7.3f}   {h:7.3f}   {PHIS_A[i]:7.3f}   {Ts[i]:9.2f}   {T_h:9.2f}")
        rows.append(dict(part="A", case=f"t'={t:g}s", hoe_rate=rate, hoe_vol=vol, hoe_opt=h, ours_opt=float(PHIS_A[i]),
                         T_ours_opt=float(Ts[i]), T_at_hoe=T_h))
    # --- B ---
    cases = [(h, t_on, off) for h in (2.5, 10.0) for t_on in (10.0, 2.0) for off in (1.0, 0.75, 0.5)]
    jobs = [c + (p,) for c in cases for p in PHIS_B]
    with ProcessPoolExecutor(max_workers=7) as pool:
        TB = dict(zip(jobs, pool.map(cyclic, jobs)))
    Lv = EICOSANE.rho * EICOSANE.L
    print("\nB. Singh 2021 cases, 10 cycles (PCM fraction = 1 - metal fraction)")
    print(" l(mm) t_on off   Hoe PCM   ours PCM   T(ours)  T(at Hoe)  penalty K")
    curvesB = {}
    for c in cases:
        h, t_on, off = c
        Ts = np.array([TB[c + (p,)] for p in PHIS_B])
        i = int(np.argmin(Ts))
        q0 = ENERGY[h] / AREA / t_on
        hm, rate, vol = hoe_phi(SINGH_CU.k_s, EICOSANE.k_l, q0, t_on, h * 1e-3, Lv)
        hp = 1 - hm
        T_h = float(np.interp(hp, PHIS_B, Ts))
        curvesB[c] = Ts
        print(f"{h:5.1f} {t_on:4.0f} {off:4.2f}   {hp:7.2f}   {PHIS_B[i]:7.2f}   {Ts[i]:7.2f}   {T_h:7.2f}   {T_h - Ts[i]:+6.2f}")
        rows.append(dict(part="B", case=f"l={h:g}mm t_on={t_on:g}s off={off:g}", hoe_rate=rate, hoe_vol=vol,
                         hoe_opt=hm, ours_opt=float(1 - PHIS_B[i]), T_ours_opt=float(Ts[i]), T_at_hoe=T_h))
    OUT.mkdir(exist_ok=True)
    with open(OUT / "hoe2022_check.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    fig, ax = plt.subplots(1, 2, figsize=(7, 2.6))
    for t, Ts in curvesA.items():
        l, = ax[0].plot(PHIS_A, Ts, lw=0.9, label=f"t' = {t:g} s")
        h = hoe_phi(ALSI12.k_s, OCTADECANE.k_l, Q0, t, YF, OCTADECANE.rho * OCTADECANE.L)[0]
        ax[0].plot([h], [np.interp(h, PHIS_A, Ts)], "v", color=l.get_color(), ms=5)
    ax[0].set(xlabel="metal volume fraction", ylabel="heated-face T at t' (°C)",
              title="(a) single melt (▼ Hoe 2022)", ylim=(28, 56))
    ax[0].legend(fontsize=6)
    for c, Ts in curvesB.items():
        if c[0] != 10.0:
            continue
        ax[1].plot(1 - PHIS_B, Ts, lw=0.9, label=f"t_on {c[1]:g} s, OFF {c[2]:.0%}")
    ax[1].axvline(0.5, color="k", lw=0.6, ls=":")
    ax[1].text(0.51, ax[1].get_ylim()[1], " Hoe", va="top", fontsize=6)
    ax[1].set(xlabel="metal volume fraction", ylabel="max base T, 10 cycles (°C)",
              title="(b) 10 pulses, Singh 2021, 10 mm")
    ax[1].legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(OUT / "hoe2022_check.png", dpi=150)
    fig.savefig(Path(__file__).resolve().parents[1] / "paper" / "figs" / "hoe2022_check.pdf")


if __name__ == "__main__":
    main()
