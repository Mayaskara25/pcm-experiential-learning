"""Figures and headline numbers for the paper, from the results/ CSVs and data/.

    python paper/make_figures.py

Needs: results/n1_tm_map.csv, results/n1_real_materials.csv, results/slurry_breakeven.csv,
results/loop_buffer.csv, results/llm_trace_datacenter.csv, results/oelkers2026_validation.csv,
results/gtx1650_llm_summary.json, data/benchmarks/singh2021/*, data/traces/llm_bursts.csv.
Writes paper/figs/*.pdf and paper/numbers.json.
"""
import csv
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pcmsim.laptop import LaptopParams, load_gpu_trace, simulate

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "paper" / "figs"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8, "legend.fontsize": 7, "figure.dpi": 150,
                     "font.family": "serif"})
COL = 3.5  # one IEEE column, inches
NUM = {}


def rows(path, comment=False):
    with open(path, newline="") as f:
        lines = [l for l in f if not (comment and l.startswith("#"))]
    return list(csv.DictReader(lines))


def fnum(r, k):
    return float(r[k])


# --- Fig. 1: validation -------------------------------------------------------------
def fig_validation():
    fig, ax = plt.subplots(1, 3, figsize=(2 * COL, 2.1))
    # (a) Singh parity: Fig. 9 from the validation log table, Fig. 11 from the CSVs
    txt = (ROOT / "docs/validation.md").read_text()
    f9 = [(float(m.group(1)), float(m.group(2))) for m in
          re.finditer(r"^\s+\d+\s+[\d.]+\s+[\d.]+\s+([\d.]+)\s+([\d.]+)\s+[+-][\d.]+", txt, re.M)]
    ref = {(fnum(r, "height_mm"), fnum(r, "off_fraction"), fnum(r, "phi_pcm")): fnum(r, "T_max_C")
           for r in rows(ROOT / "data/benchmarks/singh2021/fig11_by_eye.csv", comment=True)}
    ours = {(fnum(r, "height_mm"), fnum(r, "off_fraction"), fnum(r, "phi_pcm")): fnum(r, "T_max_C")
            for r in rows(ROOT / "data/benchmarks/singh2021/fig11_ours.csv")}
    f11 = [(ref[k], ours[k]) for k in ref]
    a = ax[0]
    a.plot(*zip(*f9), "o", ms=3, mfc="none", label=f"Fig. 9 ({len(f9)})")
    a.plot(*zip(*f11), "s", ms=2.5, mfc="none", label=f"Fig. 11 ({len(f11)})")
    lo, hi = 35, 80
    a.plot([lo, hi], [lo, hi], "k-", lw=0.5)
    a.set(xlim=(lo, hi), ylim=(lo, hi), xlabel="Singh et al. 2021 (°C)", ylabel="this model (°C)",
          title="(a) code-to-code")
    a.legend(loc="upper left")
    NUM["singh_fig9_mean"] = float(np.mean([abs(p - o) for p, o in f9]))
    NUM["singh_fig11_mean"] = float(np.mean([abs(p - o) for p, o in f11]))
    # (b) Oelkers HeatFlux: suppression peak, measured vs model (blind)
    rr = [r for r in rows(RES / "oelkers2026_validation.csv") if r["variant"] == "blind" and r["series"] == "HF"]
    q = [float(r["case"]) for r in rr]
    a = ax[1]
    a.plot(q, [fnum(r, "peak_dZ_meas") for r in rr], "ko", ms=3, label="measured")
    a.plot(q, [fnum(r, "peak_dZ_model") for r in rr], "r^", ms=3, mfc="none", label="model (blind)")
    a.set(xlabel="heat flux (W cm$^{-2}$)", ylabel="peak $Z_{th}$ suppression (K W$^{-1}$)",
          title="(b) Oelkers et al. 2026 data")
    a.axvline(4.25, color="0.7", lw=0.6, ls=":")
    a.text(4.15, 0.36, "fit\ncase", ha="right", fontsize=6, color="0.4")
    a.legend()
    # (c) GTX 1650 trace: measured vs two-node model fitted on the short bursts
    t, P, T = load_gpu_trace(ROOT / "data/traces/llm_bursts.csv")
    summ = json.loads((RES / "gtx1650_llm_summary.json").read_text())
    pv = summ["variants"]["2-node, fit on short bursts"]
    tj, _ = simulate(LaptopParams(**pv["params"]), t, P, T_die0=T[0])
    a = ax[2]
    a.plot(t, T, "k-", lw=0.5, label="measured")
    a.plot(t, tj, "r-", lw=0.5, alpha=0.8, label="model")
    a.axvline(summ["t_split"], color="0.5", lw=0.6, ls="--")
    a.text(summ["t_split"] + 10, 40, "blind →", fontsize=6)
    a.set(xlabel="time (s)", ylabel="GPU temperature (°C)", title="(c) GTX 1650, LLM bursts")
    a.legend(loc="upper left")
    NUM["gtx"] = {k: {kk: v[kk] for kk in ("rms_train", "rms_test", "peak_meas", "peak_model")}
                  for k, v in summ["variants"].items()}
    fig.tight_layout()
    fig.savefig(FIG / "validation.pdf")


# --- Fig. 2: N1/M1 map ------------------------------------------------------------------
def fig_map():
    rr = rows(RES / "n1_tm_map.csv")
    hs = sorted({fnum(r, "stack.h_eff") for r in rr})
    pers = sorted({fnum(r, "wave.period") for r in rr})
    duties = sorted({fnum(r, "wave.duty") for r in rr})
    fig, ax = plt.subplots(1, len(hs), figsize=(2 * COL, 1.9), sharey=True)
    best_all = []
    vmax = 20
    for a, h in zip(ax, hs):
        M = np.full((len(duties), len(pers)), np.nan)
        lab = [[""] * len(pers) for _ in duties]
        for i, d in enumerate(duties):
            for j, p in enumerate(pers):
                sel = [r for r in rr if fnum(r, "stack.h_eff") == h and fnum(r, "wave.period") == p
                       and fnum(r, "wave.duty") == d]
                b = min(sel, key=lambda r: fnum(r, "dT_cu_volume"))
                M[i, j] = fnum(b, "dT_cu_volume")
                lab[i][j] = f"{M[i, j]:+.1f}\n{float(b['buffer.T_m']):.0f}°C"
                best_all.append(dict(h=h, period=p, duty=d, dT=M[i, j], T_m=float(b["buffer.T_m"]),
                                     f=float(b["buffer.metal_fraction"]), peak_cu=fnum(b, "cu_volume.peak"),
                                     dT_mass=fnum(b, "dT_cu_mass"), melt=fnum(b, "buffer.melt_max")))
        im = a.imshow(M, cmap="RdBu_r", vmin=-vmax, vmax=vmax, origin="lower", aspect="auto")
        for i in range(len(duties)):
            for j in range(len(pers)):
                a.text(j, i, lab[i][j], ha="center", va="center", fontsize=5.5)
        a.set_xticks(range(len(pers)), [f"{p:g}" for p in pers])
        a.set_yticks(range(len(duties)), [f"{d:g}" for d in duties])
        a.set_title(f"$h_{{eff}}$ = {h:.0e}".replace("e+0", "e"))
        a.set_xlabel("period (s)")
    ax[0].set_ylabel("duty")
    cb = fig.colorbar(im, ax=ax, shrink=0.9, pad=0.01)
    cb.set_label("best PCM − Cu (K)")
    fig.savefig(FIG / "n1_map.pdf", bbox_inches="tight")
    NUM["map_best"] = sorted(best_all, key=lambda r: r["dT"])[:6]
    NUM["map_n_win"] = sum(r["dT"] < 0 for r in best_all)
    NUM["map_n"] = len(best_all)
    NUM["map_range_by_h"] = {f"{h:g}": [min(r["dT"] for r in best_all if r["h"] == h),
                                         max(r["dT"] for r in best_all if r["h"] == h)] for h in hs}
    NUM["map_cu_peak_by_h"] = {f"{h:g}": [min(r["peak_cu"] for r in best_all if r["h"] == h),
                                          max(r["peak_cu"] for r in best_all if r["h"] == h)] for h in hs}


def real_materials():
    rr = rows(RES / "n1_real_materials.csv")
    out = {}
    for r in rr:
        key = (r["buffer.material"], float(r["buffer.thickness"]))
        out.setdefault(key, []).append((fnum(r, "dT_cu_volume"), fnum(r, "dT_cu_mass"), fnum(r, "buffer.melt_max"),
                                        fnum(r, "stack.h_eff"), fnum(r, "wave.period"), fnum(r, "wave.duty")))
    NUM["real"] = {f"{m} {t * 1e3:g} mm": dict(min_dT_vol=min(v[0] for v in vals), max_dT_vol=max(v[0] for v in vals),
                                               n_win_vol=sum(v[0] < 0 for v in vals),
                                               min_dT_mass=min(v[1] for v in vals), n=len(vals),
                                               max_melt=max(v[2] for v in vals),
                                               best=min(vals)[3:])
                   for (m, t), vals in sorted(out.items())}


# --- Fig. 3: slurry, loop, LLM trace -----------------------------------------------------
def fig_coolant_loop_trace():
    fig, ax = plt.subplots(1, 3, figsize=(2 * COL, 2.0))
    s = rows(RES / "slurry_breakeven.csv")
    a = ax[0]
    for eta, mk in ((0.5, "o"), (1.0, "s")):
        for per, ls in ((1.0, "-"), (10.0, "--")):
            sel = [r for r in s if fnum(r, "eta") == eta and fnum(r, "period_s") == per]
            a.plot([fnum(r, "phi_p") for r in sel], [fnum(r, "breakeven_nu_factor") for r in sel], ls, marker=mk,
                   ms=3, mfc="none", label=f"η {eta:g}, {per:g} s")
    a.set(xlabel="particle fraction $\\phi_p$", ylabel="break-even $F_{Nu}$", title="(a) slurry vs water, equal pump power")
    a.legend()
    NUM["slurry_breakeven"] = [min(fnum(r, "breakeven_nu_factor") for r in s), max(fnum(r, "breakeven_nu_factor") for r in s)]
    NUM["slurry_dT_nu2"] = [min(fnum(r, "dT_nu2") for r in s), max(fnum(r, "dT_nu2") for r in s)]
    NUM["slurry_dT_nu1"] = [min(fnum(r, "dT_nu1") for r in s), max(fnum(r, "dT_nu1") for r in s)]
    lp = rows(RES / "loop_buffer.csv")
    a = ax[1]
    names = {"b_water_large": "larger water tank", "c_pcm_low": "PCM tank, UA 5", "c_pcm_mid": "PCM tank, UA 20",
             "c_pcm_high": "PCM tank, UA 80", "d_slurry": "slurry loop"}
    per_w = [w for w in dict.fromkeys(r["workload"] for r in lp) if w.startswith("square")]
    x = [float(w.split("_")[1][:-1]) for w in per_w]
    for c, lab in names.items():
        a.plot(x, [next(fnum(r, "dpeak_vs_water_K") for r in lp if r["workload"] == w and r["case"] == c) for w in per_w],
               marker="o", ms=3, lw=0.8, label=lab)
    a.axhline(0, color="k", lw=0.5)
    a.set_xscale("log")
    a.set(xlabel="period (s)", ylabel="peak − water loop (K)", title="(b) storage in the loop")
    a.legend(fontsize=5, loc="lower left", frameon=False)
    step = {r["case"]: r["t_exceed_s"] for r in lp if r["workload"] == "step_1800s"}
    NUM["loop_step_t_exceed"] = step
    NUM["loop_best"] = min((fnum(r, "dpeak_vs_water_K"), r["workload"], r["case"]) for r in lp)
    tr = rows(RES / "llm_trace_datacenter.csv")
    a = ax[2]
    hs = sorted({fnum(r, "h_eff") for r in tr})
    labels = list(dict.fromkeys(r["buffer"] for r in tr))
    short = {l: (l.replace(" 1 mm, 30 % Cu fins", "").replace("RT70HC-class ", "").replace("copper 1 mm", "Cu 1 mm"))
             for l in labels}
    w = 0.8 / len(hs)
    for k, h in enumerate(hs):
        cu = next(fnum(r, "peak") for r in tr if fnum(r, "h_eff") == h and r["buffer"] == "copper 1 mm")
        vals = [next(fnum(r, "peak") for r in tr if fnum(r, "h_eff") == h and r["buffer"] == l) - cu for l in labels]
        a.barh(np.arange(len(labels)) + k * w, vals, height=w, label=f"h {h:.0e}".replace("e+0", "e"))
    a.set_yticks(np.arange(len(labels)) + 0.4 - w / 2, [short[l] for l in labels], fontsize=5.5)
    a.axvline(0, color="k", lw=0.5)
    a.set(xlabel="peak − 1 mm Cu (K)", title="(c) LLM trace at 700 W")
    a.legend(fontsize=5.5)
    NUM["llm_dc"] = [dict(h=fnum(r, "h_eff"), buffer=r["buffer"], peak=fnum(r, "peak"), melt=fnum(r, "melt_max"),
                          above=fnum(r, "time_above_s")) for r in tr]
    fig.tight_layout()
    fig.savefig(FIG / "coolant_loop_trace.pdf")
    wi = rows(RES / "gtx1650_llm_whatif.csv")
    NUM["laptop_whatif"] = [dict(case=r["case"], T_m=r["T_m"], dpeak=fnum(r, "dpeak")) for r in wi]


if __name__ == "__main__":
    fig_validation()
    fig_map()
    real_materials()
    fig_coolant_loop_trace()
    (ROOT / "paper" / "numbers.json").write_text(json.dumps(NUM, indent=1, default=str))
    print(json.dumps(NUM, indent=1, default=str)[:6000])
