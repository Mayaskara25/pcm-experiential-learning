"""The measured GTX 1650 LLM burst trace, scaled to a data-center GPU, through the PCM-vs-copper comparison.

    python scripts/llm_trace_datacenter.py

The trace shape (data/traces/llm_bursts.csv) is mapped onto 150 W idle / 700 W peak (pcmsim.workloads.scale,
1st/99th percentiles) and block-averaged to 0.5 s. Each stack starts at the steady state for the trace's mean
power and runs the trace twice; the second pass is scored (peak junction, time above 85 C). Stack and buffer as
in configs/n1_tm_map.yaml. Writes results/llm_trace_datacenter.csv.
"""
import csv
import itertools
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from pcmsim import metrics
from pcmsim.cases import COPPER, Buffer, GPUCase, GPUStack
from pcmsim.materials import load_library
from pcmsim.workloads import load_nvidia_smi, resample, scale

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "llm_trace_datacenter.csv"
LIB = load_library()
TRACE = resample(scale(load_nvidia_smi(ROOT / "data/traces/llm_bursts.csv"), 150.0, 700.0), 0.5)
H_EFFS = (2e4, 5e4, 1e5)
T_MS = (55.0, 65.0, 75.0, 85.0)
T_CRIT = 85.0


def buffers():
    out = [("no buffer", Buffer()), ("copper 1 mm", Buffer("solid", 1e-3, COPPER)),
           ("Field's metal 1 mm, 30 % Cu fins", Buffer("finned", 1e-3, LIB["fields_metal"], metal_fraction=0.3))]
    for Tm in T_MS:
        out.append((f"RT70HC-class T_m {Tm:g} C 1 mm, 30 % Cu fins",
                    Buffer("finned", 1e-3, LIB["rt70hc"].with_melting_point(Tm), metal_fraction=0.3)))
    return out


def run(args):
    h, (label, buf) = args
    case = GPUCase(GPUStack(pitch=3e-4, h_eff=h), buf)
    case.set_steady(float(np.mean(TRACE.P)))
    dur = TRACE.duration
    case.run(TRACE, dur, 0.5)
    res = case.run(TRACE, dur, 0.5)
    return dict(h_eff=h, buffer=label, peak=float(res.T_max.max()),
                time_above_s=float(metrics.time_above(res.t, res.T_max, T_CRIT)),
                melt_max=float(res.melt_fraction.max()))


if __name__ == "__main__":
    jobs = list(itertools.product(H_EFFS, buffers()))
    with ProcessPoolExecutor(max_workers=7) as pool:
        rows = list(pool.map(run, jobs))
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for h in H_EFFS:
        cu = next(r["peak"] for r in rows if r["h_eff"] == h and r["buffer"] == "copper 1 mm")
        for r in rows:
            if r["h_eff"] == h:
                print(f"h {h:8.0f}  {r['buffer']:42s} peak {r['peak']:6.1f}  vs Cu {r['peak'] - cu:+6.1f} K  "
                      f">85C {r['time_above_s']:6.0f} s  melt {r['melt_max']:.2f}")
