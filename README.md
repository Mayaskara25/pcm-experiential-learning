# PCM-assisted transient cooling: simulator

EL Phase-I project, "Computational Thermal Management Using Nano-Enhanced Phase Change Materials".
A 2D transient conduction and enthalpy phase-change solver in Python, for a PCM module on a chip heat sink.
It asks when a PCM layer (pure, filler-enhanced, or a different PCM family) beats a plain copper block under realistic, bursty GPU workloads, and which material and melting point to pick.

This README is the hand-off document. It says what has been decided, what exists, and what to do next.

## Status (2026-12-17, solver core done)

| Item | State | Where |
|---|---|---|
| Phase-I deck | Done (names/mentor still placeholders; gap slide needs the new text below) | `reference/PCM_Experiential_Learning_Phase_I.pptx` |
| UI mockup (clickable, light/dark, 3D view) | Done, illustrative data only | `design/mockup/Main.dc.html`, live: https://claude.ai/artifact/88AFQEcgvUzVgvgtEsERDY |
| Literature review, round 1 (abstract-level) | Done, superseded on gaps | `docs/literature-review.md` |
| Literature review, IEEE Xplore (gap stress-test, 12 full texts) | Done | `docs/literature-review-ieee.md` |
| Literature review, materials gaps (M1–M3) | Done | `docs/literature-review-materials.md` |
| Literature review, slurries and PC-TIMs | Done | `docs/literature-review-pcs-pctim.md` |
| Solver core (session 1) | Done: implicit 2D enthalpy solver, 20 tests pass (Stefan front within 2 %, steady conduction exact, energy residual about 1e-10 relative) | `src/pcmsim/`, `tests/` |
| Study tooling (part of session 3) | Done: GPU stack builder with copper baselines, periodic-steady-state runner, melting-point window, workloads incl. nvidia-smi import, rainflow, parallel sweep, demo figures | `cases.py`, `study.py`, `design.py`, `sweep.py`, `scripts/demo_figures.py`, `configs/n1_map_example.yaml` |
| Validation vs Singh 2021 (code-to-code) | Done: 21 Fig. 9 points mean 0.32 °C, max 1.7 °C; 48 Fig. 11 points mean 0.19 °C, max 0.84 °C (references read by eye) | `docs/validation.md`, `scripts/validate_singh2021.py` |
| Validation vs Oelkers 2026 (experiment) | Done: with the 3 J/K heater-side mass (from IJHMT 2026) and one fin–PCM contact resistance fitted on a single case (2e-3 K m²/W, an effective lump), blind HeatFlux peaks within 8–17 % and timing within 10–25 % for q ≥ 1.28 W/cm²; mean RMS 0.075 (HF), 0.055 K/W (CST); low flux still up to 2x over | `data/benchmarks/oelkers2026/`, `docs/validation.md` |
| Real-GPU test (GTX 1650 Mobile, local LLM bursts, ~25 W/cm²) | Done: fit on short bursts, 240 s burst blind: RMS 2.2 K, peak 61.3 vs 61.1 °C (2-node sink; cool-down 5 K low, sink side is a fitted lump). What-if: 1 mm PCM layer under the block +8 K, sink-side PCM −2 to −3 K only with T_m at sink temperature | `src/pcmsim/laptop.py`, `scripts/record_llm_trace.py`, `scripts/gtx1650_llm_validation.py`, `data/traces/llm_bursts.csv` |
| Validation vs Hoe 2022 single-melt optimum | Done: rate-limited optimum confirmed (< 0.06 K); volume-limited formula picks 0.07–0.09 too little metal (ignores sensible heat, costs 0.8–5.9 K); under repeated pulses it holds with full refreeze (≤ 1 K) but costs 1–4 K at 75 % and 4–8 K at 50 % OFF-time, where the optimum moves to PCM 0.15 and copper only | `scripts/hoe2022_check.py`, `docs/validation.md` |
| Coolant/slurry model | Done: segmented channel coupled to 2D stacks, equal-pumping-power solver, Shah & London correlations, Nu-enhancement break-even study | `coolant.py`, `scripts/compare_coolants.py`, `scripts/slurry_breakeven.py` |
| Coolant loop + PCM tank model | Done | `loop.py`, `scripts/loop_buffer_study.py` |
| Supercooling (nucleation hysteresis) | Done | `solver.py`, `tests/test_supercooling.py` |
| Anisotropic k and aligned-fibre composites | Done | `materials.py`, `tests/test_anisotropy.py` |
| Dashboard (session 4) | Done: NiceGUI app with case tree, properties, Temperature / Liquid fraction / 3D / Mesh / Compare tabs, playback, charts, dark mode. Missing vs mockup: bundled IBM Plex fonts, menu bar, saved cases, exports; trace upload untested | `src/pcmsim/app/` |
| Material property table | PCMs used in the studies now from datasheets/measurements: Rubitherm RT35HC, RT44HC, RT55, RT70HC (data sheets 21.01.2026; L derived as capacity − cp·15 K), Field's metal and In/Bi/Sn alloys (Maiorine 2025), hexadecane (Oelkers). paraffin_35/70, gallium, NPG remain placeholders (tests only) | `data/materials/properties.csv` |
| Benchmark data | Done: Singh 2021 Figs. 9 and 11 (by eye), Oelkers 2026 Zth set (Zenodo, local), own GTX 1650 LLM trace | `data/benchmarks/`, `data/traces/` |
| Main maps with datasheet properties (session 3) | Done 2026-12-17: N1+M1 map (720 runs) — best paraffin layer loses to equal-volume Cu at all 48 (h, period, duty) by 2–9 K; real materials (432 runs) — RT55/RT70HC lose 9–28 K, Field's metal wins 1.7 K in 2/144; slurry break-even F_Nu 1.0–1.3; loop PCM tank ≤ 1.8 K, step delay 4x; LLM trace at 700 W: paraffin +18–19 K, Field's +5.9 K | `configs/n1_tm_map.yaml`, `configs/n1_real_materials.yaml`, `scripts/llm_trace_datacenter.py`, `results/` |
| Paper draft (conference length) | Done 2026-12-17: 6 pages, two-column; figures regenerated by `paper/make_figures.py` | `paper/main.tex`, `paper/main.pdf` |

## Research framing (decided 2026-12-17, replaces G1–G3 lead)

The IEEE review found that the original lead gaps are largely covered:
- pulsed/cyclic PCM heat sinks since 2012 (Saha & Dutta 2012, Stupar 2012, TCPMT);
- re-solidification as the design rule (Saha & Dutta 2012; critical OFF-time in Singh et al. 2021);
- load-dependent optimal filler fraction: **Singh et al. 2021, IEEE TCPMT, doi:10.1109/TCPMT.2021.3108054** is almost our original plan (2D, conduction-only, Stefan-checked, filler sweep under ON/OFF pulses). Cite it, reproduce it, go beyond it.
- closed-form single-melt optimal filler fraction (Hoe et al. 2022); joint melting-temperature + filler optimisation for building thermal storage (James et al. 2022);
- RC models with a PCM element (Stupar 2012, Zhang X. 2026).

**Lead question (decided 2026-12-17): where should the latent heat go in a GPU cooling stack?**
Compare, at equal pumping power and under bursty GPU loads:
1. **PCM layer in the heat path** (finned/composite buffer between TIM and lid) vs equal-volume and equal-mass copper. First runs: it loses by 5–60 K at cold-plate h and wins by a few K only at weak cooling with partial melting (the N1 map).
2. **Phase-change slurry coolant** (microencapsulated PCM in the cold-plate loop). Steady-state slurry cold plates are well studied (e.g. Dave et al. 2026, TCPMT); no transient/bursty, GPU or equal-pumping-power study was found (`docs/literature-review-pcs-pctim.md`). The slurry can only absorb the coolant's sensible temperature rise (a few K), not the convective film ΔT, and its viscosity costs pumping power.
3. **Water** at equal pumping power, as the baseline.

The melting-point window (M1) applies to both: for the buffer layer, between idle refreeze and throttle; for the slurry, between the idle and burst outlet temperatures. Real GPU traces go on the maps; a junction temperature-cycle count is reported as a relative stress measure. Phase-change TIMs appear only as a two-state TIM resistance in a sensitivity study (latent storage in a 50 µm film buffers about 10 ms).

Secondary results: how far the optimal filler fraction moves with the k(φ) model (a design band, not one number), and where Hoe 2022's single-melt optimum fails under repeated pulses.

Suggested research gap text for slide 7:
> PCM buffering under pulsed loads, and phase-change slurry coolants under steady loads, are each well studied. For liquid-cooled data-center GPUs with bursty workloads, it is not known where latent heat helps at all: in a PCM layer in the heat path, in the coolant as a slurry, or nowhere, compared with copper and water at equal pumping power. We map when each option wins, with which material and melting point, using a verified open 2D enthalpy solver coupled to a coolant-channel model.

Target venue: ITherm or THERMINIC (check the next deadlines), then an extended version in IEEE TCPMT.

Limitations to state openly: 2D only, conduction only (justified for composites; pure paraffin flagged as indicative), no long-term degradation, laptop GPU trace shapes scaled up, literature properties, supercooling modelled simply.

Deck fixes still to do:
- Fill in names and mentor (slide 2).
- Replace slide 7 gap text with the text above.
- Slide 6: [1] Said 2024 is a general thermal energy storage review. [3] Ang 2024 is about PCM heat sinks for thermoelectric devices. Add Singh 2021 as the closest prior work.
- Say "filler-enhanced", not "nano", for graphite and copper foam.
- "End of first year" on slide 15 vs the 10-week plan: make them match.

## Technical decisions

- **State variable is enthalpy H.** Get T and liquid fraction from H. Melting happens over a range (Ts to Tl), e.g. 33 to 37 °C for a 35 °C paraffin.
- **Implicit time stepping by default** (`scipy.sparse`, backward Euler with enthalpy iteration). With a copper block in the domain, explicit stepping needs dt of order 10 µs, which is too slow for thousands of map runs. Keep an explicit solver only as a cross-check on small cases. Use Numba if needed; run map sweeps in parallel across CPU cores.
- **Energy balance logged every step.** Heat in − heat out = change in stored enthalpy, and the residual is reported.
- **Boundary conditions.** The chip is a prescribed heat source at the bottom. The cooled face uses an effective h(T − T_coolant), swept from air-level (10–100 W/m²K) to cold-plate level (10³–10⁴ W/m²K). Thermal interface resistance is a swept parameter.
- **Baselines.** No PCM; equal-volume copper (and aluminium) block; equal-mass copper block.
- **Materials.** A property table (Tm range, latent heat per volume, k, ρ, cp, supercooling) for: paraffins, sugar alcohols, low-melting metals (Field's metal, Ga/In/Bi/Sn alloys; Maiorine 2025 has data), solid-solid PCMs (e.g. neopentyl glycol). Supercooling is a lower refreeze temperature. Sugar-alcohol and solid-solid properties still need checking.
- **Filler property models, with a sensitivity band:**
  - conductivity k(φ): parallel (for the Singh 2021 reproduction), Maxwell–Eucken with an interface knock-down, Hashin–Shtrikman bounds, and one measured expanded-graphite curve;
  - density and cp: mass-weighted mixing;
  - latent heat: L(φ) = L0(1 − φ_mass).
- **Validation, four levels:**
  1. 1D Stefan problem against the analytic (Neumann) solution;
  2. energy-balance closure;
  3. code-to-code reproduction of Singh et al. 2021 trends (Figs. 9–11), and Hoe et al. 2022's closed-form single-melt optimal fraction;
  4. the open Oelkers et al. 2026 Zth(t) dataset (Zenodo, doi:10.5281/zenodo.23852372; read its README for geometry and boundary conditions). No digitizing needed. Husainy 2026 only as an optional check of the convection limitation.
- **GPU is not used for solving.** NumPy/SciPy on the CPU is enough.
- **Workloads:** step, square-wave bursts at several duty cycles, synthetic iteration-scale square waves (0.1–10 s periods) for AI-training compute/communication swings, and recorded GPU traces. Record a trace with:
  ```bash
  nvidia-smi --query-gpu=timestamp,power.draw,utilization.gpu,temperature.gpu --format=csv,nounits -lms 200 > data/traces/<name>.csv
  ```
  Use the trace shape only, scaled to data-center power (300 to 700 W). State the sampling limit (about 100–200 ms at best).
- **Run to periodic steady state:** repeat cycles until the change in peak temperature between cycles is below 0.1 K. Report the steady-state peak, the cycles needed and the drift.
- **Metrics:**
  - steady-state peak chip temperature, and ΔT_peak vs the copper baselines;
  - time above a critical temperature (e.g. 85 °C);
  - liquid fraction vs time;
  - re-solidification (recovery) time and minimum idle time for full recovery;
  - junction temperature-cycle count (rainflow) with and without PCM;
  - steady-state penalty (extra resistance of the PCM layer at constant power);
  - dimensionless groups: burst Fourier number, duty cycle, Stefan, Biot, pulse-energy / latent-capacity ratio.
- **UI:** a NiceGUI (or Dash) browser app that runs offline. Rebuild the mockup's layout:
  - project tree, viewport, properties panel;
  - Temperature, Liquid fraction, 3D, Mesh and Compare tabs;
  - playback bar;
  - charts for probe temperature, liquid fraction and energy balance;
  - light theme by default, IBM Plex fonts, turbo colormap with a white melt-front line.

  The 3D view can use Plotly in Python. An RC model fitted to the solver may be added as a fast preview tool in the app; it is not a research claim.

## Layout
- `src/pcmsim/`: `materials.py`, `grid.py`, `solver.py`, `workloads.py`, `metrics.py`, `viz.py`
- `tests/`: `test_stefan.py`, `test_energy_balance.py`, `test_steady_conduction.py`
- `configs/`: one YAML per case (geometry, material, workload, boundary conditions)
- `data/benchmarks/`: Oelkers 2026 dataset, Singh 2021 reference values
- `data/materials/`: PCM property table with sources
- `data/traces/`: recorded GPU power traces
- `notebooks/`: exploration only; the code they use lives in `src/`
- `design/mockup/`: UI mockup source (reference for the real app)
- `docs/`: literature reviews, later the report
- `results/`: generated output, not tracked

## Session plan (about 5 hours each)

1. **Solver core.** Done when all tests pass and the first temperature map renders.
   - Materials table and filler models.
   - 1D enthalpy solver plus the Stefan test.
   - 2D implicit solver with energy-balance logging.
   - Steady-conduction test.
2. **Validation.**
   - Reproduce Singh 2021 trends and Hoe 2022's single-melt optimum.
   - Compare with the Oelkers 2026 dataset.
   - Grid and time-step convergence table.
3. **Study.**
   - Workloads (square waves, synthetic AI swings, trace import) and metrics, run to periodic steady state.
   - Melting-point window vs coolant temperature.
   - PCM vs copper map over burst length × duty cycle × h, per PCM family, with the k(φ) band.
   - Traces on the map; equivalent-square-wave check; temperature-cycle counts.
4. **App.** Build the NiceGUI dashboard from the mockup on top of the real solver.
5. **Buffer and polish.** Figures for slides and the paper; optional RC preview model.

**Team tasks before session 2:**
- Find the Oelkers 2026 spreader geometry (dataset is downloaded; see `docs/validation.md`).
- Optional: re-digitize Singh 2021 Figs. 9 and 11 with WebPlotDigitizer (by-eye values are in `data/benchmarks/singh2021/`; agreement is already within reading error).
- Build `data/materials/` property table with sources: paraffins, sugar alcohols, low-melting metals (Maiorine 2025), solid-solid PCMs, fillers.
- Record 3 or 4 GPU traces into `data/traces/`: training, inference, steady and step.
- Check ITherm / THERMINIC submission deadlines.

## How to run

```bash
uv venv --system-site-packages .venv && uv pip install --python .venv/bin/python -e ".[dev,app]"
```
```bash
.venv/bin/python -m pytest -q
```
```bash
.venv/bin/python -m pcmsim.sweep configs/n1_map_example.yaml
```
```bash
.venv/bin/python scripts/demo_figures.py results/n1_map_example.csv
```

Real-GPU test (needs AC power; records ~15 min of LLM bursts on the GTX 1650, then fits and predicts, ~15 min):
```bash
.venv/bin/python scripts/record_llm_trace.py
```
```bash
.venv/bin/python scripts/gtx1650_llm_validation.py
```

Dashboard (offline, http://127.0.0.1:8080):
```bash
.venv/bin/python -m pcmsim.app
```

Speed: one PCM-vs-copper comparison (4 periodic runs) takes about 2 s; the 30-point example sweep takes about 30 s on 8 cores.

## Model notes and known gaps

- Slurry vs water (2026-12-17, placeholder particle properties, 800 mm² die, 700 W bursts, 50 channels 0.3 x 2 mm, water 1.5 L/min, Shah & London laminar correlations): at equal pumping power a slurry with no Nu enhancement is 0.1–4.6 K hotter at the junction (worse with higher particle fraction). Break-even needs a Nu enhancement of only 1.0–1.3x, and at 1.5x it wins by 2–10 K, so the outcome rests on the near-wall melting enhancement. No validated straight-microchannel correlation was found (classic ones are circular-tube, Charunyakorn 1991 / Goel 1994); an apparent-heat-capacity estimate gives 1.0–1.1x at GPU heat flux, so in straight channels the slurry roughly breaks even at best. Dave et al. 2026 (TCPMT) report about 3.8x the straight-channel h with herringbone channels, so a slurry only pays off together with a mixing-enhanced cold plate (`docs/data-extraction-round4.md`). The coolant spends milliseconds in the cold plate, so for bursts of 10 s and longer the slurry acts as a steady heat-capacity gain, not a transient buffer; any burst buffering would have to come from the loop/reservoir volume (not modelled). Run `scripts/slurry_breakeven.py`.
- Coolant loop (2026-12-17, `scripts/loop_buffer_study.py`; HX eps 0.7 to 30 °C facility water, 0.1 L pipes, 0.5 L reservoir, placeholder PCM): a PCM tank in the loop cuts the burst peak by up to about 1.8 K at 300–1200 s periods and holds the junction below (steady peak − 1 K) up to about 4x longer after a 700 W step (579 s vs 155 s); at 10–60 s periods nothing in the loop helps (inlet swing < 1.5 K). A slurry throughout the loop is worse than water in every case (+0.4 to +1.7 K). Band placement and capsule UA (5–80 W/K) are assumptions.

- Geometry: half unit cell of a finned buffer layer (copper fin + PCM) between die/TIM and lid, uniform heating, cold plate as an effective h on the lid. Default dimensions in `cases.GPUStack` are assumptions, not product data.
- Main result (datasheet properties, 2026-12-17): a finned paraffin layer in series with the die never beats equal-volume copper at cold-plate h 1e4–1e5 W/m²K (best case +2.0 K, at h 1e4 where the copper stack already peaks at 116 °C); the best fin fraction is always the largest tried (0.5). Only Field's metal wins, narrowly. Latent heat helps where temperature is set by a capacity (heat sink, coolant inventory) with T_m matched to that node. The older placeholder demo maps (`demo_dT_map_h3e+03.png`) showed a window at h ~3e3, which is not a liquid-cooled regime at 700 W.
- Melting-point window (`design.melting_window`) is a 1D estimate; the 2D runs check it.
- Not yet modelled: solid-solid PCMs are treated as melting with no volume change, natural convection. Fin–PCM contact resistance is available (`Model(contact=...)`) but has no measured value; Oelkers fit gives an effective 2e-3 K m²/W.

## Next step

1. Team review of `paper/main.pdf`: author names, affiliation, repository link, and the claims in the Discussion. Then pick the venue (ITherm/THERMINIC deadlines) and switch to `IEEEtran` (one line in `paper/main.tex`).
2. Optional strengthening: re-digitize Singh Figs. 9 and 11 with WebPlotDigitizer; measure or find a slurry Nusselt enhancement for straight microchannels; a data-centre training trace; a heat-sink-side PCM experiment on the laptop.

## Research framing (decided 2026-12-17, replaces G1–G3 lead)

The IEEE review found that the original lead gaps are largely covered:
- pulsed/cyclic PCM heat sinks since 2012 (Saha & Dutta 2012, Stupar 2012, TCPMT);
- re-solidification as the design rule (Saha & Dutta 2012; critical OFF-time in Singh et al. 2021);
- load-dependent optimal filler fraction: **Singh et al. 2021, IEEE TCPMT, doi:10.1109/TCPMT.2021.3108054** is almost our original plan (2D, conduction-only, Stefan-checked, filler sweep under ON/OFF pulses). Cite it, reproduce it, go beyond it.
- closed-form single-melt optimal filler fraction (Hoe et al. 2022); joint melting-temperature + filler optimisation for building thermal storage (James et al. 2022);
- RC models with a PCM element (Stupar 2012, Zhang X. 2026).

**Lead question (decided 2026-12-17): where should the latent heat go in a GPU cooling stack?**
Compare, at equal pumping power and under bursty GPU loads:
1. **PCM layer in the heat path** (finned/composite buffer between TIM and lid) vs equal-volume and equal-mass copper. First runs: it loses by 5–60 K at cold-plate h and wins by a few K only at weak cooling with partial melting (the N1 map).
2. **Phase-change slurry coolant** (microencapsulated PCM in the cold-plate loop). Steady-state slurry cold plates are well studied (e.g. Dave et al. 2026, TCPMT); no transient/bursty, GPU or equal-pumping-power study was found (`docs/literature-review-pcs-pctim.md`). The slurry can only absorb the coolant's sensible temperature rise (a few K), not the convective film ΔT, and its viscosity costs pumping power.
3. **Water** at equal pumping power, as the baseline.

The melting-point window (M1) applies to both: for the buffer layer, between idle refreeze and throttle; for the slurry, between the idle and burst outlet temperatures. Real GPU traces go on the maps; a junction temperature-cycle count is reported as a relative stress measure. Phase-change TIMs appear only as a two-state TIM resistance in a sensitivity study (latent storage in a 50 µm film buffers about 10 ms).

Secondary results: how far the optimal filler fraction moves with the k(φ) model (a design band, not one number), and where Hoe 2022's single-melt optimum fails under repeated pulses.

Suggested research gap text for slide 7:
> PCM buffering under pulsed loads, and phase-change slurry coolants under steady loads, are each well studied. For liquid-cooled data-center GPUs with bursty workloads, it is not known where latent heat helps at all: in a PCM layer in the heat path, in the coolant as a slurry, or nowhere, compared with copper and water at equal pumping power. We map when each option wins, with which material and melting point, using a verified open 2D enthalpy solver coupled to a coolant-channel model.

Target venue: ITherm or THERMINIC (check the next deadlines), then an extended version in IEEE TCPMT.

Limitations to state openly: 2D only, conduction only (justified for composites; pure paraffin flagged as indicative), no long-term degradation, laptop GPU trace shapes scaled up, literature properties, supercooling modelled simply.

Deck fixes still to do:
- Fill in names and mentor (slide 2).
- Replace slide 7 gap text with the text above.
- Slide 6: [1] Said 2024 is a general thermal energy storage review. [3] Ang 2024 is about PCM heat sinks for thermoelectric devices. Add Singh 2021 as the closest prior work.
- Say "filler-enhanced", not "nano", for graphite and copper foam.
- "End of first year" on slide 15 vs the 10-week plan: make them match.

## Technical decisions

- **State variable is enthalpy H.** Get T and liquid fraction from H. Melting happens over a range (Ts to Tl), e.g. 33 to 37 °C for a 35 °C paraffin.
- **Implicit time stepping by default** (`scipy.sparse`, backward Euler with enthalpy iteration). With a copper block in the domain, explicit stepping needs dt of order 10 µs, which is too slow for thousands of map runs. Keep an explicit solver only as a cross-check on small cases. Use Numba if needed; run map sweeps in parallel across CPU cores.
- **Energy balance logged every step.** Heat in − heat out = change in stored enthalpy, and the residual is reported.
- **Boundary conditions.** The chip is a prescribed heat source at the bottom. The cooled face uses an effective h(T − T_coolant), swept from air-level (10–100 W/m²K) to cold-plate level (10³–10⁴ W/m²K). Thermal interface resistance is a swept parameter.
- **Baselines.** No PCM; equal-volume copper (and aluminium) block; equal-mass copper block.
- **Materials.** A property table (Tm range, latent heat per volume, k, ρ, cp, supercooling) for: paraffins, sugar alcohols, low-melting metals (Field's metal, Ga/In/Bi/Sn alloys; Maiorine 2025 has data), solid-solid PCMs (e.g. neopentyl glycol). Supercooling is a lower refreeze temperature. Sugar-alcohol and solid-solid properties still need checking.
- **Filler property models, with a sensitivity band:**
  - conductivity k(φ): parallel (for the Singh 2021 reproduction), Maxwell–Eucken with an interface knock-down, Hashin–Shtrikman bounds, and one measured expanded-graphite curve;
  - density and cp: mass-weighted mixing;
  - latent heat: L(φ) = L0(1 − φ_mass).
- **Validation, four levels:**
  1. 1D Stefan problem against the analytic (Neumann) solution;
  2. energy-balance closure;
  3. code-to-code reproduction of Singh et al. 2021 trends (Figs. 9–11), and Hoe et al. 2022's closed-form single-melt optimal fraction;
  4. the open Oelkers et al. 2026 Zth(t) dataset (Zenodo, doi:10.5281/zenodo.23852372; read its README for geometry and boundary conditions). No digitizing needed. Husainy 2026 only as an optional check of the convection limitation.
- **GPU is not used for solving.** NumPy/SciPy on the CPU is enough.
- **Workloads:** step, square-wave bursts at several duty cycles, synthetic iteration-scale square waves (0.1–10 s periods) for AI-training compute/communication swings, and recorded GPU traces. Record a trace with:
  ```bash
  nvidia-smi --query-gpu=timestamp,power.draw,utilization.gpu,temperature.gpu --format=csv,nounits -lms 200 > data/traces/<name>.csv
  ```
  Use the trace shape only, scaled to data-center power (300 to 700 W). State the sampling limit (about 100–200 ms at best).
- **Run to periodic steady state:** repeat cycles until the change in peak temperature between cycles is below 0.1 K. Report the steady-state peak, the cycles needed and the drift.
- **Metrics:**
  - steady-state peak chip temperature, and ΔT_peak vs the copper baselines;
  - time above a critical temperature (e.g. 85 °C);
  - liquid fraction vs time;
  - re-solidification (recovery) time and minimum idle time for full recovery;
  - junction temperature-cycle count (rainflow) with and without PCM;
  - steady-state penalty (extra resistance of the PCM layer at constant power);
  - dimensionless groups: burst Fourier number, duty cycle, Stefan, Biot, pulse-energy / latent-capacity ratio.
- **UI:** a NiceGUI (or Dash) browser app that runs offline. Rebuild the mockup's layout:
  - project tree, viewport, properties panel;
  - Temperature, Liquid fraction, 3D, Mesh and Compare tabs;
  - playback bar;
  - charts for probe temperature, liquid fraction and energy balance;
  - light theme by default, IBM Plex fonts, turbo colormap with a white melt-front line.

  The 3D view can use Plotly in Python. An RC model fitted to the solver may be added as a fast preview tool in the app; it is not a research claim.

## Layout
- `src/pcmsim/`: `materials.py`, `grid.py`, `solver.py`, `workloads.py`, `metrics.py`, `viz.py`
- `tests/`: `test_stefan.py`, `test_energy_balance.py`, `test_steady_conduction.py`
- `configs/`: one YAML per case (geometry, material, workload, boundary conditions)
- `data/benchmarks/`: Oelkers 2026 dataset, Singh 2021 reference values
- `data/materials/`: PCM property table with sources
- `data/traces/`: recorded GPU power traces
- `notebooks/`: exploration only; the code they use lives in `src/`
- `design/mockup/`: UI mockup source (reference for the real app)
- `docs/`: literature reviews, later the report
- `results/`: generated output, not tracked

## Session plan (about 5 hours each)

1. **Solver core.** Done when all tests pass and the first temperature map renders.
   - Materials table and filler models.
   - 1D enthalpy solver plus the Stefan test.
   - 2D implicit solver with energy-balance logging.
   - Steady-conduction test.
2. **Validation.**
   - Reproduce Singh 2021 trends and Hoe 2022's single-melt optimum.
   - Compare with the Oelkers 2026 dataset.
   - Grid and time-step convergence table.
3. **Study.**
   - Workloads (square waves, synthetic AI swings, trace import) and metrics, run to periodic steady state.
   - Melting-point window vs coolant temperature.
   - PCM vs copper map over burst length × duty cycle × h, per PCM family, with the k(φ) band.
   - Traces on the map; equivalent-square-wave check; temperature-cycle counts.
4. **App.** Build the NiceGUI dashboard from the mockup on top of the real solver.
5. **Buffer and polish.** Figures for slides and the paper; optional RC preview model.

**Team tasks before session 2:**
- Find the Oelkers 2026 spreader geometry (dataset is downloaded; see `docs/validation.md`).
- Optional: re-digitize Singh 2021 Figs. 9 and 11 with WebPlotDigitizer (by-eye values are in `data/benchmarks/singh2021/`; agreement is already within reading error).
- Build `data/materials/` property table with sources: paraffins, sugar alcohols, low-melting metals (Maiorine 2025), solid-solid PCMs, fillers.
- Record 3 or 4 GPU traces into `data/traces/`: training, inference, steady and step.
- Check ITherm / THERMINIC submission deadlines.

## How to run

```bash
uv venv --system-site-packages .venv && uv pip install --python .venv/bin/python -e ".[dev,app]"
```
```bash
.venv/bin/python -m pytest -q
```
```bash
.venv/bin/python -m pcmsim.sweep configs/n1_map_example.yaml
```
```bash
.venv/bin/python scripts/demo_figures.py results/n1_map_example.csv
```

Real-GPU test (needs AC power; records ~15 min of LLM bursts on the GTX 1650, then fits and predicts, ~15 min):
```bash
.venv/bin/python scripts/record_llm_trace.py
```
```bash
.venv/bin/python scripts/gtx1650_llm_validation.py
```

Dashboard (offline, http://127.0.0.1:8080):
```bash
.venv/bin/python -m pcmsim.app
```

Speed: one PCM-vs-copper comparison (4 periodic runs) takes about 2 s; the 30-point example sweep takes about 30 s on 8 cores.

## Model notes and known gaps

- Slurry vs water (2026-12-17, placeholder particle properties, 800 mm² die, 700 W bursts, 50 channels 0.3 x 2 mm, water 1.5 L/min, Shah & London laminar correlations): at equal pumping power a slurry with no Nu enhancement is 0.1–4.6 K hotter at the junction (worse with higher particle fraction). Break-even needs a Nu enhancement of only 1.0–1.3x, and at 1.5x it wins by 2–10 K, so the outcome rests on the near-wall melting enhancement. No validated straight-microchannel correlation was found (classic ones are circular-tube, Charunyakorn 1991 / Goel 1994); an apparent-heat-capacity estimate gives 1.0–1.1x at GPU heat flux, so in straight channels the slurry roughly breaks even at best. Dave et al. 2026 (TCPMT) report about 3.8x the straight-channel h with herringbone channels, so a slurry only pays off together with a mixing-enhanced cold plate (`docs/data-extraction-round4.md`). The coolant spends milliseconds in the cold plate, so for bursts of 10 s and longer the slurry acts as a steady heat-capacity gain, not a transient buffer; any burst buffering would have to come from the loop/reservoir volume (not modelled). Run `scripts/slurry_breakeven.py`.
- Coolant loop (2026-12-17, `scripts/loop_buffer_study.py`; HX eps 0.7 to 30 °C facility water, 0.1 L pipes, 0.5 L reservoir, placeholder PCM): a PCM tank in the loop cuts the burst peak by up to about 1.8 K at 300–1200 s periods and holds the junction below (steady peak − 1 K) up to about 4x longer after a 700 W step (579 s vs 155 s); at 10–60 s periods nothing in the loop helps (inlet swing < 1.5 K). A slurry throughout the loop is worse than water in every case (+0.4 to +1.7 K). Band placement and capsule UA (5–80 W/K) are assumptions.

- Geometry: half unit cell of a finned buffer layer (copper fin + PCM) between die/TIM and lid, uniform heating, cold plate as an effective h on the lid. Default dimensions in `cases.GPUStack` are assumptions, not product data.
- Main result (datasheet properties, 2026-12-17): a finned paraffin layer in series with the die never beats equal-volume copper at cold-plate h 1e4–1e5 W/m²K (best case +2.0 K, at h 1e4 where the copper stack already peaks at 116 °C); the best fin fraction is always the largest tried (0.5). Only Field's metal wins, narrowly. Latent heat helps where temperature is set by a capacity (heat sink, coolant inventory) with T_m matched to that node. The older placeholder demo maps (`demo_dT_map_h3e+03.png`) showed a window at h ~3e3, which is not a liquid-cooled regime at 700 W.
- Melting-point window (`design.melting_window`) is a 1D estimate; the 2D runs check it.
- Not yet modelled: solid-solid PCMs are treated as melting with no volume change, natural convection. Fin–PCM contact resistance is available (`Model(contact=...)`) but has no measured value; Oelkers fit gives an effective 2e-3 K m²/W.

## Next step

1. Replace the placeholder paraffin rows in `data/materials/properties.csv` with datasheet values (RT-series or similar), and mark each row `verified` with a source.
2. Run the full N1 (PCM layer vs copper) and M1 (melting-point window) maps, the slurry and loop studies with those properties, and put the GTX 1650 LLM trace on them.
4. Write the paper (ITherm/THERMINIC length first).

## Research framing (decided 2026-12-17, replaces G1–G3 lead)

The IEEE review found that the original lead gaps are largely covered:
- pulsed/cyclic PCM heat sinks since 2012 (Saha & Dutta 2012, Stupar 2012, TCPMT);
- re-solidification as the design rule (Saha & Dutta 2012; critical OFF-time in Singh et al. 2021);
- load-dependent optimal filler fraction: **Singh et al. 2021, IEEE TCPMT, doi:10.1109/TCPMT.2021.3108054** is almost our original plan (2D, conduction-only, Stefan-checked, filler sweep under ON/OFF pulses). Cite it, reproduce it, go beyond it.
- closed-form single-melt optimal filler fraction (Hoe et al. 2022); joint melting-temperature + filler optimisation for building thermal storage (James et al. 2022);
- RC models with a PCM element (Stupar 2012, Zhang X. 2026).

**Lead question (decided 2026-12-17): where should the latent heat go in a GPU cooling stack?**
Compare, at equal pumping power and under bursty GPU loads:
1. **PCM layer in the heat path** (finned/composite buffer between TIM and lid) vs equal-volume and equal-mass copper. First runs: it loses by 5–60 K at cold-plate h and wins by a few K only at weak cooling with partial melting (the N1 map).
2. **Phase-change slurry coolant** (microencapsulated PCM in the cold-plate loop). Steady-state slurry cold plates are well studied (e.g. Dave et al. 2026, TCPMT); no transient/bursty, GPU or equal-pumping-power study was found (`docs/literature-review-pcs-pctim.md`). The slurry can only absorb the coolant's sensible temperature rise (a few K), not the convective film ΔT, and its viscosity costs pumping power.
3. **Water** at equal pumping power, as the baseline.

The melting-point window (M1) applies to both: for the buffer layer, between idle refreeze and throttle; for the slurry, between the idle and burst outlet temperatures. Real GPU traces go on the maps; a junction temperature-cycle count is reported as a relative stress measure. Phase-change TIMs appear only as a two-state TIM resistance in a sensitivity study (latent storage in a 50 µm film buffers about 10 ms).

Secondary results: how far the optimal filler fraction moves with the k(φ) model (a design band, not one number), and where Hoe 2022's single-melt optimum fails under repeated pulses.

Suggested research gap text for slide 7:
> PCM buffering under pulsed loads, and phase-change slurry coolants under steady loads, are each well studied. For liquid-cooled data-center GPUs with bursty workloads, it is not known where latent heat helps at all: in a PCM layer in the heat path, in the coolant as a slurry, or nowhere, compared with copper and water at equal pumping power. We map when each option wins, with which material and melting point, using a verified open 2D enthalpy solver coupled to a coolant-channel model.

Target venue: ITherm or THERMINIC (check the next deadlines), then an extended version in IEEE TCPMT.

Limitations to state openly: 2D only, conduction only (justified for composites; pure paraffin flagged as indicative), no long-term degradation, laptop GPU trace shapes scaled up, literature properties, supercooling modelled simply.

Deck fixes still to do:
- Fill in names and mentor (slide 2).
- Replace slide 7 gap text with the text above.
- Slide 6: [1] Said 2024 is a general thermal energy storage review. [3] Ang 2024 is about PCM heat sinks for thermoelectric devices. Add Singh 2021 as the closest prior work.
- Say "filler-enhanced", not "nano", for graphite and copper foam.
- "End of first year" on slide 15 vs the 10-week plan: make them match.

## Technical decisions

- **State variable is enthalpy H.** Get T and liquid fraction from H. Melting happens over a range (Ts to Tl), e.g. 33 to 37 °C for a 35 °C paraffin.
- **Implicit time stepping by default** (`scipy.sparse`, backward Euler with enthalpy iteration). With a copper block in the domain, explicit stepping needs dt of order 10 µs, which is too slow for thousands of map runs. Keep an explicit solver only as a cross-check on small cases. Use Numba if needed; run map sweeps in parallel across CPU cores.
- **Energy balance logged every step.** Heat in − heat out = change in stored enthalpy, and the residual is reported.
- **Boundary conditions.** The chip is a prescribed heat source at the bottom. The cooled face uses an effective h(T − T_coolant), swept from air-level (10–100 W/m²K) to cold-plate level (10³–10⁴ W/m²K). Thermal interface resistance is a swept parameter.
- **Baselines.** No PCM; equal-volume copper (and aluminium) block; equal-mass copper block.
- **Materials.** A property table (Tm range, latent heat per volume, k, ρ, cp, supercooling) for: paraffins, sugar alcohols, low-melting metals (Field's metal, Ga/In/Bi/Sn alloys; Maiorine 2025 has data), solid-solid PCMs (e.g. neopentyl glycol). Supercooling is a lower refreeze temperature. Sugar-alcohol and solid-solid properties still need checking.
- **Filler property models, with a sensitivity band:**
  - conductivity k(φ): parallel (for the Singh 2021 reproduction), Maxwell–Eucken with an interface knock-down, Hashin–Shtrikman bounds, and one measured expanded-graphite curve;
  - density and cp: mass-weighted mixing;
  - latent heat: L(φ) = L0(1 − φ_mass).
- **Validation, four levels:**
  1. 1D Stefan problem against the analytic (Neumann) solution;
  2. energy-balance closure;
  3. code-to-code reproduction of Singh et al. 2021 trends (Figs. 9–11), and Hoe et al. 2022's closed-form single-melt optimal fraction;
  4. the open Oelkers et al. 2026 Zth(t) dataset (Zenodo, doi:10.5281/zenodo.23852372; read its README for geometry and boundary conditions). No digitizing needed. Husainy 2026 only as an optional check of the convection limitation.
- **GPU is not used for solving.** NumPy/SciPy on the CPU is enough.
- **Workloads:** step, square-wave bursts at several duty cycles, synthetic iteration-scale square waves (0.1–10 s periods) for AI-training compute/communication swings, and recorded GPU traces. Record a trace with:
  ```bash
  nvidia-smi --query-gpu=timestamp,power.draw,utilization.gpu,temperature.gpu --format=csv,nounits -lms 200 > data/traces/<name>.csv
  ```
  Use the trace shape only, scaled to data-center power (300 to 700 W). State the sampling limit (about 100–200 ms at best).
- **Run to periodic steady state:** repeat cycles until the change in peak temperature between cycles is below 0.1 K. Report the steady-state peak, the cycles needed and the drift.
- **Metrics:**
  - steady-state peak chip temperature, and ΔT_peak vs the copper baselines;
  - time above a critical temperature (e.g. 85 °C);
  - liquid fraction vs time;
  - re-solidification (recovery) time and minimum idle time for full recovery;
  - junction temperature-cycle count (rainflow) with and without PCM;
  - steady-state penalty (extra resistance of the PCM layer at constant power);
  - dimensionless groups: burst Fourier number, duty cycle, Stefan, Biot, pulse-energy / latent-capacity ratio.
- **UI:** a NiceGUI (or Dash) browser app that runs offline. Rebuild the mockup's layout:
  - project tree, viewport, properties panel;
  - Temperature, Liquid fraction, 3D, Mesh and Compare tabs;
  - playback bar;
  - charts for probe temperature, liquid fraction and energy balance;
  - light theme by default, IBM Plex fonts, turbo colormap with a white melt-front line.

  The 3D view can use Plotly in Python. An RC model fitted to the solver may be added as a fast preview tool in the app; it is not a research claim.

## Layout
- `src/pcmsim/`: `materials.py`, `grid.py`, `solver.py`, `workloads.py`, `metrics.py`, `viz.py`
- `tests/`: `test_stefan.py`, `test_energy_balance.py`, `test_steady_conduction.py`
- `configs/`: one YAML per case (geometry, material, workload, boundary conditions)
- `data/benchmarks/`: Oelkers 2026 dataset, Singh 2021 reference values
- `data/materials/`: PCM property table with sources
- `data/traces/`: recorded GPU power traces
- `notebooks/`: exploration only; the code they use lives in `src/`
- `design/mockup/`: UI mockup source (reference for the real app)
- `docs/`: literature reviews, later the report
- `results/`: generated output, not tracked

## Session plan (about 5 hours each)

1. **Solver core.** Done when all tests pass and the first temperature map renders.
   - Materials table and filler models.
   - 1D enthalpy solver plus the Stefan test.
   - 2D implicit solver with energy-balance logging.
   - Steady-conduction test.
2. **Validation.**
   - Reproduce Singh 2021 trends and Hoe 2022's single-melt optimum.
   - Compare with the Oelkers 2026 dataset.
   - Grid and time-step convergence table.
3. **Study.**
   - Workloads (square waves, synthetic AI swings, trace import) and metrics, run to periodic steady state.
   - Melting-point window vs coolant temperature.
   - PCM vs copper map over burst length × duty cycle × h, per PCM family, with the k(φ) band.
   - Traces on the map; equivalent-square-wave check; temperature-cycle counts.
4. **App.** Build the NiceGUI dashboard from the mockup on top of the real solver.
5. **Buffer and polish.** Figures for slides and the paper; optional RC preview model.

**Team tasks before session 2:**
- Find the Oelkers 2026 spreader geometry (dataset is downloaded; see `docs/validation.md`).
- Optional: re-digitize Singh 2021 Figs. 9 and 11 with WebPlotDigitizer (by-eye values are in `data/benchmarks/singh2021/`; agreement is already within reading error).
- Build `data/materials/` property table with sources: paraffins, sugar alcohols, low-melting metals (Maiorine 2025), solid-solid PCMs, fillers.
- Record 3 or 4 GPU traces into `data/traces/`: training, inference, steady and step.
- Check ITherm / THERMINIC submission deadlines.

## How to run

```bash
uv venv --system-site-packages .venv && uv pip install --python .venv/bin/python -e ".[dev,app]"
```
```bash
.venv/bin/python -m pytest -q
```
```bash
.venv/bin/python -m pcmsim.sweep configs/n1_map_example.yaml
```
```bash
.venv/bin/python scripts/demo_figures.py results/n1_map_example.csv
```

Real-GPU test (needs AC power; records ~15 min of LLM bursts on the GTX 1650, then fits and predicts, ~15 min):
```bash
.venv/bin/python scripts/record_llm_trace.py
```
```bash
.venv/bin/python scripts/gtx1650_llm_validation.py
```

Dashboard (offline, http://127.0.0.1:8080):
```bash
.venv/bin/python -m pcmsim.app
```

Speed: one PCM-vs-copper comparison (4 periodic runs) takes about 2 s; the 30-point example sweep takes about 30 s on 8 cores.

## Model notes and known gaps

- Slurry vs water (2026-12-17, placeholder particle properties, 800 mm² die, 700 W bursts, 50 channels 0.3 x 2 mm, water 1.5 L/min, Shah & London laminar correlations): at equal pumping power a slurry with no Nu enhancement is 0.1–4.6 K hotter at the junction (worse with higher particle fraction). Break-even needs a Nu enhancement of only 1.0–1.3x, and at 1.5x it wins by 2–10 K, so the outcome rests on the near-wall melting enhancement. No validated straight-microchannel correlation was found (classic ones are circular-tube, Charunyakorn 1991 / Goel 1994); an apparent-heat-capacity estimate gives 1.0–1.1x at GPU heat flux, so in straight channels the slurry roughly breaks even at best. Dave et al. 2026 (TCPMT) report about 3.8x the straight-channel h with herringbone channels, so a slurry only pays off together with a mixing-enhanced cold plate (`docs/data-extraction-round4.md`). The coolant spends milliseconds in the cold plate, so for bursts of 10 s and longer the slurry acts as a steady heat-capacity gain, not a transient buffer; any burst buffering would have to come from the loop/reservoir volume (not modelled). Run `scripts/slurry_breakeven.py`.
- Coolant loop (2026-12-17, `scripts/loop_buffer_study.py`; HX eps 0.7 to 30 °C facility water, 0.1 L pipes, 0.5 L reservoir, placeholder PCM): a PCM tank in the loop cuts the burst peak by up to about 1.8 K at 300–1200 s periods and holds the junction below (steady peak − 1 K) up to about 4x longer after a 700 W step (579 s vs 155 s); at 10–60 s periods nothing in the loop helps (inlet swing < 1.5 K). A slurry throughout the loop is worse than water in every case (+0.4 to +1.7 K). Band placement and capsule UA (5–80 W/K) are assumptions.

- Geometry: half unit cell of a finned buffer layer (copper fin + PCM) between die/TIM and lid, uniform heating, cold plate as an effective h on the lid. Default dimensions in `cases.GPUStack` are assumptions, not product data.
- Main result (datasheet properties, 2026-12-17): a finned paraffin layer in series with the die never beats equal-volume copper at cold-plate h 1e4–1e5 W/m²K (best case +2.0 K, at h 1e4 where the copper stack already peaks at 116 °C); the best fin fraction is always the largest tried (0.5). Only Field's metal wins, narrowly. Latent heat helps where temperature is set by a capacity (heat sink, coolant inventory) with T_m matched to that node. The older placeholder demo maps (`demo_dT_map_h3e+03.png`) showed a window at h ~3e3, which is not a liquid-cooled regime at 700 W.
- Melting-point window (`design.melting_window`) is a 1D estimate; the 2D runs check it.
- Not yet modelled: solid-solid PCMs are treated as melting with no volume change, natural convection. Fin–PCM contact resistance is available (`Model(contact=...)`) but has no measured value; Oelkers fit gives an effective 2e-3 K m²/W.

## Next step

1. Get the Oelkers spreader geometry (IJHMT 2026 paper or the authors), then model the Zth curves. Fig. 11 now read by eye and compared (mean 0.19 °C).
2. Team: verify `data/materials/properties.csv` row by row and change each `status` to `verified` with a source.
3. Then run the full N1 + M1 maps (session 3).
