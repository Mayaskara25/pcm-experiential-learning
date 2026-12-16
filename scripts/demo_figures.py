"""Demo figures from the solver (placeholder material data; not results).

    python scripts/demo_figures.py [results/n1_map_example.csv]

Writes PNGs to results/: a temperature map with the melt front, a
junction/melt-fraction history, and the PCM-vs-copper map if a sweep CSV
is given.
"""
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pcmsim.cases import Buffer, GPUCase, GPUStack, copper_equal_volume
from pcmsim.materials import load_library
from pcmsim.viz import plot_dT_map, plot_field, plot_history
from pcmsim.workloads import SquareWave

OUT = Path(__file__).resolve().parents[1] / "results"


def field_and_history():
    lib = load_library()
    st = GPUStack(h_eff=3e3, pitch=3e-4, nx=16)
    buf = Buffer("finned", 1e-3, lib["fields_metal"], metal_fraction=0.3)
    wave = SquareWave(30, 150, 5.0, 0.3)

    case = GPUCase(st, buf)
    case.set_steady(wave.mean)
    res = case.run(wave, 6 * wave.period, dt=0.02, snapshot_times=[5 * wave.period + 1.4])
    ref = GPUCase(st, copper_equal_volume(buf))
    ref.set_steady(wave.mean)
    res_cu = ref.run(wave, 6 * wave.period, dt=0.02)

    (t_snap, snap), = res.snapshots.items()
    fig, ax = plt.subplots(figsize=(5, 5))
    plot_field(case.grid, snap["T"], snap["fl"], ax=ax, title=f"t = {t_snap:.1f} s (end of burst)")
    fig.tight_layout()
    fig.savefig(OUT / "demo_field.png", dpi=150)

    axes = plot_history(res, label=buf.label)
    axes[0].plot(res_cu.t, res_cu.T_max, label="equal-volume Cu")
    axes[0].legend(fontsize=7)
    axes[0].figure.tight_layout()
    axes[0].figure.savefig(OUT / "demo_history.png", dpi=150)
    print(f"energy residual (relative): {res.relative_residual:.1e}")


def dT_map(csv_path):
    rows = list(csv.DictReader(open(csv_path)))
    for h in sorted({r["stack.h_eff"] for r in rows}, key=float):
        sub = [r for r in rows if r["stack.h_eff"] == h]
        periods = sorted({float(r["wave.period"]) for r in sub})
        duties = sorted({float(r["wave.duty"]) for r in sub})
        dT = np.full((len(duties), len(periods)), np.nan)
        for r in sub:
            dT[duties.index(float(r["wave.duty"])), periods.index(float(r["wave.period"]))] = float(r["dT_cu_volume"])
        fig, ax = plt.subplots(figsize=(6, 4))
        plot_dT_map(periods, duties, dT, ax=ax,
                    title=f"ΔT_peak vs equal-volume Cu, h_eff = {float(h):.0e} W/m²K")
        fig.tight_layout()
        fig.savefig(OUT / f"demo_dT_map_h{float(h):.0e}.png", dpi=150)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    field_and_history()
    if len(sys.argv) > 1:
        dT_map(sys.argv[1])
