"""Fit the PCM fill fraction, tip film thickness and apparatus heat capacity for the Oelkers et al. 2026 case.

    python scripts/fit_oelkers_fill.py

For each (fill, film, c_app) on a grid: refit R1, R2 on the no-melting reference (HeatFlux series), then score
the RMS error of the suppression dZth(t) on ONE melting case (q = 4.25 W/cm2, Tf 17.1 C). The best pair is
then used blind on every other melting case by scripts/validate_oelkers2026.py (--fill, --film).
Coarse grid (within 2 % of production, docs/validation.md). Writes results/oelkers2026_fillfit.csv.
"""
import csv
import itertools
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from pcmsim.benchmarks import oelkers2026_load, oelkers2026_zth

OUT = Path(__file__).resolve().parents[1] / "results" / "oelkers2026_fillfit_capp.csv"
GRID = dict(nx=8, ny=(1, 8, 8), n_steps=150)
REF = ("HeatFlux_series/heating/q_4.25Wcm2_Tf_25.0C_reference_heating.csv", 24.998)
MELT = ("HeatFlux_series/heating/q_4.25Wcm2_Tf_17.1C_heating.csv", 17.129)
P = 27.424
# first run (fill x film, c_app 0): fill fixes the peak size, not its timing; film > 25 um breaks the reference fit.
# The IJHMT 2026 paper fitted c_app = 3 J/K for their 0-D model, so scan it here with the gap full or nearly full.
FILLS = [0.7, 0.85, 1.0]
FILMS = [0.0]
C_APPS = [0.0, 1.5, 3.0, 4.5, 6.0]


def zth_at(tm, R1, R2, Tf, fill, film, c_app):
    t, z = oelkers2026_zth(R1, R2, Tf, P, fill=fill, film=film, c_app=c_app, **GRID)
    return np.interp(np.log(tm), np.log(t), z)


def score(combo):
    fill, film, c_app = combo
    tr, zr = oelkers2026_load(REF[0])
    fit = least_squares(lambda p: zth_at(tr, *np.exp(p), REF[1], fill, film, c_app) - zr, np.log([2e-5, 3e-4]),
                        bounds=(np.log([1.7e-6, 1e-6]), np.log([1e-3, 1e-2])), diff_step=1e-3)
    R1, R2 = np.exp(fit.x)
    tm, zm = oelkers2026_load(MELT[0])
    n = min(len(tm), len(tr))
    dz_meas = zr[:n] - zm[:n]
    dz_mod = zth_at(tm[:n], R1, R2, REF[1], fill, film, c_app) - zth_at(tm[:n], R1, R2, MELT[1], fill, film, c_app)
    i_m, i_p = np.argmax(dz_meas), np.argmax(dz_mod)
    return dict(fill=fill, film_um=film * 1e6, c_app=c_app, R1=R1, R2=R2, ref_rms=float(np.sqrt(np.mean(fit.fun**2))),
                dz_rms=float(np.sqrt(np.mean((dz_mod - dz_meas) ** 2))),
                peak_meas=float(dz_meas[i_m]), t_meas=float(tm[i_m]), peak_mod=float(dz_mod[i_p]), t_mod=float(tm[i_p]))


if __name__ == "__main__":
    with ProcessPoolExecutor(max_workers=7) as pool:
        rows = list(pool.map(score, itertools.product(FILLS, FILMS, C_APPS)))
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    rows.sort(key=lambda r: r["dz_rms"])
    print(f"{'fill':>5} {'film um':>7} {'C J/K':>5} {'R1':>9} {'R2':>9} {'ref rms':>8} {'dZ rms':>7} {'peak meas/mod':>14} {'t meas/mod':>11}")
    for r in rows:
        print(f"{r['fill']:5.2f} {r['film_um']:7.0f} {r['c_app']:5.1f} {r['R1']:9.2e} {r['R2']:9.2e} {r['ref_rms']:8.3f} {r['dz_rms']:7.3f} "
              f"{r['peak_meas']:6.3f}/{r['peak_mod']:6.3f} {r['t_meas']:5.1f}/{r['t_mod']:5.1f}")
