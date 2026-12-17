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

## Hoe et al. 2022 single-melt optimum — done 2026-12-17
Source: Hoe, Barako, Tamraparni, Zhang, Elwany, Felts, Shamberger, Appl. Therm. Eng. 209 (2022) 118235,
doi:10.1016/j.applthermaleng.2022.118235, full text from NSF PAR 10344206. Cartesian, applied flux, minimise heated-face
T at t' (their 3.3.1): metal fraction = min(rate limited (k_m − 2k_p)/(2(k_m − k_p)) [Eq. 17], volume limited
1 − q0 t'/(y_f L_v,PCM) [Eq. 19]). Assumptions: homogeneous composite with parallel k, quasi-steady front (Ste ≪ 1),
start at T_m, single melt. Run `python scripts/hoe2022_check.py` (~5 min); `results/hoe2022_check.csv`.

A. Single melt, their materials (octadecane / AlSi12, Table 1), 5 mm, 7.3 W/cm², our 1D solver from T_m, 0.025 steps:
| t' (s) | Hoe rate / vol | Hoe optimum | ours | T at ours / at Hoe (°C) |
|---|---|---|---|---|
| 2 | 0.499 / 0.832 | 0.499 | 0.525 | 30.82 / 30.82 |
| 4 | 0.499 / 0.664 | 0.499 | 0.525 | 33.38 / 33.40 |
| 6 | 0.499 / 0.497 | 0.497 | 0.525 | 35.72 / 35.78 |
| 8 | 0.499 / 0.329 | 0.329 | 0.400 | 38.85 / 39.68 |
| 10 | 0.499 / 0.161 | 0.161 | 0.250 | 44.63 / 50.51 |
Rate-limited regime: formula confirmed (within one grid step, < 0.06 K). Volume-limited regime: the true optimum has
0.07–0.09 more metal, and the formula's choice costs 0.8–5.9 K. Cause: the formula ignores sensible heat (QSS); at these
rises (~10–17 K) the metal and liquid store a fifth of the latent capacity, which delays exhaustion, so more metal
can be afforded. The formula is conservative on PCM volume, not on temperature.

B. Repeated pulses (Singh 2021 n-eicosane/Cu, 10 cycles, PCM fraction in 0.05 steps). Hoe predicts PCM 0.5 for every
Singh case (energy per pulse scales with height, so the volume limit is 0.58 metal for all three heights and the rate limit, 0.5, is lower).
- Full OFF-time (complete refreeze): cyclic optimum PCM 0.30–0.75, Hoe's 0.5 costs 0–1.0 K (curves are flat).
- OFF-time 75 %: optimum PCM 0.15 everywhere; Hoe's 0.5 costs 1.1–3.9 K.
- OFF-time 50 %: optimum is copper only (PCM 0); Hoe's 0.5 costs 4.1–7.6 K.
So the single-melt optimum holds while the PCM fully refreezes between pulses and fails, increasingly, once it does not:
the design rule must include the OFF-time, which is the point of the cyclic analysis (and of our GPU maps).

## Trace import check
`data/traces/laptop_idle_30s.csv`: 30 s of GTX 1650 nvidia-smi at 200 ms (137 samples, median spacing 0.21 s, 1–10 W).
`load_nvidia_smi`, `resample` (1 s) and `scale` (150–700 W) all work on it.

## Level 4: real GPU, GTX 1650 Mobile under local-LLM bursts — done 2026-12-17 (lumped sink; see limits)
Load: Qwen2.5-0.5B (Q4_K_M) on the CUDA build of llama.cpp, 2 streams of long-prompt completions; schedule 60 s idle, bursts
of 10, 10, 10, 30, 30, 60 s, then 240 s on and 240 s off (`scripts/record_llm_trace.py`, on AC power; on battery the driver
caps the card at 10 W). Trace: `data/traces/llm_bursts.csv` (+ `.schedule.json`), nvidia-smi at 100 ms, 8115 samples,
1–52 W (about 33 W plateau with spikes to 50 W during prompt processing), temperature.gpu 39–61 °C. Peak flux about 25 W/cm²
on the ~200 mm² TU117 die, six times the Oelkers maximum.

Model (`pcmsim.laptop`): 1D die (0.75 mm Si) / 50 µm grease / 1 mm Cu contact block, h_eff to a lumped heat-sink node
(C_s, R_s to ambient), optionally a slow second node (C_2, R_2: chassis, CPU side of the shared heat pipes). Fitted on the
bursts before the 240 s one; the 240 s burst and cool-down are blind (`scripts/gtx1650_llm_validation.py`, ~15 min).

| Model | RMS fit (K) | RMS blind (K) | 240 s peak, meas 61.1 °C | end of cool-down, meas 41.1 °C |
|---|---|---|---|---|
| 1 sink node | 0.81 | 3.1 | 57.4 | 38.3 |
| 2 nodes | 0.71 | 2.2 | 61.3 | 36.2 |
| 2 nodes, fit on whole trace (not blind) | 1.0 | 0.9 | 61.4 | 40.6 |

h_eff fits at 4.5–4.6e4 W/m²K in all three, R_s 0.26–0.30 K/W, C_s 56–77 J/K. The short bursts cannot identify the slow node
(its time constant is minutes): the two-node blind fit gets the peak but cools too far, and the whole-trace fit drives
T_amb to its 10 °C bound with C_2 R_2 ≈ 95 min, i.e. it is absorbing the fan curve (fan speed is not reported) and the CPU
share. So: die-side transient is well captured (fast bursts within 1 K), the sink side is a fitted lump, not physics.

What-ifs on the measured power trace with the whole-trace fit (RT44HC datasheet properties, melting range shifted; `results/gtx1650_llm_whatif.csv`):
- 1 mm finned paraffin (30 % Cu) between grease and contact block: +8.2 to +8.3 K on the peak for any T_m 35–60 °C;
  1 mm of copper there: +0.4 K. Same verdict as the data-center stack: latent heat in series with the die loses at real flux.
- 10 g / 30 g paraffin on the heat-sink node (UA 2 W/K assumed): −2.4 K / −2.9 K at best, only when T_m sits at the sink
  temperature (43–46 °C), not near the die temperature; < 0.5 K otherwise.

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

Fin–PCM contact resistance r_c (K m²/W) on every copper–hexadecane face (fin sides and gap floor), the one parameter fitted
to melting data: `scripts/fit_oelkers_contact.py` refits R1, R2 on the reference for each r_c, then scores the suppression
curve of ONE case (HeatFlux 4.25 W/cm², Tf 17.1 °C); `results/oelkers2026_contactfit.csv`. Optimum r_c = 2e-3
(suppression RMS 0.092 -> 0.084 K/W; peak 0.265 vs 0.267 K/W at 8.6 vs 10 s; 4e-3 already overshoots the timing). It does
not change the reference fit (0.031). `--r-c 0` gives the c_app-only run.

Calibration (reference curves at Tf = 25 °C, no melting; only R1 and R2 fitted; c_app = 3 J/K):
| Series | R1 (K m²/W) | R2 (K m²/W) | RMS Zth (K/W) | max (K/W) | RMS without c_app |
|---|---|---|---|---|---|
| HeatFlux | 1.7e-6 (at lower bound) | 4.56e-4 | 0.033 | 0.068 | 0.064 |
| ColdSideTemperature (reassembled stack) | 1.7e-6 (at lower bound) | 2.29e-4 | 0.020 | 0.042 | 0.034 |

Blind predictions (no refit; c_app = 3 J/K, r_c = 2e-3 fitted on the 4.25 W/cm² case only). In brackets: c_app only, then
the first run with neither:
- HeatFlux series (Tf 17.1 °C, 0.43–4.25 W/cm²): RMS Zth 0.062–0.115, mean 0.075 K/W (0.097, 0.113); suppression RMS mean
  0.063 (0.092, 0.119). Peak suppression within 8 % for 2.1–4.25 W/cm², 17 % at 1.28 (0.46 vs 0.39), 25–68 % over at
  0.43–0.85 W/cm²; peak time within 10–25 % for q ≥ 1.28 (e.g. 21 vs 27 s at 1.28; was 17 s), late by 45 % at 0.43.
- ColdSideTemperature series (Tf 3.4–20.1 °C, separately reassembled stack): RMS Zth 0.023–0.112, mean 0.055 K/W (0.056,
  0.067); the model correctly predicts no melting at Tf ≤ 5.3 and ≥ 18.1 °C and a window in between; the measured
  suppression is still smaller (peak ratio up to 2.0, was 2.8).
- Solid hexadecane k (0.143–0.35) and cp (1800–2210) change results by < 0.002 K/W; a rising cold side changes them by < 0.02.

Grid: production vs doubled cells 0.8 % in steady Zth; doubled steps < 0.2 %; coarse test grid 1.7 %.
(Before adding the graphite-sheet layer the steady Zth changed 7 % with grid, because heat left only through fin-tip cells.)

Main discrepancies and likely causes:
1. Model melted earlier and buffered more. Fill fraction and a tip film fix the size but move the peak earlier, so they
   do not explain it (`results/oelkers2026_fillfit.csv`); the IJHMT paper says the fins are fully impregnated, so fill = 1.
   The apparatus mass (from the paper) explains part of the delay; a fin–PCM contact resistance (fitted) explains most of
   the rest. But r_c = 2e-3 K m²/W is large: it equals ~50 µm of air or ~0.3 mm of hexadecane, against typical
   solid–liquid contact values of 1e-5–1e-4. Read it as an effective lump for slow heat entry into the gap, plausibly
   shrinkage voids at the fin walls when hexadecane freezes (~10 % volume), plus anything the 2D model misses (rubber
   spacer as a growing diffusive capacity, c_app scanning up to 6 J/K also helped). Do not quote it as a contact
   property. The remaining low-flux overprediction (25–68 % at ≤ 0.85 W/cm²) is where a lumped r_c cannot help.
2. Measured melting runs end at a 0.05–0.1 K/W higher steady Zth than the reference; the model has none. Plausible cause:
   solid hexadecane near the cold plate shrinks (~10 % on freezing) and raises the contact resistance at the TIM, which the
   paper says the PCM partly acts as. Not modelled.
3. R1 still sits at its lower bound with c_app = 3 J/K. The IJHMT paper reports 1.8 g of silver epoxy (k 0.9 W/mK measured,
   2.5 datasheet) under the heater, so the bond is thick; the thermocouple sits between heater and spreader, inside the bond,
   so R1 seen by Th is small. Consistent, not resolved.

Verdict: the solver reproduces the existence, timing order and Tf window of melt-driven Zth suppression without tuning to
melting data. With the apparatus mass the authors report and one effective fin–PCM resistance fitted on a single case, it
predicts the other HeatFlux cases' suppression peak within 8–17 % and its timing within 10–25 % for q ≥ 1.28 W/cm²; low
flux and the reassembled ColdSideTemperature stack are still overpredicted (up to 2x). Good enough for comparative claims;
absolute claims only within the tested 1.3–4.3 W/cm² (GPU dies run at tens of W/cm², untested); the r_c value itself is a fitted lump, not a measured property.

