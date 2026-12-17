"""Fit the fin-PCM contact resistance r_c for the Oelkers et al. 2026 case.

    python scripts/fit_oelkers_contact.py

c_app = 3 J/K (from Oelkers et al. IJHMT 2026) and fill = 1 throughout. For each r_c on a grid: refit R1, R2 on the
no-melting HeatFlux reference, then score the suppression dZth(t) on ONE melting case (q = 4.25 W/cm2, Tf 17.1 C).
Then refine r_c by a 1D bounded minimisation. The best value is used blind on every other case by
scripts/validate_oelkers2026.py --r-c. Coarse grid (within 2 % of production). Writes results/oelkers2026_contactfit.csv.
"""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares, minimize_scalar

from pcmsim.benchmarks import oelkers2026_load, oelkers2026_zth

OUT = Path(__file__).resolve().parents[1] / "results" / "oelkers2026_contactfit.csv"
GRID = dict(nx=8, ny=(1, 8, 8), n_steps=150)
REF = ("HeatFlux_series/heating/q_4.25Wcm2_Tf_25.0C_reference_heating.csv", 24.998)
MELT = ("HeatFlux_series/heating/q_4.25Wcm2_Tf_17.1C_heating.csv", 17.129)
P, C_APP = 27.424, 3.0
# hexadecane half-gap alone is about 0.09 mm / 0.143 W/mK = 6.4e-4 K m^2/W, so scan around that
R_CS = [0.0, 1e-4, 3e-4, 1e-3, 2e-3, 4e-3, 8e-3, 1.6e-2, 3.2e-2]


def zth_at(tm, R1, R2, Tf, r_c):
    t, z = oelkers2026_zth(R1, R2, Tf, P, c_app=C_APP, r_c=r_c, **GRID)
    return np.interp(np.log(tm), np.log(t), z)


def score(r_c):
    tr, zr = oelkers2026_load(REF[0])
    fit = least_squares(lambda p: zth_at(tr, *np.exp(p), REF[1], r_c) - zr, np.log([2e-5, 3e-4]),
                        bounds=(np.log([1.7e-6, 1e-6]), np.log([1e-3, 1e-2])), diff_step=1e-3)
    R1, R2 = np.exp(fit.x)
    tm, zm = oelkers2026_load(MELT[0])
    n = min(len(tm), len(tr))
    dz_meas = zr[:n] - zm[:n]
    dz_mod = zth_at(tm[:n], R1, R2, REF[1], r_c) - zth_at(tm[:n], R1, R2, MELT[1], r_c)
    i_m, i_p = np.argmax(dz_meas), np.argmax(dz_mod)
    return dict(r_c=r_c, R1=R1, R2=R2, ref_rms=float(np.sqrt(np.mean(fit.fun**2))),
                dz_rms=float(np.sqrt(np.mean((dz_mod - dz_meas) ** 2))),
                peak_meas=float(dz_meas[i_m]), t_meas=float(tm[i_m]), peak_mod=float(dz_mod[i_p]), t_mod=float(tm[i_p]))


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=7) as pool:
        rows = list(pool.map(score, R_CS))
    best = min(rows, key=lambda r: r["dz_rms"])
    i = R_CS.index(best["r_c"])
    lo, hi = R_CS[max(i - 1, 0)], R_CS[min(i + 1, len(R_CS) - 1)]
    if hi > lo:
        res = minimize_scalar(lambda x: score(x)["dz_rms"], bounds=(lo, hi), method="bounded", options=dict(xatol=2e-5))
        rows.append(score(float(res.x)))
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{'r_c':>8} {'R1':>9} {'R2':>9} {'ref rms':>8} {'dZ rms':>7} {'peak meas/mod':>14} {'t meas/mod':>11}")
    for r in rows:
        print(f"{r['r_c']:8.1e} {r['R1']:9.2e} {r['R2']:9.2e} {r['ref_rms']:8.3f} {r['dz_rms']:7.3f} "
              f"{r['peak_meas']:6.3f}/{r['peak_mod']:6.3f} {r['t_meas']:5.1f}/{r['t_mod']:5.1f}")
