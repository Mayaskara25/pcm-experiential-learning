"""Does latent heat in the coolant loop (PCM tank or slurry) cut GPU junction peaks under bursty loads?

    python scripts/loop_buffer_study.py

Closed loop: cold plate -> 0.1 L hot pipe -> reservoir -> HX -> 0.1 L cold pipe (pcmsim.loop).
Die, stack and cold plate as in slurry_breakeven.py (800 mm^2 die, 50 channels 0.3 x 2 mm x 28 mm,
Shah & London laminar correlations, water 1.5 L/min, 150 / 700 W). Workloads: square waves with duty 0.3
at periods 10, 60, 300, 1200 s (periodic steady state), and one 700 W step for 1800 s from 150 W idle.

HX: effectiveness 0.7, facility water at 30 C. The facility capacity rate is sized with water so that
the steady cold-plate inlet is 35 C at the mean power (315 W); the same HX is then used in every case.
Cases (the capsules are added on top of the 0.5 L of coolant, so c has the larger total tank volume):
  a  water, 0.5 L reservoir
  b  water, reservoir enlarged to c's total tank volume (0.5 / (1 - 0.4) = 0.833 L)
  c  water + PCM tank: 0.5 L water plus 40 vol % paraffin capsules (RT44HC datasheet rho, cp, L),
     capsule-to-coolant UA of 5 / 20 / 80 W/K (low / mid / high; about 3000 5 mm capsules,
     external h of a few hundred W/m2K and the capsule's own conduction resistance)
  d  10 vol % slurry (eta 1, particles as in slurry_breakeven.py) in the whole loop, 0.5 L reservoir,
     at the cold plate's pumping power of case a
The melt band of the PCM and the slurry is 4 K wide, centred on the steady hot-side (cold-plate
outlet, reservoir) temperature at the mean power, which lies between the idle and burst values.
Slurry uses nu_factor 1 and the HX sees only its sensible capacity rate.
Writes results/loop_buffer.csv and results/loop_buffer.png.
"""
import csv
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pcmsim.cases import GPUStack
from pcmsim.materials import load_library
from pcmsim.coolant import WATER, ColdPlate, mpcm_particle, flow_for_pumping_power, slurry
from pcmsim.loop import CoolantLoop, HeatExchanger, PCMCapsules, run_burst, run_periodic_loop, size_facility
from pcmsim.workloads import SquareWave, Step

OUT = Path(__file__).resolve().parents[1] / "results"
STACK = GPUStack()
PLATE = ColdPlate(n_channels=50, w_c=0.3e-3, h_c=2e-3, length=28e-3)
Q_WATER = 1.5e-3 / 60  # m^3/s
P_IDLE, P_BURST, DUTY = 150.0, 700.0, 0.3
P_MEAN = P_IDLE + DUTY * (P_BURST - P_IDLE)
PERIODS = (10.0, 60.0, 300.0, 1200.0)
T_STEP = 1800.0
T_IN_MEAN, EPS, T_FAC = 35.0, 0.7, 30.0
V_PIPE, V_RES, PCM_FRAC, BAND_WIDTH = 0.1e-3, 0.5e-3, 0.4, 4.0
UAS = {"low": 5.0, "mid": 20.0, "high": 80.0}
# microcapsules with a Rubitherm RT35HC core (datasheet L, rho, cp); shell and core fraction assumed
PARTICLE = mpcm_particle(load_library()["rt35hc"])
N_SEG, N_PIPE = 3, 5
C_FAC = size_facility(WATER, Q_WATER, P_MEAN, T_IN_MEAN, EPS, T_FAC)
HX = HeatExchanger(EPS, T_FAC, C_FAC)
V_TANK_C = V_RES / (1 - PCM_FRAC)
# tank capsules: RT44HC datasheet rho, cp, L; melting band placed at the hot-side mean temperature (hypothetical grade)
TANK_PCM = load_library()["rt44hc"]


def hot_side_temperatures():
    """Steady reservoir (hot-side) temperature in water at idle, mean and burst power."""
    out = []
    for P in (P_IDLE, P_MEAN, P_BURST):
        loop = CoolantLoop(STACK, PLATE, WATER, Q_WATER, HX, V_RES, V_hot=V_PIPE, V_cold=V_PIPE, n_pipe=N_PIPE, n_seg=N_SEG)
        loop.set_steady(P)
        out.append(loop.tank.T)
    return out


T_HOT_IDLE, T_HOT_MEAN, T_HOT_BURST = hot_side_temperatures()
BAND = (T_HOT_MEAN - BAND_WIDTH / 2, T_HOT_MEAN + BAND_WIDTH / 2)


def build(case: str) -> CoolantLoop:
    kw = dict(V_hot=V_PIPE, V_cold=V_PIPE, n_pipe=N_PIPE, n_seg=N_SEG)
    if case == "a_water":
        return CoolantLoop(STACK, PLATE, WATER, Q_WATER, HX, V_RES, **kw)
    if case == "b_water_large":
        return CoolantLoop(STACK, PLATE, WATER, Q_WATER, HX, V_TANK_C, **kw)
    if case.startswith("c_pcm_"):
        pcm = PCMCapsules(PCM_FRAC, BAND[0], BAND[1], UAS[case.split("_")[-1]], rho=TANK_PCM.rho, cp=TANK_PCM.cp_l, L=TANK_PCM.L)
        return CoolantLoop(STACK, PLATE, WATER, Q_WATER, HX, V_TANK_C, pcm=pcm, **kw)
    if case == "d_slurry":
        base = slurry(0.10, T_s=0.0, T_l=0.0, eta=0.0, **PARTICLE)
        Q = flow_for_pumping_power(PLATE, base, PLATE.pumping_power(WATER, Q_WATER))
        sl = slurry(0.10, T_s=BAND[0], T_l=BAND[1], eta=1.0, **PARTICLE)
        return CoolantLoop(STACK, PLATE, sl, Q, HX, V_RES, **kw)
    raise KeyError(case)


CASES = ("a_water", "b_water_large", "c_pcm_low", "c_pcm_mid", "c_pcm_high", "d_slurry")
WORKLOADS = [f"square_{p:g}s" for p in PERIODS] + ["step_1800s"]


def steady_burst_junction(case: str) -> float:
    loop = build(case)
    loop.set_steady(P_BURST)
    return loop.T_junction


def task(args):
    case, workload, t_exceed = args
    loop = build(case)
    row = dict(workload=workload, case=case)
    if workload == "step_1800s":
        res = run_burst(loop, Step(P_IDLE, P_BURST, 0.0), P_IDLE, T_STEP, dt=1.0)
        above = np.nonzero(res.T_junction > t_exceed)[0]
        row.update(peak_C=float(res.T_junction.max()), T_in_swing_K=float(res.T_in.max() - res.T_in.min()),
                   t_exceed_s=float(res.t[above[0]]) if len(above) else math.inf,
                   cycles=0, converged=True, rel_residual=res.relative_residual, pcm_melt_max=float(res.pcm_melt.max()))
        trace = (res.t, res.T_junction, res.T_in)
    else:
        period = float(workload.split("_")[1][:-1])
        r = run_periodic_loop(loop, SquareWave(P_IDLE, P_BURST, period, DUTY), tol=0.02, max_cycles=80)
        row.update(peak_C=r.peak, T_in_swing_K=r.T_in_swing, t_exceed_s=float("nan"), cycles=r.cycles,
                   converged=r.converged, rel_residual=r.rel_residual, pcm_melt_max=r.pcm_melt_max)
        trace = (r.t, r.T_junction, r.T_in)
    return row, trace


def main():
    t0 = time.time()
    print(f"Plate: Nu {PLATE.nu_value:.2f}, f Re {PLATE.poiseuille_value:.1f}; water {Q_WATER * 6e4:.1f} L/min "
          f"(C = {Q_WATER * WATER.rho * WATER.cp:.1f} W/K)")
    print(f"HX: eps {EPS}, facility {T_FAC:.0f} C, C_facility {C_FAC:.1f} W/K (sized: inlet {T_IN_MEAN:.0f} C at {P_MEAN:.0f} W)")
    print(f"Loop: pipes {V_PIPE * 1e3:.2f} L each ({N_PIPE} cells), reservoir a {V_RES * 1e3:.2f} L, b/c tank {V_TANK_C * 1e3:.3f} L, "
          f"n_seg {N_SEG}")
    print(f"Steady hot-side T: idle {T_HOT_IDLE:.2f}, mean {T_HOT_MEAN:.2f}, burst {T_HOT_BURST:.2f} C")
    print(f"Melt band (PCM and slurry): {BAND[0]:.2f} to {BAND[1]:.2f} C; PCM UA {UAS}; "
          f"PCM mass {TANK_PCM.rho * V_TANK_C * PCM_FRAC:.3f} kg, latent {TANK_PCM.L * TANK_PCM.rho * V_TANK_C * PCM_FRAC / 1e3:.1f} kJ\n")
    workers = min(7, os.cpu_count() or 2)
    with ProcessPoolExecutor(workers) as ex:
        ss = dict(zip(CASES, ex.map(steady_burst_junction, CASES)))
        t_exceed = ss["a_water"] - 1.0
        print(f"water steady junction at {P_BURST:.0f} W: {ss['a_water']:.2f} C; step threshold {t_exceed:.2f} C")
        jobs = [(c, w, t_exceed) for w in WORKLOADS for c in CASES]
        out = list(ex.map(task, jobs))
    rows = [o[0] for o in out]
    traces = {(o[0]["workload"], o[0]["case"]): o[1] for o in out}
    for r in rows:
        r["steady_700W_C"] = ss[r["case"]]
        a = next(x for x in rows if x["workload"] == r["workload"] and x["case"] == "a_water")
        r["dpeak_vs_water_K"] = r["peak_C"] - a["peak_C"]

    hdr = f"{'workload':>12} {'case':>14} {'peak C':>7} {'dPeak':>7} {'Tin swing':>9} {'t_exceed':>9} {'cyc':>4} {'melt max':>8} {'resid':>8}"
    print("\n" + hdr)
    print("-" * len(hdr))
    for r in rows:
        te = "-" if math.isnan(r["t_exceed_s"]) else (">1800" if math.isinf(r["t_exceed_s"]) else f"{r['t_exceed_s']:.0f}")
        flag = "" if r["converged"] else " NOT CONVERGED"
        print(f"{r['workload']:>12} {r['case']:>14} {r['peak_C']:7.2f} {r['dpeak_vs_water_K']:+7.2f} {r['T_in_swing_K']:9.2f} "
              f"{te:>9} {r['cycles']:4d} {r['pcm_melt_max']:8.2f} {r['rel_residual']:8.1e}{flag}")

    OUT.mkdir(exist_ok=True)
    with open(OUT / "loop_buffer.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), constrained_layout=True)
    for ax, wl, title in ((axes[0], "square_300s", "300 s period, last two cycles"), (axes[1], "step_1800s", "700 W step from 150 W")):
        for c in CASES:
            t, Tj, _ = traces[(wl, c)]
            ax.plot(t - (t[0] if wl.startswith("square") else 0.0), Tj, label=c)
        ax.set_xlabel("time (s)")
        ax.set_ylabel("junction temperature (C)")
        ax.set_title(title)
    axes[1].axhline(t_exceed, color="k", lw=0.8, ls=":")
    axes[0].legend()
    fig.savefig(OUT / "loop_buffer.png", dpi=150)
    print(f"\nwrote {OUT / 'loop_buffer.csv'} and .png; runtime {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
