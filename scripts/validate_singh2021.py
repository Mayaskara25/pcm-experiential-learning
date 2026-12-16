"""Code-to-code check against Singh et al. 2021 (IEEE TCPMT), Fig. 9.

    python scripts/validate_singh2021.py

Runs the 1D effective-medium case for each (t_on, height, phi) in
data/benchmarks/singh2021/fig9_by_eye.csv and prints our 10th-cycle peak
base temperature next to the paper's (read by eye, about +-1 C).
"""
import csv
from pathlib import Path

import numpy as np

from pcmsim.benchmarks import singh2021_peaks

ROOT = Path(__file__).resolve().parents[1]


def main():
    rows = [r for r in csv.DictReader(l for l in open(ROOT / "data/benchmarks/singh2021/fig9_by_eye.csv")
                                      if not l.startswith("#"))]
    print(f"{'t_on':>5} {'l(mm)':>6} {'phi':>5} {'paper':>7} {'ours':>7} {'diff':>6}  peaks 1..10")
    diffs = []
    for r in rows:
        t_on, l, phi, ref = float(r["t_on_s"]), float(r["height_mm"]), float(r["phi_pcm"]), float(r["T_max_C"])
        peaks = singh2021_peaks(l, phi, t_on)
        diffs.append(peaks[-1] - ref)
        print(f"{t_on:5.0f} {l:6.1f} {phi:5.2f} {ref:7.1f} {peaks[-1]:7.2f} {peaks[-1] - ref:+6.2f}  "
              + " ".join(f"{p:.1f}" for p in peaks[:3]) + " ...")
    d = np.array(diffs)
    print(f"\nmean |diff| {np.mean(np.abs(d)):.2f} C, max |diff| {np.max(np.abs(d)):.2f} C over {len(d)} points")


if __name__ == "__main__":
    main()
