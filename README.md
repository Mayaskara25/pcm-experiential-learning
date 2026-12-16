# PCM-assisted transient cooling: simulator

EL Phase-I project, "Computational Thermal Management Using Nano-Enhanced Phase Change Materials".
A 2D transient conduction and enthalpy phase-change solver in Python, for a PCM module on a chip heat sink.
It compares baseline cooling, pure PCM and filler-enhanced PCM under realistic, bursty GPU workloads.

This README is the hand-off document. It says what has been decided, what exists, and what to do next.

## Status (2026-12-16)

| Item | State | Where |
|---|---|---|
| Phase-I deck | Done (names/mentor still placeholders) | `reference/PCM_Experiential_Learning_Phase_I.pptx` |
| UI mockup (clickable, light/dark, 3D view) | Done, illustrative data only | `design/mockup/Main.dc.html`, live: https://claude.ai/artifact/88AFQEcgvUzVgvgtEsERDY |
| Literature review and research gaps | Done, abstract-level checks | `docs/literature-review.md` |
| Solver, tests, configs | Not started | `src/pcmsim/`, `tests/`, `configs/` |
| Benchmark data | Not started (team task) | `data/benchmarks/` |

## Research framing (decided)

Lead with two gaps from `docs/literature-review.md`:
- **G1: realistic, repeated bursts.** How PCM composites behave under pulsed and bursty loads is poorly mapped. Lago et al. 2023 say the dynamics under high-power pulses "remain unclear".
- **G2: recovery between bursts.** Re-solidification time and cycle-to-cycle peak drift are not used as design metrics.

Headline output (G3): a **design map of best filler fraction vs burst length and duty cycle**.

Suggested research gap text for slide 7:
> PCM buffering of electronics is well demonstrated for single pulses, but design rules for repeated, workload-driven bursts are missing: how filler fraction trades conductivity against latent capacity, and how fast the PCM recovers between bursts. We provide a verified, reproducible 2D enthalpy framework and a filler-fraction vs workload design map (2D, conduction-only, literature properties).

Limitations to state openly: 2D only, conduction only (no natural convection in the melt), no long-term degradation, laptop GPU traces scaled up, literature properties.

Deck fixes still to do:
- Fill in names and mentor (slide 2).
- Slide 6: [1] Said 2024 is a general thermal energy storage review. [3] Ang 2024 is about PCM heat sinks for thermoelectric devices.
- Say "filler-enhanced", not "nano", for graphite and copper foam.
- "End of first year" on slide 15 vs the 10-week plan: make them match.

## Technical decisions

- **State variable is enthalpy H.** Get T and liquid fraction from H. Melting happens over a range (Ts to Tl), e.g. 33 to 37 °C for a 35 °C paraffin.
- **Explicit time stepping first.** dt ≤ dx²/(4α) in 2D. Switch to implicit (`scipy.sparse`) only if runs are too slow.
- **Energy balance logged every step.** Heat in − heat out = change in stored enthalpy, and the residual is reported.
- **Boundary conditions.** The chip is a prescribed heat source at the bottom. The outer walls use convection h(T − T∞).
- **Filler property models, with a sensitivity band:**
  - conductivity k(φ): Maxwell–Eucken with an interface knock-down, or measured values (graphite beats Maxwell);
  - density and cp: mass-weighted mixing;
  - latent heat: L(φ) = L0(1 − φ_mass).
- **Validation, three levels:**
  1. 1D Stefan problem against the analytic (Neumann) solution;
  2. energy-balance closure;
  3. one digitized published benchmark. Candidates: Ang 2024 or Husainy 2026. Choose a near-2D, conduction-dominated geometry with a constant heater.
- **GPU is not used for solving.** NumPy on the CPU is enough. If it gets slow, use Numba before CuPy.
- **Workloads:** step, square-wave bursts at several duty cycles, steady, and recorded GPU traces. Record a trace with:
  ```bash
  nvidia-smi --query-gpu=timestamp,power.draw,utilization.gpu,temperature.gpu --format=csv,nounits -lms 200 > data/traces/<name>.csv
  ```
  Resample to 1 s, keep the shape, and scale to data-center power (300 to 700 W).
- **Metrics:**
  - peak chip temperature;
  - time above a critical temperature (e.g. 60, 70 or 85 °C);
  - liquid fraction vs time;
  - re-solidification (recovery) time to a solid-fraction threshold;
  - cycle-to-cycle peak drift;
  - minimum idle time needed for full recovery.
- **UI:** a NiceGUI (or Dash) browser app that runs offline. Rebuild the mockup's layout:
  - project tree, viewport, properties panel;
  - Temperature, Liquid fraction, 3D, Mesh and Compare tabs;
  - playback bar;
  - charts for probe temperature, liquid fraction and energy balance;
  - light theme by default, IBM Plex fonts, turbo colormap with a white melt-front line.

  The 3D view can use Plotly in Python.

## Layout
- `src/pcmsim/`: `materials.py`, `grid.py`, `solver.py`, `workloads.py`, `metrics.py`, `viz.py`
- `tests/`: `test_stefan.py`, `test_energy_balance.py`, `test_steady_conduction.py`
- `configs/`: one YAML per case (geometry, material, workload, boundary conditions)
- `data/benchmarks/`: digitized experiment curves (WebPlotDigitizer)
- `data/traces/`: recorded GPU power traces
- `notebooks/`: exploration only; the code they use lives in `src/`
- `design/mockup/`: UI mockup source (reference for the real app)
- `docs/`: literature review, later the report
- `results/`: generated output, not tracked

## Session plan (about 5 hours each)

1. **Solver core.**
   - Materials and filler models.
   - 1D enthalpy solver plus the Stefan test.
   - 2D explicit solver with energy-balance logging.
   - Steady-conduction test.
   - Done when all tests pass and the first temperature map renders.
2. **Validation and study.**
   - Reproduce the benchmark.
   - Workloads, including trace import.
   - Metrics.
   - Square-pulse sweep (look for the anti-resonance optimum, compare with Lago 2023).
   - Filler-fraction vs workload design map with a sensitivity band.
3. **App.** Build the NiceGUI dashboard from the mockup on top of the real solver.
4. **Buffer and polish.**
   - Animations and figures for slides and report.
   - Optional: fit a small RC model to the solver output (gap G5).

**Team tasks before session 2:**
- Pick the benchmark paper and pull out geometry, materials, heater power, boundary conditions and sensor positions.
- Digitize its temperature curves into `data/benchmarks/`.
- Record 3 or 4 GPU traces into `data/traces/`: training, inference, steady and step.

## Next step

Start session 1: write `src/pcmsim/materials.py`, the 1D enthalpy solver and `tests/test_stefan.py`.
