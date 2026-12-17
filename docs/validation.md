# Validation record

## Level 1–2: analytic and energy balance (tests, every commit)
- Two-phase Stefan problem (Neumann solution): melt front within 2 %, liquid temperatures within 0.15 K (`tests/test_stefan.py`).
- Steady conduction through Si/TIM/Cu stack: exact to 1e-3 K (`tests/test_steady_conduction.py`, `tests/test_cases_design.py`).
- Energy-balance residual during repeated melting/freezing: about 1e-11 relative (`tests/test_energy_balance.py`).

## Level 3a: code-to-code, Singh et al. 2021 (IEEE TCPMT) — done 2026-12-17
Setup in `data/benchmarks/singh2021/README.md`; case in `pcmsim.benchmarks`; run `python scripts/validate_singh2021.py`.
Reference values are Fig. 9 read by eye from the web figure (about ±1 °C); re-digitize with WebPlotDigitizer for the paper.
Assumption: ambient 27 °C (not stated in the text; the match supports it).

```
 t_on  l(mm)   phi   paper    ours   diff  peaks 1..10
   10    2.5  0.00    54.5   54.52  +0.02  52.4 54.4 54.5 ...
   10    2.5  0.10    50.5   50.21  -0.29  47.2 49.8 50.2 ...
   10    2.5  0.25    44.0   43.71  -0.29  38.4 42.0 43.2 ...
   10    2.5  0.50    37.5   37.39  -0.11  37.2 37.3 37.3 ...
   10    2.5  0.75    37.3   37.25  -0.05  37.1 37.1 37.2 ...
   10    2.5  0.90    37.3   37.42  +0.12  37.3 37.3 37.3 ...
   10   10.0  0.00    55.0   55.33  +0.33  53.2 55.2 55.3 ...
   10   10.0  0.10    51.0   51.07  +0.07  48.0 50.7 51.0 ...
   10   10.0  0.25    44.3   44.73  +0.43  39.7 43.0 44.2 ...
   10   10.0  0.50    39.8   39.79  -0.01  38.9 39.2 39.4 ...
   10   10.0  0.75    40.5   41.05  +0.55  39.8 40.2 40.5 ...
   10   10.0  0.90    44.0   45.68  +1.68  43.3 44.1 44.6 ...
    2    2.5  0.50    38.0   37.89  -0.11  37.5 37.6 37.7 ...
    2    2.5  0.75    38.0   38.11  +0.11  37.7 37.8 37.9 ...
    2    2.5  0.90    40.0   39.62  -0.38  38.8 39.1 39.2 ...
    2   10.0  0.00    58.0   58.12  +0.12  55.9 57.9 58.1 ...
    2   10.0  0.10    54.5   54.17  -0.33  51.1 53.8 54.1 ...
    2   10.0  0.25    49.5   48.88  -0.62  46.5 48.0 48.5 ...
    2   10.0  0.50    50.0   49.63  -0.37  46.3 47.7 48.3 ...
    2   10.0  0.75    55.0   55.32  +0.32  50.8 52.5 53.3 ...
    2   10.0  0.90    72.0   72.49  +0.49  66.0 68.3 69.4 ...

mean |diff| 0.32 C, max |diff| 1.68 C over 21 points
```

Reproduced trends: optimum PCM fraction about 0.5 at t_on = 10 s; shifts to more metal (0.25) for t_on = 2 s and the 10 mm layer;
pure-PCM-rich composites fail for short pulses in tall layers.

Fig. 11 (reduced OFF-time, t_on = 10 s assumed): our values in `data/benchmarks/singh2021/fig11_ours.csv`
(`scripts/singh2021_fig11.py`). Best PCM fraction moves 0.5 -> 0.25 -> 0 (copper only) as OFF-time drops 100 -> 75 -> 50 %
of t_off,h, for all three heights. This matches the paper's stated conclusion that copper alone is optimal at short OFF-times.
Fig. 11 read by eye from the IEEE figure (about ±1 °C) into `data/benchmarks/singh2021/fig11_by_eye.csv` (48 points; the
10 mm, 100 % OFF-time curves are the Fig. 9 values and are not repeated): mean |diff| 0.19 °C, max 0.84 °C (2.5 mm, 75 % OFF,
phi 0.9). The legend's "AR 1:10" and "AR 2:5" labels appear swapped relative to Fig. 9 (the curves labelled 1:10 carry the
2:5 values); we assign heights from the data, i.e. from the Fig. 9 match. Worth noting in the paper as an erratum-level
remark, not a model issue.

## Trace import check
`data/traces/laptop_idle_30s.csv`: 30 s of GTX 1650 nvidia-smi at 200 ms (137 samples, median spacing 0.21 s, 1–10 W).
`load_nvidia_smi`, `resample` (1 s) and `scale` (150–700 W) all work on it.

## Level 3b: experiment, Oelkers et al. 2026 Zth dataset — done 2026-12-17 (qualitative agreement)
Data: Zenodo doi:10.5281/zenodo.23852372 (local, not in git). Geometry and stack from Oelkers et al. ITherm 2025
(doi:10.1109/ITherm55376.2025.11235688), see `docs/data-extraction-round4.md` §1. Case: `pcmsim.benchmarks.oelkers2026_*`;
run `python scripts/validate_oelkers2026.py` (about 2 min, 7 workers); outputs `results/oelkers2026_*`.

Model: 2D half fin pitch (0.146 mm), heater face, silver-epoxy layer (resistance R1), 2.13 mm copper base, 1.85 mm fin layer
(copper fraction 0.375 exact on the grid, hexadecane in the gap), 0.1 mm pyrolytic graphite sheet (assumed in-plane k 700,
through-plane 5 W/mK), Robin h = 1/R2 to the cold side at Tf. Hexadecane: measured T_m 17.4 °C (band 17.2–17.6) and L;
liquid k, cp, rho cited; solid values unknown (swept).

Heater-side apparatus mass: Oelkers et al. IJHMT 2026 (doi:10.1016/j.ijheatmasstransfer.2026.128493, §2.3.1) found
their model melted too early unless a lumped 3 J/K was added for the heater, rubber spacer and housing ("the heater delivers
heat bidirectionally"). We add the same 3 J/K (`c_app`, taken from the paper, not fitted) to the epoxy layer. Equivalent to
~1.3 mm of extra copper over the footprint. `--c-app 0` reproduces the first run.

Calibration (reference curves at Tf = 25 °C, no melting; only R1 and R2 fitted; c_app = 3 J/K):
| Series | R1 (K m²/W) | R2 (K m²/W) | RMS Zth (K/W) | max (K/W) | RMS without c_app |
|---|---|---|---|---|---|
| HeatFlux | 1.7e-6 (at lower bound) | 4.56e-4 | 0.033 | 0.068 | 0.064 |
| ColdSideTemperature (reassembled stack) | 1.7e-6 (at lower bound) | 2.29e-4 | 0.020 | 0.042 | 0.034 |

Blind predictions (no refit), melting cases, c_app = 3 J/K (without it in brackets):
- HeatFlux series (Tf 17.1 °C, 0.43–4.25 W/cm²): RMS Zth 0.076–0.150, mean 0.097 K/W (0.113); suppression RMS mean 0.092
  (0.119). Peak suppression 0.31 vs 0.27 K/W measured at 4.25 W/cm² (0.38), 0.57 vs 0.39 at 1.28 (0.61): overprediction now
  15–110 %, largest at low flux. Peak still early: 5.9 vs 10 s at 4.25 W/cm², 17 vs 27 s at 1.28.
- ColdSideTemperature series (Tf 3.4–20.1 °C): RMS Zth 0.023–0.114, mean 0.056 K/W (0.067); the model correctly predicts no
  melting at Tf ≤ 5.3 and ≥ 18.1 °C, and a suppression window in between; the measured suppression is smaller.
- Solid hexadecane k (0.143–0.35) and cp (1800–2210) change results by < 0.002 K/W; a rising cold side changes them by < 0.02.

Grid: production vs doubled cells 0.8 % in steady Zth; doubled steps < 0.2 %; coarse test grid 1.7 %.
(Before adding the graphite-sheet layer the steady Zth changed 7 % with grid, because heat left only through fin-tip cells.)

Main discrepancies and likely causes:
1. Model melts earlier and buffers more. Tested (`scripts/fit_oelkers_fill.py`): an effective fill fraction (gap partly void)
   and a hexadecane film over the fin tips fix the peak size but move it earlier, so they do not explain it
   (`results/oelkers2026_fillfit.csv`). The IJHMT paper says the finned region is fully impregnated (void fraction 0.51 for
   their sample), so fill = 1 is the right default. The apparatus mass (above) explains part of the delay; scanning it
   (`results/oelkers2026_fillfit_capp.csv`, coarse grid) keeps improving up to 6 J/K (peak at 6.2 s vs 10 s) and frees R1
   from its bound above 4.5 J/K, but we keep the paper's 3 J/K rather than fit it. Remaining candidates: fin–PCM contact
   resistance, and the rubber spacer acting as a diffusive (time-growing) capacity rather than a lump.
2. Measured melting runs end at a 0.05–0.1 K/W higher steady Zth than the reference; the model has none. Plausible cause:
   solid hexadecane near the cold plate shrinks (~10 % on freezing) and raises the contact resistance at the TIM, which the
   paper says the PCM partly acts as. Not modelled.
3. R1 still sits at its lower bound with c_app = 3 J/K. The IJHMT paper reports 1.8 g of silver epoxy (k 0.9 W/mK measured,
   2.5 datasheet) under the heater, so the bond is thick; the thermocouple sits between heater and spreader, inside the bond,
   so R1 seen by Th is small. Consistent, not resolved.

Verdict: the solver reproduces the existence, timing order and Tf window of melt-driven Zth suppression without tuning to
melting data and, with the apparatus mass the authors themselves report, predicts the suppression peak within 15 % at the highest flux
(up to 2x at the lowest) and about 1.7x early. Good enough to support comparative claims; not yet for absolute ones.

