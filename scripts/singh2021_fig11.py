"""Our side of Singh et al. 2021 Fig. 11: 10th-cycle peak at reduced OFF-time.

    python scripts/singh2021_fig11.py

t_on = 10 s (assumed; the figure caption does not restate it), OFF-time at
100 %, 75 % and 50 % of t_off,h. Writes data/benchmarks/singh2021/fig11_ours.csv
for comparison once Fig. 11 has been digitized.
"""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from pcmsim.benchmarks import singh2021_peaks

OUT = Path(__file__).resolve().parents[1] / "data/benchmarks/singh2021/fig11_ours.csv"
PHIS = [0.0, 0.1, 0.25, 0.5, 0.75, 0.9]
POINTS = [(l, phi, f) for l in (2.5, 5.0, 10.0) for f in (1.0, 0.75, 0.5) for phi in PHIS]


def one(p):
    l, phi, f = p
    return l, phi, f, singh2021_peaks(l, phi, 10.0, off_fraction=f)[-1]


if __name__ == "__main__":
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(one, POINTS))
    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["height_mm", "phi_pcm", "off_fraction", "T_max_C"])
        w.writerows([(l, phi, f, round(T, 2)) for l, phi, f, T in rows])
    for l in (2.5, 5.0, 10.0):
        for f in (1.0, 0.75, 0.5):
            sub = [(phi, T) for ll, phi, ff, T in rows if ll == l and ff == f]
            best = min(sub, key=lambda x: x[1])
            print(f"l={l:4} mm off={f:.0%}: " + " ".join(f"{T:5.1f}" for _, T in sub) + f"  best phi={best[0]}")
