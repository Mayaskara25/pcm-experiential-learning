"""Water vs microencapsulated-PCM slurry cold-plate coolant under bursty GPU power.

    python scripts/compare_coolants.py

Assumptions (placeholders, not data for a product): 800 mm^2 die, no buffer
layer, 50 channels 0.3 x 2 mm x 28 mm, constant Nu = 4.36, fin efficiency 0.8,
water at 1.5 L/min, 35 deg C inlet. Slurry: 10 vol% paraffin-class particles
(rho 900, cp 2000, k 0.2, L 180 kJ/kg), melt band placed inside the window
between the idle and burst outlet temperatures of water. Square wave
150 W / 700 W, duty 0.3. Writes results/coolant_compare.png.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from pcmsim.cases import GPUStack
from pcmsim.coolant import WATER, ColdPlate, compare_coolants, slurry
from pcmsim.workloads import SquareWave

OUT = Path(__file__).resolve().parents[1] / "results"
STACK = GPUStack()
PLATE = ColdPlate(n_channels=50, w_c=0.3e-3, h_c=2e-3, length=28e-3)
Q = 1.5e-3 / 60  # m^3/s
P_IDLE, P_BURST, DUTY = 150.0, 700.0, 0.3
PERIODS = (1.0, 10.0, 100.0)
ETAS = (0.5, 1.0)
N_SEG = 8
PLOT_PERIOD, PLOT_ETA = 10.0, 1.0

m_dot = WATER.rho * Q
T_idle = STACK.T_coolant + P_IDLE / (m_dot * WATER.cp)
T_burst = STACK.T_coolant + P_BURST / (m_dot * WATER.cp)
margin = 0.15 * (T_burst - T_idle)
T_s, T_l = T_idle + margin, T_burst - margin
print(f"Water at {Q * 6e4:.1f} L/min: Re = {PLATE.reynolds(WATER, Q):.0f}, dP = {PLATE.pressure_drop(WATER, Q) / 1e3:.2f} kPa, "
      f"pump = {PLATE.pumping_power(WATER, Q) * 1e3:.1f} mW, h_eff = {PLATE.h_eff(WATER, STACK.die_area):.0f} W/m2K")
print(f"Outlet window (water): idle {T_idle:.2f} C .. burst {T_burst:.2f} C -> melt band {T_s:.2f} .. {T_l:.2f} C\n")

hdr = f"{'period':>6} {'eta':>4} {'case':<18} {'Q L/min':>7} {'peak C':>7} {'dT_peak':>8} {'Tout swing':>10} {'melt range':>11} {'pump mW':>8} {'cyc':>4}"
print(hdr)
print("-" * len(hdr))
fig_data = {}
for period in PERIODS:
    wave = SquareWave(P_IDLE, P_BURST, period, DUTY)
    water_res = None
    for eta in ETAS:
        sl = slurry(0.10, 900.0, 2000.0, 0.2, 180e3, T_s, T_l, eta=eta)
        out = compare_coolants(STACK, PLATE, WATER, sl, wave, Q, n_seg=N_SEG)
        rows = [("water", out["water"], 0.0), ("slurry same flow", out["slurry_same_flow"], out["dT_peak_same_flow"]),
                ("slurry same pump", out["slurry_same_pump"], out["dT_peak_same_pump"])]
        for name, r, dT in rows:
            if name == "water" and eta != ETAS[0]:
                continue
            print(f"{period:6g} {eta if name != 'water' else float('nan'):4.1f} {name:<18} {r.flow * 6e4:7.3f} {r.peak:7.2f} "
                  f"{dT:+8.3f} {r.T_out_swing:10.2f} {r.melt_min:5.2f}-{r.melt_max:4.2f} {r.pump_power * 1e3:8.1f} {r.cycles:4d}"
                  + ("" if r.converged else "  (not converged)"))
        if period == PLOT_PERIOD and eta == PLOT_ETA:
            fig_data = {"water": out["water"], "slurry, same flow": out["slurry_same_flow"],
                        "slurry, same pumping power": out["slurry_same_pump"]}

fig, ax = plt.subplots(figsize=(7, 4), constrained_layout=True)
for name, r in fig_data.items():
    ax.plot(r.t - r.t[0], r.T_junction, label=name)
ax.set_xlabel("time (s)")
ax.set_ylabel("junction temperature (deg C)")
ax.set_title(f"Last two cycles, period {PLOT_PERIOD:g} s, eta {PLOT_ETA:g}")
ax.legend()
OUT.mkdir(exist_ok=True)
fig.savefig(OUT / "coolant_compare.png", dpi=150)
print(f"\nwrote {OUT / 'coolant_compare.png'}")
