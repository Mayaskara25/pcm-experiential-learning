"""Level 3b: validate the 2D enthalpy solver against Oelkers et al. 2026 measured Zth(t).

Calibrate R1 (bond) and R2 (TIM + cold plate) only on the no-melting reference, then predict the melting
cases blind. Writes results/oelkers2026_validation.csv and results/oelkers2026_*.png.
Run: .venv/bin/python scripts/validate_oelkers2026.py   (about 5-8 min with 7 workers)
"""
import csv
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pcmsim.benchmarks import (OELKERS_P_FULL, oelkers2026_conditions, oelkers2026_load,  # noqa: E402
                               oelkers2026_materials, oelkers2026_zth)

OUT = Path(__file__).resolve().parents[1] / "results"
PROD = dict(nx=16, ny=(2, 16, 16), n_steps=400)
FINE = dict(nx=32, ny=(4, 32, 32), n_steps=400)
COARSE = dict(nx=8, ny=(1, 8, 8), n_steps=120)  # settings used by tests/test_oelkers2026.py
R_BOUNDS = ([1.7e-6, 1e-6], [1e-3, 1e-2])  # R1 floor: 50 um of epoxy at 29 W/mK (manufacturer value)
HF_REF = "HeatFlux_series/heating/q_4.25Wcm2_Tf_25.0C_reference_heating.csv"
CST_REF = "ColdSideTemperature_series/heating/Tf_25.0C_reference_q_4.25Wcm2_heating.csv"
# heater-side apparatus heat capacity, J/K: the value Oelkers et al. IJHMT 2026 fitted for their 0-D model
# (not fitted here); 0 reproduces the first validation run
C_APP = float(sys.argv[sys.argv.index("--c-app") + 1]) if "--c-app" in sys.argv else 3.0
# fin-PCM contact resistance, K m^2/W: fitted on ONE melting case (HF 4.25 W/cm2) by scripts/fit_oelkers_contact.py;
# --r-c 0 gives the c_app-only run
R_C = float(sys.argv[sys.argv.index("--r-c") + 1]) if "--r-c" in sys.argv else 2e-3
SENS_CASES = {"HF q4.25": ("HF", 4.25), "HF q1.28": ("HF", 1.28), "CST Tf10.3": ("CST", 10.3)}


def run(R1, R2, Tf, P, tm, solid=(None, None), grid=PROD, **kw):
    hexa = oelkers2026_materials(*solid)[0]
    kw.setdefault("c_app", C_APP)
    kw.setdefault("r_c", R_C)
    t, z = oelkers2026_zth(R1, R2, Tf, P, hexa=hexa, **grid, **kw)
    return np.interp(np.log(tm), np.log(t), z)


def fit_ref(args):
    """Least-squares fit of (R1, R2) to a reference curve; returns dict."""
    ref, Tf, P, kw = args
    tm, zm = oelkers2026_load(ref)

    def res(p):
        return run(np.exp(p[0]), np.exp(p[1]), Tf, P, tm, **kw) - zm
    x0 = np.log([2e-5, 3e-4])
    s = least_squares(res, x0, bounds=(np.log(R_BOUNDS[0]), np.log(R_BOUNDS[1])), diff_step=1e-3)
    return dict(R1=float(np.exp(s.x[0])), R2=float(np.exp(s.x[1])), rms=float(np.sqrt(np.mean(s.fun ** 2))),
                max=float(np.abs(s.fun).max()), n=len(tm), evals=s.nfev)


def case_curves(job):
    """Model Zth at the measured times for one case; job = (file, Tf, P, R1, R2, solid, kwargs)."""
    f, Tf, P, R1, R2, solid, kw = job
    tm, zm = oelkers2026_load(f)
    return tm, zm, run(R1, R2, Tf, P, tm, solid=solid, **kw)


def metrics(tm, zm, zmod, zref_m, zref_mod):
    d_m, d_mod = zref_m - zm, zref_mod - zmod
    i_m, i_mod = int(np.argmax(d_m)), int(np.argmax(d_mod))
    r = lambda e: float(np.sqrt(np.mean(e ** 2)))  # noqa: E731
    return dict(rms_Z=r(zmod - zm), max_Z=float(np.abs(zmod - zm).max()), rms_dZ=r(d_mod - d_m),
                max_dZ=float(np.abs(d_mod - d_m).max()), peak_dZ_meas=float(d_m[i_m]), t_peak_meas=float(tm[i_m]),
                peak_dZ_model=float(d_mod[i_mod]), t_peak_model=float(tm[i_mod]),
                Zfinal_meas=float(zm[-1]), Zfinal_model=float(zmod[-1]))


def main():
    t_start = time.time()
    conds = oelkers2026_conditions()
    by_file = {c["file"]: c for c in conds}
    ref_c = {"HF": by_file[HF_REF], "CST": by_file[CST_REF]}
    cases = {"HF": [c for c in conds if c["series"] == "heat flux" and c["mode"] == "heating" and c["role"] == "condition"],
             "CST": [c for c in conds if c["series"] == "cold side temperature" and c["mode"] == "heating"
                     and c["role"] == "condition"]}
    cases["HF"].sort(key=lambda c: c["q_label_W_per_cm2"])
    cases["CST"].sort(key=lambda c: c["Tf_label_C"])
    log = {}
    with Pool(7) as pool:
        # 1-2. calibration (HF, CST; also rising-cold-side variants as a sensitivity), all in parallel
        fits_in = {"HF": (HF_REF, ref_c["HF"]["Tf_measured_C"], OELKERS_P_FULL, {}),
                   "CST": (CST_REF, ref_c["CST"]["Tf_measured_C"], OELKERS_P_FULL, {}),
                   "HF rise tau0": (HF_REF, ref_c["HF"]["Tf_measured_C"], OELKERS_P_FULL, dict(rising_T0=True)),
                   "CST rise tau0": (CST_REF, ref_c["CST"]["Tf_measured_C"], OELKERS_P_FULL, dict(rising_T0=True)),
                   "HF rise tau100": (HF_REF, ref_c["HF"]["Tf_measured_C"], OELKERS_P_FULL,
                                      dict(rising_T0=True, tau_T0=100.0)),
                   "CST rise tau100": (CST_REF, ref_c["CST"]["Tf_measured_C"], OELKERS_P_FULL,
                                       dict(rising_T0=True, tau_T0=100.0))}
        names = list(fits_in)
        fits = dict(zip(names, pool.map(fit_ref, [fits_in[k] for k in names])))
        print("fits", json.dumps(fits, indent=1), f"{time.time() - t_start:.0f} s", flush=True)
        # CST reference with the HF-calibrated resistances (checks the reassembly change)
        tm, zm = oelkers2026_load(CST_REF)
        z = run(fits["HF"]["R1"], fits["HF"]["R2"], ref_c["CST"]["Tf_measured_C"], OELKERS_P_FULL, tm)
        fits["CST with HF R"] = dict(rms=float(np.sqrt(np.mean((z - zm) ** 2))), max=float(np.abs(z - zm).max()))

        # 3. blind predictions of all melting cases, with the series' own fitted R
        jobs, tags = [], []
        for s in ("HF", "CST"):
            R1, R2 = fits[s]["R1"], fits[s]["R2"]
            jobs.append((ref_c[s]["file"], ref_c[s]["Tf_measured_C"], OELKERS_P_FULL, R1, R2, (None, None), {}))
            tags.append((s, "ref"))
            for c in cases[s]:
                jobs.append((c["file"], c["Tf_measured_C"], c["power_W"], R1, R2, (None, None), {}))
                tags.append((s, c))
        out = pool.map(case_curves, jobs)
        curves = {}  # (series, case_key) -> (tm, zm, zmod)
        rows = []
        refcv = {}
        for (s, c), (tm, zm, zmod) in zip(tags, out):
            if c == "ref":
                refcv[s] = (tm, zm, zmod)
        for (s, c), (tm, zm, zmod) in zip(tags, out):
            if c == "ref":
                continue
            rt, rz, rmod = refcv[s]
            zr_m, zr_mod = np.interp(tm, rt, rz), np.interp(tm, rt, rmod)
            key = c["q_label_W_per_cm2"] if s == "HF" else c["Tf_label_C"]
            m = metrics(tm, zm, zmod, zr_m, zr_mod)
            curves[(s, key)] = (tm, zm, zmod, zr_m, zr_mod)
            rows.append(dict(variant="blind", series=s, case=key, Tf=c["Tf_measured_C"], power_W=c["power_W"], **m))
        for s in ("HF", "CST"):  # reference rows (calibration)
            tm, zm, zmod = refcv[s]
            rows.insert(0, dict(variant="fit", series=s, case="ref", Tf=ref_c[s]["Tf_measured_C"], power_W=OELKERS_P_FULL,
                                rms_Z=fits[s]["rms"], max_Z=fits[s]["max"], Zfinal_meas=float(zm[-1]),
                                Zfinal_model=float(zmod[-1]), R1=fits[s]["R1"], R2=fits[s]["R2"]))
        print(f"blind done {time.time() - t_start:.0f} s", flush=True)

        # 4. sensitivity: solid k, cp on 3 representative cases (model reference unaffected: all liquid)
        def case_of(s, key):
            for c in cases[s]:
                if (c["q_label_W_per_cm2"] if s == "HF" else c["Tf_label_C"]) == key:
                    return c
        sens_jobs, sens_tags = [], []
        for ks in (0.143, 0.25, 0.35):
            for cps in (1800.0, 2210.0):
                for name, (s, key) in SENS_CASES.items():
                    c = case_of(s, key)
                    sens_jobs.append((c["file"], c["Tf_measured_C"], c["power_W"], fits[s]["R1"], fits[s]["R2"],
                                      (ks, cps), {}))
                    sens_tags.append((f"solid k={ks} cp={cps:g}", name, s, key, c))
        # rising cold side (own refit) on the same cases
        for tag, kw in (("T0 rise tau=0", dict(rising_T0=True)), ("T0 rise tau=100 s", dict(rising_T0=True, tau_T0=100.0))):
            suffix = " rise tau0" if kw.get("tau_T0") is None else " rise tau100"
            for name, (s, key) in SENS_CASES.items():
                c = case_of(s, key)
                f = fits[s + suffix]
                sens_jobs.append((c["file"], c["Tf_measured_C"], c["power_W"], f["R1"], f["R2"], (None, None), kw))
                sens_tags.append((tag, name, s, key, c))
        for s in ("HF", "CST"):  # model references for the rising-T0 variants
            for suffix, kw in ((" rise tau0", dict(rising_T0=True)), (" rise tau100", dict(rising_T0=True, tau_T0=100.0))):
                f = fits[s + suffix]
                sens_jobs.append((ref_c[s]["file"], ref_c[s]["Tf_measured_C"], OELKERS_P_FULL, f["R1"], f["R2"],
                                  (None, None), kw))
                sens_tags.append((("T0 rise tau=0" if kw.get("tau_T0") is None else "T0 rise tau=100 s"),
                                  "ref", s, None, None))
        sens_out = pool.map(case_curves, sens_jobs)
        sens_ref = {(t[0], t[2]): o for t, o in zip(sens_tags, sens_out) if t[1] == "ref"}
        for (variant, name, s, key, c), (tm, zm, zmod) in zip(sens_tags, sens_out):
            if name == "ref":
                continue
            rt, rz, rmod = refcv[s]
            if variant.startswith("T0"):
                rmod = sens_ref[(variant, s)][2]
            zr_m, zr_mod = np.interp(tm, rt, rz), np.interp(tm, rt, rmod)
            m = metrics(tm, zm, zmod, zr_m, zr_mod)
            rows.append(dict(variant=variant, series=s, case=key, Tf=c["Tf_measured_C"], power_W=c["power_W"], **m))
        print(f"sensitivity done {time.time() - t_start:.0f} s", flush=True)

        # 5. grid / step checks on the reference with the HF fit (production vs doubled cells, doubled steps, coarse test grid)
        R1, R2 = fits["HF"]["R1"], fits["HF"]["R2"]
        tt = np.array([0.5, 2.0, 10.0, 100.0, 1000.0, 3500.0])
        Tf0 = ref_c["HF"]["Tf_measured_C"]
        grids = {"production": PROD, "doubled cells": FINE, "800 steps": dict(PROD, n_steps=800), "test (coarse)": COARSE}
        gres = pool.starmap(case_curves_grid, [(R1, R2, Tf0, tt, g) for g in grids.values()])
        grid_check = {k: v for k, v in zip(grids, gres)}
        # same check on a melting case (HF q=4.25, Tf=17.1)
        cm = case_of("HF", 4.25)
        gres_m = pool.starmap(case_curves_grid, [(R1, R2, cm["Tf_measured_C"], tt, g, cm["power_W"]) for g in grids.values()])
        grid_check_melt = {k: v for k, v in zip(grids, gres_m)}

    # outputs ---------------------------------------------------------------------------------------------
    cols = ["variant", "series", "case", "Tf", "power_W", "rms_Z", "max_Z", "rms_dZ", "max_dZ", "peak_dZ_meas",
            "t_peak_meas", "peak_dZ_model", "t_peak_model", "Zfinal_meas", "Zfinal_model", "R1", "R2"]
    with open(OUT / "oelkers2026_validation.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols, restval="", extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    plots(curves, refcv, fits, rows)
    summary = dict(fits=fits, grid_check={k: v.tolist() for k, v in grid_check.items()}, tt=tt.tolist(),
                   grid_check_melt={k: v.tolist() for k, v in grid_check_melt.items()}, runtime_s=time.time() - t_start)
    (OUT / "oelkers2026_summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    print_table(rows)


def case_curves_grid(R1, R2, Tf, tt, grid, P=OELKERS_P_FULL):
    return run(R1, R2, Tf, P, tt, grid=grid)


def print_table(rows):
    for r in rows:
        print(" ".join(f"{r.get(k, ''):>9.4g}" if isinstance(r.get(k), float) else f"{str(r.get(k, '')):>12}"
                       for k in ("variant", "series", "case", "rms_Z", "max_Z", "rms_dZ", "max_dZ", "peak_dZ_meas",
                                 "t_peak_meas", "peak_dZ_model", "t_peak_model", "Zfinal_meas", "Zfinal_model")))


def plots(curves, refcv, fits, rows):
    panels = [("HF", None), ("HF", 4.25), ("HF", 1.28), ("CST", 10.3)]
    fig, axs = plt.subplots(2, 2, figsize=(10, 7), sharex=True)
    for ax, (s, key) in zip(axs.ravel(), panels):
        if key is None:
            tm, zm, zmod = refcv[s]
            ttl = f"HF-series reference, Tf=25 C (calibration: RMS {fits[s]['rms']:.3f} K/W)"
        else:
            tm, zm, zmod, _, _ = curves[(s, key)]
            ttl = (f"HF q={key} W/cm2, Tf=17.1 C" if s == "HF" else f"CST series, Tf={key} C") + " (blind)"
        ax.semilogx(tm, zm, "k", lw=1.5, label="measured")
        ax.semilogx(tm, zmod, "C3", lw=1.5, label="model")
        ax.set_title(ttl, fontsize=9)
        ax.set_ylabel("Zth (K/W)")
        ax.grid(alpha=0.3, which="both")
    for ax in axs[1]:
        ax.set_xlabel("t (s)")
    axs[0, 0].legend()
    fig.tight_layout()
    fig.savefig(OUT / "oelkers2026_zth.png", dpi=130)
    plt.close(fig)

    fig, axs = plt.subplots(1, 3, figsize=(13, 4), sharey=True)
    for ax, (s, key) in zip(axs, panels[1:]):
        tm, zm, zmod, zr_m, zr_mod = curves[(s, key)]
        ax.semilogx(tm, zr_m - zm, "k", lw=1.5, label="measured")
        ax.semilogx(tm, zr_mod - zmod, "C3", lw=1.5, label="model")
        ax.set_title((f"HF q={key} W/cm2" if s == "HF" else f"CST Tf={key} C"), fontsize=9)
        ax.set_xlabel("t (s)")
        ax.grid(alpha=0.3, which="both")
    axs[0].set_ylabel("suppression dZth = Zref - Zth (K/W)")
    axs[0].legend()
    fig.tight_layout()
    fig.savefig(OUT / "oelkers2026_suppression.png", dpi=130)
    plt.close(fig)

    blind = [r for r in rows if r["variant"] == "blind"]
    fig, axs = plt.subplots(1, 2, figsize=(12, 4))
    for ax, s, lab in zip(axs, ("HF", "CST"), ("q (W/cm2), Tf=17.1 C", "Tf (C), q=4.25 W/cm2")):
        rs = [r for r in blind if r["series"] == s]
        x = np.arange(len(rs))
        ax.bar(x - 0.2, [r["rms_Z"] for r in rs], 0.4, label="RMS Zth error")
        ax.bar(x + 0.2, [r["rms_dZ"] for r in rs], 0.4, label="RMS suppression error")
        ax.set_xticks(x, [f"{r['case']:g}" for r in rs], rotation=60)
        ax.set_xlabel(lab)
        ax.set_ylabel("K/W")
        ax.grid(alpha=0.3, axis="y")
    axs[0].legend()
    fig.tight_layout()
    fig.savefig(OUT / "oelkers2026_errors.png", dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    main()
