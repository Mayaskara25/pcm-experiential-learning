"""Real-GPU test: fit the laptop GTX 1650 model on part of an LLM burst trace, predict the rest blind,
then ask where latent heat would help on that measured workload.

    python scripts/gtx1650_llm_validation.py [data/traces/llm_bursts.csv]

1. Fit h_eff, C_s, R_s, T_amb, T_s0 (pcmsim.laptop) on the short and medium bursts only.
2. Predict the long burst and the cool-down blind; report RMS and peak error.
3. What-ifs on the same measured power trace with the fitted laptop: (a) a 1 mm finned PCM layer between
   TIM and contact block vs 1 mm of copper (series placement), (b) PCM on the heat-sink node (parallel
   placement, UA assumed). RT44HC datasheet properties, melting point swept.
Writes results/gtx1650_llm_*.csv/png.
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import least_squares

from pcmsim.cases import COPPER, Buffer
from pcmsim.laptop import LaptopParams, SinkPCM, load_gpu_trace, simulate
from pcmsim.materials import load_library

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
TRACE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/traces/llm_bursts.csv"
LIB = load_library()


def split_time(trace_path, t):
    """Start of the last ON period (the long burst) from the schedule file, else 60 % of the trace."""
    sched = Path(str(trace_path) + ".schedule.json")
    if sched.exists():
        ev = json.loads(sched.read_text())["events"]
        on = [e["t"] for e in ev if e["state"] == 1]
        # schedule clock starts with the logger, within a fraction of a second
        return on[-1]
    return 0.6 * t[-1]


def unpack(x):
    p = LaptopParams(h_eff=np.exp(x[0]), C_s=np.exp(x[1]), R_s=np.exp(x[2]), T_amb=x[3], T_s0=x[4])
    if len(x) > 5:  # two-node sink
        p.C_2, p.R_2, p.T_20 = np.exp(x[5]), np.exp(x[6]), x[7]
    return p


def fit(t, P, T, mask, two_node):
    def res(x):
        tj, _ = simulate(unpack(x), t[mask], P[mask], T_die0=T[0])
        return tj - T[mask]
    x0 = [np.log(2e4), np.log(60.0), np.log(0.3), 30.0, T[0] - 2]
    lo = [np.log(1e3), np.log(1), np.log(0.02), 10, T[0] - 20]
    hi = [np.log(1e6), np.log(5e3), np.log(20), 45, T[0] + 5]
    if two_node:
        x0 += [np.log(500.0), np.log(0.3), T[0] - 3]
        lo += [np.log(10), np.log(0.02), T[0] - 25]
        hi += [np.log(5e4), np.log(20), T[0] + 5]
    f = least_squares(res, x0, bounds=(lo, hi), diff_step=1e-3)
    return unpack(f.x)


def scores(p, t, P, T, train, t_split):
    tj, ts = simulate(p, t, P, T_die0=T[0])
    err, test = tj - T, ~train
    burst = test & (t < t_split + 245)
    return tj, ts, dict(params={k: float(v) for k, v in p.__dict__.items() if v is not None},
                        rms_train=float(np.sqrt(np.mean(err[train] ** 2))),
                        rms_test=float(np.sqrt(np.mean(err[test] ** 2))), max_abs_test=float(np.abs(err[test]).max()),
                        peak_meas=float(T[burst].max()), peak_model=float(tj[burst].max()),
                        end_meas=float(T[-50:].mean()), end_model=float(tj[-50:].mean()))


def main():
    t, P, T = load_gpu_trace(TRACE)
    t_split = split_time(TRACE, t)
    train = t < t_split
    print(f"{len(t)} samples, {t[-1]:.0f} s, P {P.min():.1f}-{P.max():.1f} W, T {T.min():.1f}-{T.max():.1f} C; "
          f"fit on t < {t_split:.0f} s")

    variants = {}
    for name, two, mask in (("1-node, fit on short bursts", False, train), ("2-node, fit on short bursts", True, train),
                            ("2-node, fit on whole trace (not blind)", True, np.ones_like(train))):
        pv = fit(t, P, T, mask, two)
        variants[name] = scores(pv, t, P, T, train, t_split)
        print(name, json.dumps(variants[name][2], indent=1))
    # what-ifs use the whole-trace fit: the best description of this laptop, not a blind prediction
    tj, ts, d = variants["2-node, fit on whole trace (not blind)"]
    p = LaptopParams(**d["params"])
    summary = dict(t_split=float(t_split), die_flux_W_cm2=float(np.percentile(P, 99) / 2.0),
                   variants={k: v[2] for k, v in variants.items()})

    # --- what-ifs on the measured workload --------------------------------------------------
    rows = []
    base_peak = tj.max()
    rows.append(dict(case="as measured (fitted)", T_m="", peak=base_peak, dpeak=0.0))
    cu = Buffer("solid", 1e-3, COPPER)
    tcu, _ = simulate(p, t, P, buffer=cu, T_die0=T[0])
    rows.append(dict(case="+1 mm copper (series)", T_m="", peak=tcu.max(), dpeak=tcu.max() - base_peak))
    par = LIB["rt44hc"]  # datasheet properties; melting range shifted per case
    T_hi = float(np.percentile(T, 99))
    for Tm in np.arange(T_hi - 25, T_hi + 1, 5):
        pcm = par.with_melting_point(float(Tm))
        fb = Buffer("finned", 1e-3, pcm, metal_fraction=0.3)
        tf, _ = simulate(p, t, P, buffer=fb, T_die0=T[0])
        rows.append(dict(case="+1 mm paraffin, 30 % Cu fins (series)", T_m=round(float(Tm), 1), peak=tf.max(),
                         dpeak=tf.max() - base_peak))
    T_sink_hi = float(ts.max())
    for mass in (0.01, 0.03):
        for Tm in np.arange(T_sink_hi - 15, T_sink_hi + 1, 3):
            sp = SinkPCM(par.with_melting_point(float(Tm)), mass=mass, UA=2.0)
            tp, _ = simulate(p, t, P, pcm=sp, T_die0=T[0])
            rows.append(dict(case=f"{mass * 1e3:.0f} g paraffin on heat sink, UA 2 W/K (parallel)",
                             T_m=round(float(Tm), 1), peak=tp.max(), dpeak=tp.max() - base_peak))
    OUT.mkdir(exist_ok=True)
    with open(OUT / "gtx1650_llm_whatif.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (OUT / "gtx1650_llm_summary.json").write_text(json.dumps(summary, indent=1))
    for r in rows:
        print(f"{r['case']:52s} {str(r['T_m']):>6} peak {r['peak']:6.2f}  d {r['dpeak']:+6.2f} K")

    fig, ax = plt.subplots(2, 1, figsize=(10, 6), sharex=True)
    ax[0].plot(t, P, lw=0.6)
    ax[0].set_ylabel("GPU power (W)")
    ax[1].plot(t, T, lw=0.8, color="k", label="measured temperature.gpu")
    for name, (vj, _, _) in variants.items():
        ax[1].plot(t, vj, lw=0.7, label=name)
    ax[1].axvline(t_split, color="k", lw=0.6)
    ax[1].text(t_split, ax[1].get_ylim()[1], " blind ->", va="top")
    ax[1].set_ylabel("°C")
    ax[1].set_xlabel("time (s)")
    ax[1].legend()
    ax[0].set_title("GTX 1650 Mobile, Qwen2.5-0.5B bursts (llama.cpp CUDA)")
    fig.tight_layout()
    fig.savefig(OUT / "gtx1650_llm_fit.png", dpi=130)


if __name__ == "__main__":
    main()
