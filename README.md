# PCM-assisted transient cooling: simulator

EL Phase-I project, "Computational Thermal Management Using Nano-Enhanced Phase Change Materials".
A 2D transient conduction and enthalpy phase-change solver in Python, for a PCM module on a chip heat sink.
It asks when a PCM layer (pure, filler-enhanced, or a different PCM family) beats a plain copper block under realistic, bursty GPU workloads, and which material and melting point to pick.

This README is the hand-off document. It says what has been decided, what exists, and what to do next.

## Status (2026-12-17)

| Item | State | Where |
|---|---|---|
| Phase-I deck | Done (names/mentor still placeholders; gap slide needs the new text below) | `reference/PCM_Experiential_Learning_Phase_I.pptx` |
| UI mockup (clickable, light/dark, 3D view) | Done, illustrative data only | `design/mockup/Main.dc.html`, live: https://claude.ai/artifact/88AFQEcgvUzVgvgtEsERDY |
| Literature review, round 1 (abstract-level) | Done, superseded on gaps | `docs/literature-review.md` |
| Literature review, IEEE Xplore (gap stress-test, 12 full texts) | Done | `docs/literature-review-ieee.md` |
| Literature review, materials gaps (M1–M3) | Done | `docs/literature-review-materials.md` |
| Solver, tests, configs | Not started | `src/pcmsim/`, `tests/`, `configs/` |
| Benchmark data | Not started (team task) | `data/benchmarks/` |

## Research framing (decided 2026-12-17, replaces G1–G3 lead)

The IEEE review found that the original lead gaps are largely covered:
- pulsed/cyclic PCM heat sinks since 2012 (Saha & Dutta 2012, Stupar 2012, TCPMT);
- re-solidification as the design rule (Saha & Dutta 2012; critical OFF-time in Singh et al. 2021);
- load-dependent optimal filler fraction: **Singh et al. 2021, IEEE TCPMT, doi:10.1109/TCPMT.2021.3108054** is almost our original plan (2D, conduction-only, Stefan-checked, filler sweep under ON/OFF pulses). Cite it, reproduce it, go beyond it.
- closed-form single-melt optimal filler fraction (Hoe et al. 2022); joint melting-temperature + filler optimisation for building thermal storage (James et al. 2022);
- RC models with a PCM element (Stupar 2012, Zhang X. 2026).

**Lead question (N1 + M1):** *Which PCM, at which melting point, and does it beat copper under GPU bursts?*
1. **Melting-point window (M1).** Tm must sit between the cold-plate coolant (about 30–45 °C, rising with warm-water cooling) and the GPU throttle limit (about 85–95 °C). Derive the usable window from coolant inlet, thermal resistance and idle/burst power, and show it narrowing as the coolant gets warmer.
2. **PCM vs metal map (N1).** For the best in-window material of each family (paraffin composite, sugar alcohol, low-melting metal, solid-solid PCM), map ΔT_peak = T_peak(PCM layer) − T_peak(Cu block, equal volume and equal mass) over burst length × duty cycle × effective h. Draw the ΔT = 0 line; give the best filler fraction inside the window.
3. **Real workloads.** Place recorded GPU traces on the map, test an equivalent-square-wave reduction, and report a junction temperature-cycle count with and without PCM as a relative stress measure.

Secondary results: how far the optimal filler fraction moves with the k(φ) model (a design band, not one number), and where Hoe 2022's single-melt optimum fails under repeated pulses.

Suggested research gap text for slide 7:
> Prior work shows PCM buffering under pulses and that the best filler fraction depends on the pulse. It is not known which PCM and melting point to use for warm-water-cooled data-center GPUs, or when a PCM layer beats plain copper under real, bursty workloads. We map that window and the best material and filler fraction, with a conductivity-model uncertainty band, using a verified open 2D enthalpy solver.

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
- Download the Oelkers 2026 Zenodo dataset into `data/benchmarks/` and note its geometry, materials and boundary conditions.
- From Singh 2021 (IEEE, full text via college access), pull out geometry, properties, power, h and the Figs. 9–11 values to reproduce.
- Build `data/materials/` property table with sources: paraffins, sugar alcohols, low-melting metals (Maiorine 2025), solid-solid PCMs, fillers.
- Record 3 or 4 GPU traces into `data/traces/`: training, inference, steady and step.
- Check ITherm / THERMINIC submission deadlines.

## Next step

Start session 1: write `src/pcmsim/materials.py`, the 1D enthalpy solver and `tests/test_stefan.py`, with the solver designed for implicit stepping from the start.
