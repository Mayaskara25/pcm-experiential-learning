"""Singh et al. 2021 Figs. 9 and 11, digitized from the IEEE Xplore large images, and compared with our model.

    python scripts/singh2021_digitized.py

Digitizing (2026-12-18, college access): the figure images (ranga9/ranga11-3108054-large.gif, 371x820 and 820x661 px)
were read into a canvas in the browser and analysed there; nothing was downloaded. Axes were calibrated from the frame
and tick-mark pixels; markers were found by colour (black / red / blue) as pixel clusters. The pixel coordinates are
recorded below so the conversion to data is reproducible.
- Fig. 9: three panels (t_on 10, 5, 2 s); black squares = AR 1:10 (2.5 mm), red diamonds = 1:5 (5 mm), blue circles =
  2:5 (10 mm). Marker centroids; black squares partly hidden under red diamonds at low phi are placed 1.5 px above
  their visible bottom edge (about +-0.3 C).
- Fig. 11 (reduced OFF-time, t_on = 10 s): blue markers are drawn last and fully visible (centre of their row extent);
  red and black are partly covered, so their centre = visible top edge + half the marker height (circles 11 px,
  diamonds 16 px). Cross-check: Fig. 11's full-OFF markers equal Fig. 9's t_on = 10 s values within 0.07 C.
  Heights follow the data: the curves the legend labels AR 1:10 (black) carry Fig. 9's 10 mm values and the
  "AR 2:5" (blue) ones the 2.5 mm values, so black -> 10 mm, blue -> 2.5 mm here.
Pixel to data: phi at x; T(y) per panel. Writes data/benchmarks/singh2021/fig9_digitized.csv, fig11_digitized.csv and
results/singh2021_digitized_compare.csv; prints the comparison with our model (last of 10 peaks).
"""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from pcmsim.benchmarks import singh2021_peaks

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "data" / "benchmarks" / "singh2021"
PHIS = (0.01, 0.1, 0.25, 0.5, 0.75, 0.9)

# --- Fig. 9: marker centre y (px) per panel, series, phi -----------------------------------------------------
F9_T = {10.0: lambda y: 60 - (y - 8) * 5 / 33.43,     # panel 1: frame top y=8 is 60 C, 5 C per 33.43 px
        5.0: lambda y: 80 - (y - 281) * 5 / 21.0,     # panel 2: top y=281 is 80 C
        2.0: lambda y: 100 - (y - 563) * 10 / 30.83}  # panel 3: top y=563 is 100 C
F9_Y = {  # t_on: {height_mm: [y at PHIS]}
    10.0: {2.5: [47.5, 73.5, 117.5, 160.5, 160.5, 159.5],
           5.0: [46.3, 72.1, 116.1, 158.0, 157.1, 149.1],
           10.0: [41.7, 67.7, 112.4, 143.4, 135.5, 104.5]},
    5.0: {2.5: [389.5, 405.5, 432.5, 460.6, 460.0, 458.5],
          5.0: [388.0, 404.1, 431.3, 455.9, 453.4, 444.5],
          10.0: [383.5, 399.5, 425.8, 438.5, 427.9, 390.9]},
    2.0: {2.5: [703.5, 716.5, 735.5, 755.5, 755.5, 748.5],
          5.0: [701.6, 713.9, 733.9, 747.0, 741.5, 727.0],
          10.0: [693.8, 705.5, 721.9, 718.4, 703.5, 649.7]},
}

# --- Fig. 11: frame top y=8 is 120 C, 10 C per 62.5 px; centre y per (height, off fraction) at PHIS ---------------
F11_T = lambda y: 120 - (y - 8) / 6.25  # noqa: E731
CIRC, DIAM = 5.0, 7.5  # half heights (px) for top-edge placement
F11_Y = {
    (10.0, 0.5): [t + CIRC for t in (358, 355, 347, 331, 306, 269)],    # black circles, top edges
    (10.0, 0.75): [t + DIAM for t in (392, 407, 410, 402, 386, 356)],   # black diamonds, top edges
    (5.0, 0.5): [t + CIRC for t in (362, 358, 351, 336, 318, 301)],     # red circles, top edges
    (5.0, 0.75): [t + DIAM for t in (394, 410, 413, 407, 396, 387)],    # red diamonds, top edges
    (2.5, 0.5): [369.5, 366.5, 358.5, 344.5, 327.5, 313.5],             # blue circles, row-extent centres
    (2.5, 0.75): [403.5, 420.5, 424.5, 419.0, 409.0, 401.5],            # blue diamonds, row-extent centres
}


def model(args):
    h, phi, t_on, off = args
    return singh2021_peaks(h, phi, t_on, off_fraction=off)[-1]


def main():
    f9 = [dict(t_on_s=t, height_mm=h, phi_pcm=p, T_max_C=round(F9_T[t](y), 2))
          for t, series in F9_Y.items() for h, ys in series.items() for p, y in zip(PHIS, ys)]
    f11 = [dict(height_mm=h, off_fraction=off, phi_pcm=p, T_max_C=round(F11_T(y), 2))
           for (h, off), ys in F11_Y.items() for p, y in zip(PHIS, ys)]
    head = ("# Singh et al. 2021 IEEE TCPMT doi:10.1109/TCPMT.2021.3108054, Fig. {n}, digitized from the IEEE large image "
            "by pixel analysis (scripts/singh2021_digitized.py); about +-0.2 C, +-0.3 C for partly hidden markers.\n")
    for name, rows, n in (("fig9_digitized.csv", f9, 9), ("fig11_digitized.csv", f11, 11)):
        with open(BENCH / name, "w", newline="") as f:
            f.write(head.format(n=n))
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    jobs = [(r["height_mm"], r["phi_pcm"], r["t_on_s"], 1.0) for r in f9] + \
           [(r["height_mm"], r["phi_pcm"], 10.0, r["off_fraction"]) for r in f11]
    with ProcessPoolExecutor(max_workers=7) as pool:
        ours = list(pool.map(model, jobs))
    out = []
    for (h, p, t, off), r, o in zip(jobs, f9 + f11, ours):
        out.append(dict(figure=9 if "t_on_s" in r else 11, t_on_s=t, height_mm=h, off_fraction=off, phi_pcm=p,
                        paper=r["T_max_C"], ours=round(o, 2), diff=round(o - r["T_max_C"], 2)))
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "singh2021_digitized_compare.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    for fig in (9, 11):
        d = np.array([r["diff"] for r in out if r["figure"] == fig])
        print(f"Fig. {fig}: {len(d)} points, mean |diff| {np.abs(d).mean():.2f} C, max {np.abs(d).max():.2f} C, "
              f"mean signed {d.mean():+.2f} C")
    worst = sorted(out, key=lambda r: -abs(r["diff"]))[:6]
    for r in worst:
        print(r)


if __name__ == "__main__":
    main()
