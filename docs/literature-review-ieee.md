# Literature review (IEEE Xplore + open APIs): stress-testing the research gaps

Date of search: 2026-12-16. This file adds to `docs/literature-review.md` and does not replace it.
It checks gaps G1–G8 against a larger search with IEEE full text, and proposes sharper gaps.

**Evidence tags.**
- [FULLTEXT]: I read the relevant section (introduction, method, results or conclusion) in the IEEE Xplore HTML full text.
- [ABSTRACT]: the claim is in the abstract I retrieved (IEEE page, OpenAlex, Crossref, NSF PAR or publisher page).
- [META]: the record exists and its DOI resolves, but I did not check the content.

Every DOI below was checked against the Crossref API (HTTP 200). The arXiv DOI was checked through doi.org and the arXiv API instead, and the Zenodo DOI through doi.org.

---

## 1. Method

### Databases and access
- **IEEE Xplore** in the built-in browser. Access came through the college network ("Access provided by: R V College of Engineering"). HTML full text loaded for most journal and conference papers. Three records (Shao 2014 SEMI-THERM, Deckard 2019 ParaPower, Boteler 2019) showed only the abstract, or partial text. No PDFs were downloaded. I did not sign in.
- **OpenAlex API**: 57 queries, 40 records per query, from 2012 onwards. That gave 2,231 records, 1,699 of them unique.
- **Semantic Scholar API**: 6 queries. Five hit rate limits (HTTP 429). One returned results, and it surfaced ParaPower and ROM papers.
- **Crossref API**: DOI checks, plus abstracts where deposited. Most Elsevier records have no abstract in Crossref.
- **Web search and pages**: 2 general searches, NSF PAR pages (two records), a Purdue lab page (Bhatasana 2025 abstract), and the Zenodo/OpenAlex record for one open dataset. The Illinois Experts page for Kim 2025 returned HTTP 403.
- **Author-profile sweeps** in OpenAlex for A. Singh (Sammakia group), P. J. Shamberger and F. Kaplan, to catch closely related papers.

### Queries (89 distinct)
IEEE Xplore (14): `phase change material heat sink pulsed`; `phase change material periodic OR cyclic OR intermittent heat load electronics`; `computational sprinting phase change`; `phase change material duty cycle thermal`; `phase change material cyclic heat load`; `phase change material transient thermal management electronics`; `phase change material GPU OR processor OR server thermal`; `"phase change material" AND GPU`; `"phase change material" AND "data center"`; `"phase change" AND "thermal network" OR "RC model" AND melting`; `"phase change" AND "mission profile"`; `"phase change material" AND (graphite OR foam) AND transient`; `"phase change" AND (smartphone OR mobile OR handheld) AND thermal`; `"phase change material" AND (pulse OR pulsed) AND (IGBT OR GaN OR SiC OR "power module")`.

OpenAlex batch 1 (36): PCM heat sink + {pulsed heat load, periodic heating, cyclic heat load, intermittent heating, duty cycle, square wave power}; PCM heat sink multiple melting–solidification cycles electronics; PCM heat sink solidification recovery time; PCM unfinished solidification next cycle; PCM thermal buffering transient electronics; PCM {GPU thermal management, data center server cooling, CPU transient workload}; computational sprinting PCM; PCM thermal capacitance chip transient; expanded graphite paraffin heat sink transient; metal foam paraffin heat sink pulsed; optimal porosity metal foam PCM heat sink; optimal mass fraction EG/paraffin; nanoparticle PCM heat sink optimum volume fraction; latent heat–conductivity trade-off composite PCM; Ragone plot PCM; thermal impedance PCM pulse train; reduced-order model PCM heat sink; RC thermal network PCM; compact thermal model phase change; enthalpy method validation Stefan heat sink; IGBT / GaN / SiC PCM transient; smartphone PCM; battery PCM pulsed discharge; workload trace-driven thermal simulation phase change; PCM heat sink dimensionless optimisation; Fourier–Stefan correlation; power cycling partial melting.

OpenAlex batch 2 (21): thermal time shifting warehouse-scale; virtual melting temperature; optimal conductivity-enhancer fraction under cyclic and transient loads; optimal scaffold fraction vs pulse duration; figure of merit PCM transient; regime map PCM buffering; thermal Ragone composite; periodic steady state incomplete solidification; resolidification cooling period and h; PCM GPU burst workload; realistic power trace; drive cycle / mission profile; AI-chip thermal buffer; HPC processor transient; lumped capacitance PCM heat sink; equivalent heat capacity validation; Maxwell–Eucken graphite/paraffin; latent heat reduction vs filler and percolation; dimensionless pulsed Stefan; PCM heat sink design guidelines.

Semantic Scholar (6): PCM computational sprinting; GPU power trace PCM; PCM re-solidification cyclic electronics; optimum filler fraction pulsed load; PCM ROM transient validation; PCM pulse width duty cycle optimisation.

Targeted lookups (10): closed-form optimal volume fraction (Hoe 2022); Kaplan/Coskun HotSpot PCM; De Vivero 2015 testbed; PCM re-solidification control; Bhatasana & Marconnet 2025; Nandan 2024; GPU power swings in LLM training; plus 3 author sweeps.

### Screening numbers
- About 1,000 titles screened by hand, after keyword filtering of the 1,699 unique OpenAlex records and the IEEE result pages. Building, solar, battery-only, phase-change-memory and photonics hits were excluded.
- About 80 abstracts read.
- **58 records included** (Section 7). I read the IEEE HTML full text for 12 of them: Singh 2021, Saha 2012, Stupar 2012, Lago 2023, Randriambololona 2024, Mirza 2023, Hoe 2021, Tripathi 2023, Morphew 2025, De Paepe 2026, Zhang X. 2026 and Boteler 2019 (partial).
- Limits: Elsevier, ASME and Springer full texts were not read, so those claims are abstract-level at best. Several highly relevant Elsevier papers have no retrievable abstract (Nandan 2024, Wang H. 2025, Bhatti 2026, James 2022, Hoe 2022). Their content is unknown, and they are the main residual risk to the novelty claims. Absence-of-prior-work statements reflect this search, not proof.

---

## 2. Gap verdicts

| Gap | Verdict | Key evidence |
|---|---|---|
| **G1** Repeated / pulsed loads poorly mapped | **Narrowed** | Cyclic and pulsed PCM heat sinks have been studied since at least 2012. Saha & Dutta 2012 (TCPMT) and 2015 [FULLTEXT / ABSTRACT]. Stupar 2012 (TCPMT) [FULLTEXT]. Singh 2021 (TCPMT): 2D conduction-only, 10 ON/OFF cycles [FULLTEXT]. Akula & Balaji 2023: square, triangle and sawtooth loads [ABSTRACT]. Mirza 2023/2024: sinusoidal loads, response regimes [FULLTEXT / ABSTRACT]. Lago 2023/2026 and Oelkers 2026: pulse trains, thermal impedance [FULLTEXT / ABSTRACT]. Randriambololona 2024: pulse train [FULLTEXT]. Kim 2025: pulse width × duty cycle [ABSTRACT]. Zhang X. 2025: two ON/OFF modes [ABSTRACT]. Still open: no study found that maps peak temperature continuously over period × duty cycle × effective heat-transfer coefficient for filler-enhanced paraffin at data-center flux. |
| **G2** Recovery between bursts not used as a design metric | **Narrowed (mostly covered)** | Saha & Dutta 2012 make complete re-solidification the core design criterion and name duty cycle and h as the key parameters [FULLTEXT]. Stupar 2012 says the benefit needs complete re-solidification in the off-time [FULLTEXT]. Singh 2021 defines a critical OFF-time and a melt-utilisation metric ψ, and shows metal-only wins when the OFF-time is cut [FULLTEXT]. Nedumaran 2023 reports full-solidification time [ABSTRACT]. Still open: cycles-to-periodic-steady-state, steady-state drift, and the partial-refreeze regime for non-lumped (Bi > 0.1) composites. Mirza 2023 says its lumped expressions lose accuracy above Bi ≈ 0.1 [FULLTEXT]. |
| **G3** Best filler fraction depends on the workload | **Largely covered** | Singh 2021 TCPMT is almost the planned study. It uses a 2D effective-medium enthalpy model in MATLAB, Stefan-validated, with Cu in n-eicosane under intermittent pulses. It finds the optimal fraction "primarily a function of the magnitude and duration of the pulsed load", and that it shifts toward metal for shorter ON-time, shorter OFF-time and taller layers [FULLTEXT]. Other work on single heating events: Singh 2024 IJHMT (Ragone) [ABSTRACT, PAR]; Singh 2026 Commun. Eng. (correlations for the optimum fraction vs load, geometry and cutoff, melting only) [ABSTRACT]; Barako 2018 [ABSTRACT]; Shang 2017 (EG mass fraction) [ABSTRACT]; Mallow 2017 [ABSTRACT]; Randriambololona 2024 [FULLTEXT]; Akula & Balaji 2023 (fin fraction under cyclic loads) [ABSTRACT]. Still open: Singh 2021 used the **parallel (upper-bound) conductivity model**, one filler (Cu), h = 10 W/m²K and three OFF-time levels. How sensitive the optimum is to a realistic k(φ) model, to filler type and to h_eff has not been shown. |
| **G4** Validation and reproducibility | **Narrowed** | ParaPower is an existing, validated, fast conduction design tool for PCM in packages (Deckard 2019) [ABSTRACT]. Singh 2021 validated against Stefan and one experiment [FULLTEXT]. König-Haagen 2022 compares enthalpy-method variants [META]. An open, verified Python code is useful but is not a publishable contribution on its own. A new open dataset (Oelkers et al. 2026, Zenodo) offers measured Zth(t) for a hexadecane/copper spreader [ABSTRACT]. |
| **G5** Reduced-order models | **Covered** | Stupar 2012: RC network with PCM, validated by experiment [FULLTEXT]. Yang 2021: RC [ABSTRACT, earlier review]. Zhang X. 2026 (ECCE Europe): Foster→Cauer plus a PCM heat-flow element, applied to a measured mission profile, within 1.3 °C [FULLTEXT]. Piccirillo 2025 (THERMINIC): circuit-based PCM model [META]. De Paepe 2026 (THERMINIC): lumped model validated with optical liquid fraction [FULLTEXT]. Kaplan 2014: PCM in HotSpot [ABSTRACT]. Kim 2025: validated ROM [ABSTRACT]. Keep an RC fit only as a tool. |
| **G6** Data-center scaling and GPU traces | **Survives (narrowed in scope)** | Trace-driven PCM work exists for other sources: EV drive cycles (Bhatasana & Marconnet 2025) [ABSTRACT], wind mission profiles (Zhang X. 2026) [FULLTEXT], mobile computational sprinting with fixed or app-level power (Raghavan 2012, Shao 2014, Kaplan 2014/2015) [ABSTRACT], and facility-level data-center thermal time shifting (Skach 2015/2017/2018) [ABSTRACT]. In IEEE, `"phase change material" AND GPU` gave 3 results, none on PCM cooling of a GPU. I found no peer-reviewed study that drives a chip-level PCM heat-sink model with measured GPU or AI-training power traces. AI training produces large periodic power swings between compute and communication phases (Choukse 2025) [ABSTRACT]; see also Ko & Zhu 2026 [ABSTRACT]. |
| **G7** Convection / 3D | Unchanged (limitation) | Ding 2022 [META]. Composites with foam or graphite suppress melt convection. Singh 2021 assumed conduction-only for Cu/eicosane composites [FULLTEXT]. |
| **G8** Degradation | Unchanged (out of scope) | Morphew 2025 reports stable latent heat over 200 cycles for EG composites [FULLTEXT]. |

**Bottom line.** "PCM under repeated pulses", "recovery matters" and "optimal filler fraction depends on the load" are no longer defensible as headline novelty. The closest paper, Singh et al. 2021 (TCPMT), did a 2D conduction-only effective-medium sweep of filler fraction under ON/OFF pulses, with a Stefan check. The project must cite it, reproduce it, and go beyond it. The defensible novelty is in **G6 (GPU / AI-training workloads at data-center flux)**, combined with **when PCM beats plain metal at all** and **how robust the optimum is to the k(φ) model**.

---

## 3. New or refined gaps (ranked by novelty × feasibility)

Feasibility assumes the planned 2D conduction-only Python solver, literature properties and about 10 weeks.

### N1. When does PCM beat plain metal under GPU / AI-training power swings? (novelty high, feasibility high) — **lead with this**
- **Claim.** For a PCM-composite layer between a 300–700 W GPU die and its heat sink, there is a bounded window in (burst length τ_on, duty cycle D, effective h_eff) where the best filler-enhanced PCM gives a lower periodic-steady-state peak than an equal-volume (and an equal-mass) copper or aluminium block. Outside that window, metal wins. At cold-plate-level h_eff the window is narrow. Measured AI-training and inference traces fall inside or outside it in a predictable way.
- **Figure that proves it.** A contour map of ΔT_peak = T_peak(best φ) − T_peak(Cu, same volume) over τ_on (log axis, about 0.1–1000 s) and D (0.05–0.9). Draw the ΔT = 0 line. Make one panel per h_eff (for example 10², 10³ and 10⁴ W/m²K). Overlay the operating points of the recorded traces as markers. A second panel shows the best φ inside the useful window.
- **Closest prior work to distinguish from.**
  - Singh 2021 TCPMT: metal-only optimal at short OFF-time; mobile scale, h = 10, three OFF-time levels [FULLTEXT].
  - Oelkers 2026 IJHMT: h_eff sets the pulse length over which a composite beats copper; single isolated pulses, experiment [ABSTRACT].
  - Deckard 2022 JEP: Ga vs Cu layer trade-off under a step [ABSTRACT].
  - Bhadoria 2024 Energies: a copper block alone may be preferable to Cu + PCM for short overcurrents [ABSTRACT].
- **Why it is new.** These papers cover single pulses, steps, mobile power or power electronics. None covers repeated GPU-like bursts at data-center flux with a continuous duty-cycle axis and a real-trace overlay.

### N2. Periodic-steady-state regime map for non-lumped composites under square-wave loads (novelty medium-high, feasibility high)
- **Claim.** Under repeated square pulses, a PCM-composite heat sink settles into one of a few regimes: never melts, partial melt with full refreeze, partial melt with a residual liquid band (ratcheting), or fully liquid. The regime boundaries and the number of cycles to steady state collapse onto a few dimensionless groups: Fourier number of the burst Fo_on, D, Stefan number, Biot number, and pulse-energy / latent-capacity ratio. This extends Mirza's lumped analysis into the Bi > 0.1 range where it fails.
- **Figure.** A regime map in dimensionless coordinates (for example energy ratio vs D at fixed Bi), coloured by regime. Mirza's lumped boundaries are overlaid as dashed lines to show where they break down. An inset shows peak-temperature drift vs cycle number for one point in each regime.
- **Closest prior work.** Mirza 2023 ITherm [FULLTEXT] and Mirza 2024 IJHMT [ABSTRACT] (sinusoidal, metallic PCM, lumped and 1D, four response types). Saha & Dutta 2012 [FULLTEXT] and 2015 [ABSTRACT] (complete-refreeze criterion, 1D closed form). Singh 2021 [FULLTEXT] (critical OFF-time, ψ).

### N3. How robust is the "optimal filler fraction" to the conductivity model and filler type? (novelty medium, feasibility very high)
- **Claim.** The optimum fraction under cyclic loads moves substantially depending on which k(φ) model is used: parallel (Singh 2021), Maxwell–Eucken with interface knock-down, Hashin–Shtrikman bounds, or a measured expanded-graphite curve. Mass-based latent penalties for dense metal particles shift it further. Published optimum values are therefore model-conditional. A "robust φ band" is the honest design output.
- **Figure.** Best φ vs τ_on (or vs D) with one band per k(φ) model, for graphite, copper foam and copper particles. Annotate the regions where the choice of model flips the PCM-vs-metal decision from N1.
- **Closest prior work.** Singh 2021 (parallel model) [FULLTEXT]. Barako 2018 (bounds on isotropic conductivity, single transient) [ABSTRACT]. Singh 2026 (correlations, melting only) [ABSTRACT]. Shang 2017 (EG mass fraction, 1D) [ABSTRACT].

### N4. Can a measured GPU trace be replaced by an equivalent square wave for PCM design? (novelty medium, feasibility high; fits inside N1)
- **Claim.** For PCM sizing, a measured trace can be reduced to an equivalent square wave that matches mean power, peak power and dominant period, within X °C error in peak temperature. The error grows when the trace has multi-scale bursts (iteration-scale on top of job-scale).
- **Figure.** Parity plot of peak temperature (full trace vs equivalent square wave) across traces and φ, coloured by a trace "burstiness" index.
- **Closest prior work.** Zhang X. 2026 (mission profile, RC) [FULLTEXT]. Bhatasana 2025 (drive cycles) [ABSTRACT]. Choukse 2025 (AI power-swing characterisation, grid side) [ABSTRACT].

### N5. RC surrogate fitted to the solver (novelty low, feasibility high)
Keep it as an engineering tool for the app, not a claimed contribution. Prior work: Stupar 2012, Zhang X. 2026, Piccirillo 2025, De Paepe 2026.

---

## 4. Evidence matrix (included papers)

Load: SP = single pulse/step, PER = periodic (square, sine, etc.), TR = trace/mission profile. Model: EXP = experiment, 1D/2D/3D = numerical, RC = lumped/network, AN = analytical. "—" = not known from what I read.

| # | Authors, year | Venue | DOI | What it did (geometry, PCM/filler) | Load (cycles) | Metrics | Model | Tag |
|---|---|---|---|---|---|---|---|---|
| 1 | Singh, Rangarajan, Choobineh, Sammakia 2021 | IEEE TCPMT 11(11) | 10.1109/TCPMT.2021.3108054 | Effective medium n-eicosane + Cu TCE, parallel k model; φ 0–1; 3 aspect ratios; h = 10 W/m²K | SP + PER (10 cycles, t_on 2–10 s, 3 t_off levels) | Charging/discharging time, peak T at 10th cycle, ψ | 2D conduction FV (MATLAB), Stefan + 1 exp. validation | FULLTEXT |
| 2 | Saha, Dutta 2012 | IEEE TCPMT 2 | 10.1109/TCPMT.2011.2180021 | TCE-fin PCM heat sink; modified design to cut cooling resistance | PER | Complete re-solidification, required h / cooling period | AN + EXP | FULLTEXT |
| 3 | Saha, Dutta 2015 | Heat Transf. Eng. 36 | 10.1080/01457632.2015.1003714 | PCM storage unit | SP + PER | Melting/freezing times | 1D closed form vs FV | ABSTRACT |
| 4 | Stupar, Drofenik, Kolar 2012 | IEEE TCPMT 2 | 10.1109/TCPMT.2011.2168957 | Hybrid air-cooled heat sink with PCM and PCM–metal foam; power supplies | PER (low duty) | Peak T reduction; organic PCM useful only for pulses of minutes | RC network + EXP | FULLTEXT |
| 5 | Lago, González Fernández, Barako, Shamberger 2023 | ITherm | 10.1109/ITherm55368.2023.10177585 | Hexadecane/Cu-foam slab; contact method | PER (duty 0–0.5, t_on 0.01–100 s) | Thermal impedance; buffering at DF 0.17–0.25, t_on 7.5–10 s | EXP | FULLTEXT |
| 6 | Lago et al. 2026 | J. Appl. Phys. 139 | 10.1063/5.0304273 | 1 cm paraffin/Cu-foam composite | PER (τ_on 0.1–>100 s, ≤1 W/cm²) | Zth reduced up to 2.5× when melting | EXP + framework | ABSTRACT |
| 7 | Oelkers, Kim, McAfee, Wilson, Fish, Shamberger 2026 | IJHMT 261 | 10.1016/j.ijheatmasstransfer.2026.128493 | PCC slab; h_eff 500–5000 W/m²K | SP (isolated square pulses 0.01–2000 s, 4.25 W/cm²) | Zth vs Cu block; h_eff sets the useful pulse range | EXP | ABSTRACT |
| 8 | Oelkers, McAfee, Fish, Shamberger 2026 (dataset) | Zenodo | 10.5281/zenodo.23852372 | Hexadecane/micro-skived Cu spreader; Zth(t) CSV files | SP heating/cooling, 15 cold-side T, 10 fluxes | Zth(t) | EXP data | ABSTRACT |
| 9 | Hoe, Martinez, Barako, Shamberger 2021 | ITherm | 10.1109/ITherm51669.2021.9503173 | PCM slab, harmonic heating vs convective cooling | PER (sine) | Surface T damping | EXP + AN | FULLTEXT |
| 10 | Shamberger, Hoe, Deckard, Barako 2020 | ITherm | 10.1109/ITherm45881.2020.9190311 | PCM dynamic response vs boundary conditions | — | — | — | META |
| 11 | Randriambololona et al. 2024 | IEEE TCPMT 14 | 10.1109/TCPMT.2024.3376234 | Microencapsulated paraffin + Field's metal + Cu micropillars vs Cu block | SP + PER (pulse train) | Junction T, swing (−44%) | Numerical | FULLTEXT |
| 12 | Boteler, Fish, Berman, Wang 2019 | ITherm | 10.1109/ITHERM.2019.8757253 | Time-scale-matched metallic + organic PCM | Pulsed | Pareto (Monte Carlo) | Numerical | FULLTEXT (partial) |
| 13 | Deckard, Shamberger, Fish, Berman, Wang, Boteler 2019 | ITherm | 10.1109/ITHERM.2019.8757334 | ParaPower tool: convergence and validation | Transient | Accuracy vs dt, grid | Reduced-order FV vs FEA + analytic | ABSTRACT |
| 14 | Deckard, Sharar, Fish, Shamberger 2022 | J. Electron. Packag. 145 | 10.1115/1.4054651 | Ga vs Cu layer between source and sink | SP (step) | Steady vs transient trade-off; Ga about 10× thinner | ParaPower FV | ABSTRACT |
| 15 | Mirza, Amon, Chandra 2023 | ITherm | 10.1109/ITherm55368.2023.10177515 | Thin Field's-metal layer, lumped (Bi 0.07–0.13) | PER (sine, 5–640 s) | Regime classification; lumped validity limit | AN + EXP | FULLTEXT |
| 16 | Mirza, Amon, Chandra 2024 | IJHMT 229 | 10.1016/j.ijheatmasstransfer.2024.125761 | Field's metal; air- and water-cooled sinks | PER (sine 1–100 W/cm², 5–640 s) | Four response types, effectiveness | 0-D/1-D nondim. AN + EXP | ABSTRACT |
| 17 | Akula, Balaji 2023 | Heat Transf. Eng. 46 | 10.1080/01457632.2023.2295083 | Al fin fraction 0–25.7%; eicosane, RT-52 | PER (square, triangle, sawtooth; 100–400 s) | Optimal fin fraction is period-dependent | Numerical | ABSTRACT |
| 18 | Ye et al. 2024 | Energies 17 | 10.3390/en17194888 | PCM heat sink | PER (temperature amplitude and period) | Melting rate | Numerical | ABSTRACT |
| 19 | Nandan, Arumuru, Das 2024 | J. Energy Storage 97 | 10.1016/j.est.2024.112905 | PCM heat sinks | PER (varying duty cycles) | — | EXP | META |
| 20 | Wang H. et al. 2025 | Energy Convers. Manag. 342 | 10.1016/j.enconman.2025.120107 | PCM + pin-fin heat sinks | PER (heating/cooling cycles) | — | — | META |
| 21 | Bhatti, Shah, Manzoor 2026 | Appl. Therm. Eng. 308 | 10.1016/j.applthermaleng.2026.133443 | 2.5D metal-lattice PCM heat sinks | PER (ON/OFF) | Multi-criteria | — | META |
| 22 | Zhang X. et al. 2025 | Case Stud. Therm. Eng. 73 | 10.1016/j.csite.2025.106511 | Paraffin / LMPA with structured porous materials | PER (60/60 s and 60/180 s; 10–30 W) | Peak T (−20 °C with SPM), operating time | EXP | ABSTRACT |
| 23 | Nedumaran, Gnanasekaran, Hooman 2023 | J. Energy Storage 73 | 10.1016/j.est.2023.108870 | Variable-height fins, eicosane | SP surges + 1800 s rest | Solidification time | EXP + 3D CFD | ABSTRACT |
| 24 | Ahmed, Bhouri, Groulx, White 2019 | Appl. Sci. 9 | 10.3390/app9050902 | Tablet PC, thin PCM pouch | PER (15/15 min) | Cover and source T | EXP | ABSTRACT |
| 25 | Kim S., Kim H., King, Miljkovic 2025 | Appl. Therm. Eng. 267 | 10.1016/j.applthermaleng.2025.125736 | Composite-PCM heat sink geometry optimisation | PER (pulse widths, duty cycles, 0.5–520 W/cm²) | Device lifetime (up to 83× vs Cu, air-cooled) | Validated ROM + Gaussian-process opt. | ABSTRACT |
| 26 | Yang, Braun, Miljkovic, King 2021 | IJHMT 170 | 10.1016/j.ijheatmasstransfer.2021.121033 | Cu foam / Field's metal on GaN | SP | Junction T, cooling time | EXP + RC | ABSTRACT (earlier review) |
| 27 | Singh, Rangarajan, Sammakia 2024 | IJHMT 227 | 10.1016/j.ijheatmasstransfer.2024.125518 | n-eicosane / Cu foam vs Ga | SP (heat rate, 70 °C cutoff) | Thermal Ragone; optimum φ vs heat rate, cutoff, thickness | FD + EXP | ABSTRACT (PAR) |
| 28 | Singh, Rangarajan, Sammakia 2024 | ITherm | 10.1109/ITherm55375.2024.10709475 | Organic + metal filler vs metallic PCM | SP to cutoff | Time to cutoff; critique of FoM | Numerical | ABSTRACT |
| 29 | Singh, Rangarajan, Sammakia 2026 | Commun. Eng. 5 | 10.1038/s44172-026-00655-y | Organic PCM–filler composites | SP (melting) | Correlations for optimum φ vs load, geometry, cutoff | Numerical + Ragone | ABSTRACT |
| 30 | Singh et al. 2021 | J. Electron. Packag. 144 | 10.1115/1.4052074 | Honeycomb TCE; FoM-based optimum | SP | FoM | 2D CFD | ABSTRACT |
| 31 | Barako et al. 2018 | J. Appl. Phys. 124 | 10.1063/1.5031914 | Cu inverse opal / paraffin; kW/cm² hotspots | SP | Ragone design rules; conductivity bounds | Stefan–Neumann AN + EXP | ABSTRACT |
| 32 | James, Mahvi, Woods 2022 | J. Energy Storage 56 | 10.1016/j.est.2022.105875 | Composite TES, Ragone | — | — | — | META |
| 33 | Shang et al. 2017 | InterPACK | 10.1115/ipack2017-74196 | Paraffin / EG; optimal mass fraction for max working time | SP | Allowable working time | 1D + EXP | ABSTRACT |
| 34 | Mallow, Gluesenkamp, Abdelaziz, Graham 2017 | InterPACK | 10.1115/ipack2017-74244 | Graphite foam density trade-off | SP (heat fluxes) | Melt time, junction T; Fourier number | Validated numerical | ABSTRACT |
| 35 | Hoe et al. 2022 | Appl. Therm. Eng. 209 | 10.1016/j.applthermaleng.2022.118235 | Objective-oriented composite heat-sink design | — | — | — | META |
| 36 | Tripathi, Marconnet 2023 | ITherm | 10.1109/ITherm55368.2023.10177527 | Timescale-based FoM including geometry | SP (fixed heating time) | T_max vs performance factor | Numerical | FULLTEXT |
| 37 | Shao, Raghavan, Kim et al. 2016 | IJHMT 101 | 10.1016/j.ijheatmasstransfer.2016.05.040 | FoM for PCMs | — | — | — | META |
| 38 | Morphew et al. 2025 | ITherm | 10.1109/ITherm55376.2025.11235710 | 3.5 mm paraffin-EG and salt-hydrate-EG slabs | PER (100+ cycles, isothermal BC) | Charge/discharge rate, latent-heat stability | EXP | FULLTEXT |
| 39 | Raghavan et al. 2012 | HPCA | 10.1109/HPCA.2012.6169031 | Computational sprinting concept | Sprint bursts | — | Arch. + thermal | META |
| 40 | Shao, Raghavan, Emurian et al. 2014 | SEMI-THERM | 10.1109/SEMI-THERM.2014.6892211 | On-chip metallic-alloy PCM heat sink, smartphone package | PER (sprint/cool every few s) | Peak and average chip T | EXP | ABSTRACT |
| 41 | Kaplan, De Vivero, Howes, Arora et al. 2014 | ICCD | 10.1109/ICCD.2014.6974690 | PCM model in HotSpot; COMSOL check | Workload-driven | Peak T (PCM choice ±20 °C) | Compact model | ABSTRACT |
| 42 | Kaplan, Coskun 2015 | ISLPED | 10.1109/ISLPED.2015.7273487 | Adaptive sprinting with per-core PCM energy | Application power | Sprint duration, performance | Compact model | ABSTRACT |
| 43 | De Vivero, Kaplan, Coskun 2015 | InterPACK | 10.1115/ipack2015-48568 | Hardware-testbed validation of PCM model | Workload | — | Model + EXP | ABSTRACT |
| 44 | Skach et al. 2015 | ISCA | 10.1145/2749469.2749474 | Data-center PCM thermal time shifting | Diurnal trace | Cooling capacity, throughput | Facility sim. + validation | ABSTRACT |
| 45 | Skach et al. 2017 | IEEE Internet Comput. 21 | 10.1109/MIC.2017.2911418 | Same, magazine version | Diurnal | — | — | ABSTRACT |
| 46 | Skach et al. 2018 | ISCA | 10.1109/ISCA.2018.00013 | Virtual melting temperature (job placement) | Cluster trace | Peak cooling load | Simulation | ABSTRACT |
| 47 | Bhatasana, Marconnet 2025 | Energy Convers. Manag. 343 | 10.1016/j.enconman.2025.119931 | SSC / DSC power modules, Cu/PCM TES on die | TR (EV drive cycles) | Peak, rate of rise, std. dev. of T | — | ABSTRACT (lab page) |
| 48 | Zhang X., Jin, He, Li, Li 2026 | ECCE Europe | 10.1109/ECCEEurope67962.2026.11737841 | PCM-integrated wind-turbine power module | TR (10-min wind mission profile) + overcurrent tests | Tj, swing; model error < 1.3 °C | Cauer RC + PCM element + EXP | FULLTEXT |
| 49 | De Paepe M. et al. 2026 | THERMINIC | 10.1109/THERMINIC70452.2026.11779807 | Al PCM heat sink, liquid-cooled | Transient | MAE 0.15 °C; optical liquid fraction | Lumped network + EXP | FULLTEXT |
| 50 | Piccirillo et al. 2025 | THERMINIC | 10.1109/THERMINIC65879.2025.11216909 | Circuit-based PCM model | — | — | Circuit | META |
| 51 | Bhadoria et al. 2024 | Energies 17 | 10.3390/en17020462 | Si/SiC devices, Cu block vs Cu + PCM below chip | SP (overcurrent 0.1–s) | Tj; Cu block alone may suffice | COMSOL | ABSTRACT |
| 52 | Ahmadi, Bigham 2024 | ITherm | 10.1109/ITherm55375.2024.10709454 | PCM-impregnated heat sinks for GaN | — | — | — | META |
| 53 | Choukse et al. 2025 | arXiv | 10.48550/arXiv.2508.14318 | AI-training power swings (compute vs communication phases) | TR | Swing amplitude and spectrum (grid) | Analysis | ABSTRACT |
| 54 | Ko, Zhu 2026 | IEEE Trans. Power Syst. 41 | 10.1109/TPWRS.2026.3685506 | AI workload power profiles and grid oscillations | TR | Oscillation response | Grid sim. | ABSTRACT |
| 55 | Mathew, Krishnan 2021 | J. Electron. Packag. | 10.1115/1.4050002 | Review of transient thermal management | — | — | Review | ABSTRACT (earlier review) |
| 56 | Dubert et al. 2024 | Int. Commun. Heat Mass Transf. 157 | 10.1016/j.icheatmasstransfer.2024.107741 | Ga / n-eicosane multi-cycle | PER | Heat extraction vs switching time | Numerical (Marangoni) | ABSTRACT (earlier review) |
| 57 | Ding et al. 2022 | IJHMT 184 | 10.1016/j.ijheatmasstransfer.2021.122272 | Natural convection in PCM heat sink | — | — | — | META |
| 58 | König-Haagen, Diarce 2022 | Energies 16 | 10.3390/en16010449 | Corrected vs uncorrected enthalpy methods, conduction-driven | SP | Accuracy | 1D numerical | META |

Also screened and judged related but not central [META unless noted]: Hoe et al. 2022 J. Energy Storage 10.1016/j.est.2022.105430; Tamraparni et al. 2023 IJHMT 10.1016/j.ijheatmasstransfer.2023.123995; Li & Zhu 2025 JFM 10.1017/jfm.2025.10262 [ABSTRACT]; Motahar & Jahangiri 2020 10.1016/j.applthermaleng.2019.114817 [ABSTRACT, earlier review].

---

## 5. Recommended framing, venue, title

### Framing
Do not claim to be first on pulsed loads, recovery or filler-fraction optimisation. Position the paper as follows:
1. Reproduce Singh 2021 (code-to-code) to show the solver is right.
2. Move to the **GPU / AI-accelerator regime**: data-center flux, cold-plate-level h_eff, iteration-scale and job-scale bursts from measured traces.
3. Answer a practical question: **when does a filler-enhanced PCM layer beat plain copper, and with what filler fraction?** Report the answer as a map, with an honest uncertainty band from the k(φ) model.

### Venue
- **First choice (conference):** IEEE ITherm or THERMINIC. Most of the closest work (Lago, Mirza, Singh 2024, Boteler, ParaPower, De Paepe, Morphew) appeared at these two, so reviewers will know the context. Check the next submission deadlines; the 2027 ITherm abstract deadline may already have passed. EuroSimE is a fallback that fits simulation-only work.
- **Journal (extended version):** **IEEE Trans. CPMT**. It published Singh 2021, Saha 2012, Stupar 2012 and Randriambololona 2024, which are exactly the papers this one extends. IJHMT or Applied Thermal Engineering are the alternatives if the dimensionless regime map (N2) becomes the core.

### Working title
"When Does Phase-Change Buffering Help AI Accelerators? A Burst-Length, Duty-Cycle and Heat-Sink Map for Filler-Enhanced Paraffin Under Measured GPU Workloads"

### Contribution statement (3 bullets)
1. A verified 2D enthalpy solver (Stefan, energy balance, code-to-code against Singh et al. 2021, and the open Oelkers et al. 2026 Zth dataset), released as open Python code.
2. A PCM-usefulness map over burst length × duty cycle × effective heat-transfer coefficient. It shows where filler-enhanced paraffin beats an equal-volume and an equal-mass copper block at GPU-level power, and the best filler fraction inside that window, as periodic-steady-state values.
3. A trace-driven test: measured GPU training and inference traces are placed on the map, an equivalent-square-wave reduction is checked, and the sensitivity of the optimum to the k(φ) model and filler type is reported as a design band.

### Likely reviewer attacks and defences

| Attack | Defence |
|---|---|
| No experiments | Use published and open data: (a) code-to-code reproduction of Singh 2021 trends (same model class); (b) comparison with the open Oelkers et al. 2026 Zth(t) dataset (composite with copper spreader, conduction-dominated); (c) Stefan analytic case and energy-balance residual. State that the claims are comparative (PCM vs metal, φ vs φ), which are more robust than absolute temperatures. |
| 2D, conduction only | Foam and graphite composites suppress melt convection. Singh 2021 made the same assumption for Cu/eicosane. For pure paraffin, show a sensitivity run with an effective-conductivity enhancement factor and mark those results as indicative. Report the main results in dimensionless form. |
| "Already done by Singh 2021 / Singh 2026" | Show the reproduction, then the differences: data-center flux and h_eff, a continuous duty-cycle axis, periodic steady state, the equal-volume and equal-mass metal baseline, realistic k(φ) models with a band, and real traces. |
| k(φ) is assumed | Make this a result (N3). Show the band across Maxwell–Eucken with knock-down, Hashin–Shtrikman bounds and a measured EG curve, and say where conclusions do not depend on the model. |
| Laptop GPU traces scaled up | Use the trace shape only. Report results against dimensionless burst length and duty cycle. Add synthetic iteration-scale square waves motivated by AI-training power swings (Choukse 2025). State the nvidia-smi sampling limit (about 100–200 ms at best). |
| PCM adds steady-state resistance | Report a steady-state penalty metric next to the transient benefit (as Deckard 2022 frames the trade-off). |
| No degradation or supercooling | State as limitations. Cite Morphew 2025 for cycling stability of EG composites. |

---

## 6. Recommended changes to the project plan (README) — not applied

1. **Re-rank the gaps.** Lead with G6 refined as N1 ("when does PCM beat metal under GPU bursts"). Make G1/G2 supporting context. Cite Saha & Dutta 2012, Stupar 2012 and Singh 2021 as prior work on cyclic loads and recovery. Drop any wording that implies recovery time or load-dependent φ is new.
2. **Rewrite the slide-7 gap text**, for example: "Prior work shows PCM buffering for pulses and that the best filler fraction depends on the pulse. It is not known when filler-enhanced PCM beats plain copper at data-center GPU power, cold-plate cooling and real bursty workloads. We map this window and the best filler fraction, with a conductivity-model uncertainty band."
3. **Add metal baselines.** Compare against an equal-volume copper (and aluminium) block and an equal-mass block, not only "no PCM".
4. **Add an h_eff sweep** (air about 10–100, cold plate about 10³–10⁴ W/m²K effective) as a third map axis or as panels.
5. **Periodic steady state.** Run until the change in peak temperature between cycles is below a threshold (for example 0.1 K). Report steady-state peak, cycles to reach it, and drift. Do not stop at a fixed cycle count.
6. **k(φ) models.** Implement parallel (for the Singh 2021 reproduction), Maxwell–Eucken with knock-down, Hashin–Shtrikman bounds, and one measured EG curve. Keep L(φ) on a mass basis for dense fillers.
7. **Change the benchmark choice.** Replace Ang 2024 / Husainy 2026 (convection-dominated paraffin, 3D) as the primary benchmark with: (a) code-to-code reproduction of Singh 2021 Figs. 9–11 trends; (b) the open Oelkers et al. 2026 Zenodo Zth(t) dataset (no digitising). Keep Husainy only as an optional check of the convection limitation. Check the dataset's README for geometry and boundary conditions first.
8. **Non-dimensionalise.** Define Fo_on, D, Ste, Bi and the pulse-energy / latent-capacity ratio in `metrics.py`, so the N2 regime map comes almost for free.
9. **Workloads.** Add synthetic iteration-scale square waves (about 0.1–10 s periods) to represent AI-training compute/communication swings, alongside the nvidia-smi traces. Note the sampling limit of the traces.
10. **RC model.** Keep it as an app tool only. Do not list it as a research contribution, because G5 is covered.
11. **Status table.** After the solver exists, add a "Reproduce Singh 2021" item as the session-2 validation milestone.

---

## 7. Reference list

1. Singh, A.; Rangarajan, S.; Choobineh, L.; Sammakia, B. (2021). Thermal management of electronics during continuous and intermittent operation mode employing PCM-based heat sinks—numerical study. IEEE Trans. Compon. Packag. Manuf. Technol. 11(11), 1783–1791. https://doi.org/10.1109/TCPMT.2021.3108054 [FULLTEXT]
2. Saha, S. K.; Dutta, P. (2012). Thermal management of electronics using PCM-based heat sink subjected to cyclic heat load. IEEE TCPMT 2, 464–473. https://doi.org/10.1109/TCPMT.2011.2180021 [FULLTEXT]
3. Saha, S. K.; Dutta, P. (2015). Performance analysis of heat sinks with phase-change materials subjected to transient and cyclic heating. Heat Transf. Eng. 36, 1349–1359. https://doi.org/10.1080/01457632.2015.1003714 [ABSTRACT]
4. Stupar, A.; Drofenik, U.; Kolar, J. W. (2012). Optimization of phase change material heat sinks for low duty cycle high peak load power supplies. IEEE TCPMT 2, 102–115. https://doi.org/10.1109/TCPMT.2011.2168957 [FULLTEXT]
5. Lago, J. C.; González Fernández, V.; Barako, M. T.; Shamberger, P. J. (2023). Thermal impedance and dynamics of phase change materials under pulse train heating. ITherm 2023, 1–8. https://doi.org/10.1109/ITherm55368.2023.10177585 [FULLTEXT]
6. Lago, J. C.; González Fernández, V.; Hoe, A.; Barako, M. T.; Shamberger, P. J. (2026). Thermal impedance in pulsed energy storage systems with phase change materials. J. Appl. Phys. 139, 015106. https://doi.org/10.1063/5.0304273 [ABSTRACT]
7. Oelkers, L. H.; Kim, S.; McAfee, R. C.; Wilson, A. A.; Fish, M.; Shamberger, P. J. (2026). Heat transfer coefficient effect on thermal impedance of phase change composites. Int. J. Heat Mass Transf. 261, 128493. https://doi.org/10.1016/j.ijheatmasstransfer.2026.128493 [ABSTRACT]
8. Oelkers, L. H.; McAfee, R. C.; Fish, M.; Shamberger, P. J. (2026). Thermal boundary conditions and the limits of cumulative structure functions for phase change composites — data set. Zenodo. https://doi.org/10.5281/zenodo.23852372 [ABSTRACT]
9. Hoe, A.; Martinez, C.; Barako, M.; Shamberger, P. J. (2021). Dynamic characterization of phase change materials under harmonic heating. ITherm 2021, 1162–1167. https://doi.org/10.1109/ITherm51669.2021.9503173 [FULLTEXT]
10. Shamberger, P. J.; Hoe, A.; Deckard, M.; Barako, M. T. (2020). Effects of boundary conditions on the dynamic response of a phase change material. ITherm 2020, 985–992. https://doi.org/10.1109/ITherm45881.2020.9190311 [META]
11. Randriambololona, A. M.; Manepalli, V. V.; McAfee, R. C.; Ojha, B.; et al. (2024). Three-component composite PCM for electronics subject to transient/pulsed heat loads. IEEE TCPMT 14, 2248–2257. https://doi.org/10.1109/TCPMT.2024.3376234 [FULLTEXT]
12. Boteler, L.; Fish, M.; Berman, M.; Wang, J. (2019). Understanding trade-offs of phase change materials for transient thermal mitigation. ITherm 2019, 870–877. https://doi.org/10.1109/ITHERM.2019.8757253 [FULLTEXT, partial]
13. Deckard, M.; Shamberger, P.; Fish, M.; Berman, M.; Wang, J.; Boteler, L. (2019). Convergence and validation in ParaPower: a design tool for phase change materials in electronics packaging. ITherm 2019, 878–885. https://doi.org/10.1109/ITHERM.2019.8757334 [ABSTRACT]
14. Deckard, M. E.; Sharar, D. J.; Fish, M.; Shamberger, P. J. (2022). Phase change material behavior in finite thickness slabs under a step response heat. J. Electron. Packag. 145, 011201. https://doi.org/10.1115/1.4054651 [ABSTRACT]
15. Mirza, S.; Amon, C. H.; Chandra, S. (2023). PCM-based cooling systems subject to periodic heating: lumped analysis and experimental verification. ITherm 2023, 1–7. https://doi.org/10.1109/ITherm55368.2023.10177515 [FULLTEXT]
16. Mirza, S.; Amon, C. H.; Chandra, S. (2024). Thermal response to periodic heating of a heat sink incorporating a phase change material. Int. J. Heat Mass Transf. 229, 125761. https://doi.org/10.1016/j.ijheatmasstransfer.2024.125761 [ABSTRACT]
17. Akula, R.; Balaji, C. (2023). Characterization of PCM-based heat sinks for cyclic heat loads. Heat Transf. Eng. 46, 51–71. https://doi.org/10.1080/01457632.2023.2295083 [ABSTRACT]
18. Ye, F.; Dong, Y.; Opolot, M.; Zhao, L.; Zhao, C. (2024). Assessment of thermal management using a PCM heat sink under cyclic thermal loads. Energies 17, 4888. https://doi.org/10.3390/en17194888 [ABSTRACT]
19. Nandan, R.; Arumuru, V.; Das, M. K. (2024). An experimental investigation into PCM-integrated heat sinks under varying duty cycles. J. Energy Storage 97, 112905. https://doi.org/10.1016/j.est.2024.112905 [META]
20. Wang, H.; Wang, H.; Wang, J.; Luo, D.; Yan, Y.; Ren, Y. (2025). Investigation of thermal management performance of electronic devices with PCM and pin fin heat sinks under periodic heating and cooling cycles. Energy Convers. Manag. 342, 120107. https://doi.org/10.1016/j.enconman.2025.120107 [META]
21. Bhatti, O. G.; Shah, N. U. H.; Manzoor, S. (2026). Multi-criteria assessment of 2.5D metal lattice enhanced PCM heat sinks under transient ON/OFF loading. Appl. Therm. Eng. 308, 133443. https://doi.org/10.1016/j.applthermaleng.2026.133443 [META]
22. Zhang, X.; Kang, Z.; Khalfaoui, N.; Guo, X.; Hu, X. (2025). Transient thermal behavior of various PCM-based heat sinks subjected to pulsed heat flux. Case Stud. Therm. Eng. 73, 106511. https://doi.org/10.1016/j.csite.2025.106511 [ABSTRACT]
23. Nedumaran, M. S.; Gnanasekaran, N.; Hooman, K. (2023). Extensive analysis of PCM-based heat sink with different fin arrangements under varying load conditions and variable aspect ratio. J. Energy Storage 73, 108870. https://doi.org/10.1016/j.est.2023.108870 [ABSTRACT]
24. Ahmed, T.; Bhouri, M.; Groulx, D.; White, M. A. (2019). Passive thermal management of tablet PCs using PCMs: intermittent operation. Appl. Sci. 9, 902. https://doi.org/10.3390/app9050902 [ABSTRACT]
25. Kim, S.; Kim, H.; King, W. P.; Miljkovic, N. (2025). Optimal phase change material integration strategies for maximizing electronic device reliability. Appl. Therm. Eng. 267, 125736. https://doi.org/10.1016/j.applthermaleng.2025.125736 [ABSTRACT]
26. Yang, T.; Braun, P. V.; Miljkovic, N.; King, W. P. (2021). Phase change material heat sink for transient cooling of high-power devices. Int. J. Heat Mass Transf. 170, 121033. https://doi.org/10.1016/j.ijheatmasstransfer.2021.121033 [ABSTRACT]
27. Singh, A.; Rangarajan, S.; Sammakia, B. (2024). Utilizing Ragone framework for optimized PCM-based heat sink design in electronic cooling applications. Int. J. Heat Mass Transf. 227, 125518. https://doi.org/10.1016/j.ijheatmasstransfer.2024.125518 [ABSTRACT, via NSF PAR]
28. Singh, A.; Rangarajan, S.; Sammakia, B. (2024). A novel framework to design phase change material composite for cooling of electronic devices. ITherm 2024, 1–8. https://doi.org/10.1109/ITherm55375.2024.10709475 [ABSTRACT]
29. Singh, A.; Rangarajan, S.; Sammakia, B. (2026). Predictive correlation of optimum phase change material for thermal energy storage. Commun. Eng. 5, 143. https://doi.org/10.1038/s44172-026-00655-y [ABSTRACT]
30. Singh, A.; Rangarajan, S.; Choobineh, L.; Sammakia, B. (2021). Figure of merit-based optimization approach of PCM-based composites for portable electronics using simplified model. J. Electron. Packag. 144, 021104. https://doi.org/10.1115/1.4052074 [ABSTRACT]
31. Barako, M. T.; Lingamneni, S.; Katz, J. S.; Liu, T.; Goodson, K. E.; Tice, J. B. (2018). Optimizing the design of composite phase change materials for high thermal power density. J. Appl. Phys. 124, 145103. https://doi.org/10.1063/1.5031914 [ABSTRACT]
32. James, N.; Mahvi, A. J.; Woods, J. (2022). Optimizing phase change composite thermal energy storage using the thermal Ragone framework. J. Energy Storage 56, 105875. https://doi.org/10.1016/j.est.2022.105875 [META]
33. Shang, B.; Hu, J.; Yu, X.; Xie, B.; Wu, R.; Luo, X. (2017). Optimization of filling mass fraction for composite PCMs based thermal management system. InterPACK 2017, V001T01A027. https://doi.org/10.1115/ipack2017-74196 [ABSTRACT]
34. Mallow, A.; Gluesenkamp, K.; Abdelaziz, O. A.; Graham, S. (2017). Optimization of graphite composite latent heat storage systems. InterPACK 2017, V001T04A002. https://doi.org/10.1115/ipack2017-74244 [ABSTRACT]
35. Hoe, A.; Barako, M. T.; Tamraparni, A.; Zhang, C.; Elwany, A.; Felts, J. R. (2022). Objective oriented phase change material composite heat sink design. Appl. Therm. Eng. 209, 118235. https://doi.org/10.1016/j.applthermaleng.2022.118235 [META]
36. Tripathi, P. M.; Marconnet, A. (2023). A new thermal management figure of merit for PCM selection considering geometry. ITherm 2023, 1–5. https://doi.org/10.1109/ITherm55368.2023.10177527 [FULLTEXT]
37. Shao, L.; Raghavan, A.; Kim, G.-H.; Emurian, L.; Rosen, J.; Papaefthymiou, M. C.; et al. (2016). Figure-of-merit for phase-change materials used in thermal management. Int. J. Heat Mass Transf. 101, 764–771. https://doi.org/10.1016/j.ijheatmasstransfer.2016.05.040 [META]
38. Morphew, D.; Nwoye, E.; Park, H.; Ahmed, S.; Felts, J. R.; Yu, C.; et al. (2025). Rate of thermal energy storage in composite phase change material slabs. ITherm 2025, 1–6. https://doi.org/10.1109/ITherm55376.2025.11235710 [FULLTEXT]
39. Raghavan, A.; Luo, Y.; Chandawalla, A.; Papaefthymiou, M.; et al. (2012). Computational sprinting. HPCA 2012, 1–12. https://doi.org/10.1109/HPCA.2012.6169031 [META]
40. Shao, L.; Raghavan, A.; Emurian, L.; Papaefthymiou, M. C.; et al. (2014). On-chip phase change heat sinks designed for computational sprinting. SEMI-THERM 2014, 29–34. https://doi.org/10.1109/SEMI-THERM.2014.6892211 [ABSTRACT]
41. Kaplan, F.; De Vivero, C.; Howes, S.; Arora, M.; Homayoun, H.; et al. (2014). Modeling and analysis of phase change materials for efficient thermal management. ICCD 2014, 256–263. https://doi.org/10.1109/ICCD.2014.6974690 [ABSTRACT]
42. Kaplan, F.; Coskun, A. K. (2015). Adaptive sprinting: how to get the most out of phase change based passive cooling. ISLPED 2015, 37–42. https://doi.org/10.1109/ISLPED.2015.7273487 [ABSTRACT]
43. De Vivero, C.; Kaplan, F.; Coskun, A. K. (2015). Experimental validation of a detailed phase change model on a hardware testbed. InterPACK 2015, V001T09A086. https://doi.org/10.1115/ipack2015-48568 [ABSTRACT]
44. Skach, M.; Arora, M.; Hsu, C.-H.; Li, Q.; Tullsen, D.; Tang, L.; et al. (2015). Thermal time shifting: leveraging phase change materials to reduce cooling costs in warehouse-scale computers. ISCA 2015, 439–449. https://doi.org/10.1145/2749469.2749474 [ABSTRACT]
45. Skach, M.; Arora, M.; Hsu, C.-H.; Li, Q.; Tullsen, D.; Tang, L.; et al. (2017). Thermal time shifting: decreasing data center cooling costs with phase-change materials. IEEE Internet Comput. 21, 34–43. https://doi.org/10.1109/MIC.2017.2911418 [ABSTRACT]
46. Skach, M.; Arora, M.; Tullsen, D.; Tang, L.; Mars, J. (2018). Virtual melting temperature: managing server load to minimize cooling overhead with phase change materials. ISCA 2018, 15–28. https://doi.org/10.1109/ISCA.2018.00013 [ABSTRACT]
47. Bhatasana, M.; Marconnet, A. (2025). Phase change materials as thermal buffers for power electronics modules with transient heat loads. Energy Convers. Manag. 343, 119931. https://doi.org/10.1016/j.enconman.2025.119931 [ABSTRACT, via Purdue lab page]
48. Zhang, X.; Jin, R.; He, F.; Li, X.; Li, R. (2026). Mission-profile-based junction temperature assessment of PCM-integrated wind turbine power modules under overcurrent operation. ECCE Europe 2026, 1–5. https://doi.org/10.1109/ECCEEurope67962.2026.11737841 [FULLTEXT]
49. De Paepe, M.; Goderis, M.; Rogiers, J.; Plas, W.; De Paepe, M. (2026). Lumped-parameter modelling of PCM-integrated heat sinks with experimental validation. THERMINIC 2026, 1–10. https://doi.org/10.1109/THERMINIC70452.2026.11779807 [FULLTEXT]
50. Piccirillo, F.; Catalano, A.; Scognamillo, C.; Iasiello, M.; et al. (2025). Circuit-based thermal modeling of phase change materials for fast dynamic simulations. THERMINIC 2025, 1–6. https://doi.org/10.1109/THERMINIC65879.2025.11216909 [META]
51. Bhadoria, S.; Dijkhuizen, F.; Zhang, X.; Ran, L.; Nee, H.-P. (2024). Over-current capability of silicon carbide and silicon devices for short power pulses with copper and phase change materials below the chip. Energies 17, 462. https://doi.org/10.3390/en17020462 [ABSTRACT]
52. Ahmadi, B.; Bigham, S. (2024). PCM-impregnated heat sinks for transient thermal management of GaN electronic chips. ITherm 2024, 1–6. https://doi.org/10.1109/ITherm55375.2024.10709454 [META]
53. Choukse, E.; Warrier, B.; Heath, S.; Belmont, L.; Zhao, A.; et al. (2025). Power stabilization for AI training datacenters. arXiv:2508.14318. https://doi.org/10.48550/arXiv.2508.14318 [ABSTRACT]
54. Ko, M.-S.; Zhu, H. (2026). Wide-area power system oscillations from large-scale AI workloads. IEEE Trans. Power Syst. 41, 3908–3921. https://doi.org/10.1109/TPWRS.2026.3685506 [ABSTRACT]
55. Mathew, J.; Krishnan, S. (2021). A review on transient thermal management of electronic devices. J. Electron. Packag. https://doi.org/10.1115/1.4050002 [ABSTRACT, earlier review]
56. Dubert, D.; Šeta, B.; Massons, J.; Gavaldà, J.; et al. (2024). Enhancing PCM thermal management in multi-cycle melting-solidification. Int. Commun. Heat Mass Transf. 157, 107741. https://doi.org/10.1016/j.icheatmasstransfer.2024.107741 [ABSTRACT, earlier review]
57. Ding, B.; Feng, W.; Fang, J.; Li, S.; Gong, L. (2022). How natural convection affect cooling performance of PCM heat sink. Int. J. Heat Mass Transf. 184, 122272. https://doi.org/10.1016/j.ijheatmasstransfer.2021.122272 [META]
58. König-Haagen, A.; Diarce, G. (2022). Comparison of corrected and uncorrected enthalpy methods for solving conduction-driven solid/liquid phase change problems. Energies 16, 449. https://doi.org/10.3390/en16010449 [META]
59. Hoe, A.; Perez-Nunez, D.; Felts, J. R.; Shamberger, P. J. (2022). Numerical evaluation of thermal energy storage rate in planar and cylindrical PCM composites. J. Energy Storage 55, 105430. https://doi.org/10.1016/j.est.2022.105430 [META]
60. Tamraparni, A.; Hoe, A.; Deckard, M. E.; Zhang, C.; et al. (2023). Design and optimization of composite PCM for cylindrical thermal energy storage. Int. J. Heat Mass Transf. 208, 123995. https://doi.org/10.1016/j.ijheatmasstransfer.2023.123995 [META]
61. Li, M.; Zhu, L. (2025). Theoretical framework for designing phase change material systems. J. Fluid Mech. 1015, A7. https://doi.org/10.1017/jfm.2025.10262 [ABSTRACT]
62. Motahar, S.; Jahangiri, M. (2020). Transient heat transfer analysis of a PCM heat sink using experimental data and artificial neural network. Appl. Therm. Eng. 167, 114817. https://doi.org/10.1016/j.applthermaleng.2019.114817 [ABSTRACT, earlier review]

---

## Addendum (2026-12-17): the five Elsevier papers, abstracts read

Read on ScienceDirect in the user's Firefox (abstract pages; no institutional full text, nothing downloaded). ResearchGate had neither abstract nor full text for Nandan 2024. Tags below upgrade refs 19, 20, 21, 32 and 35 from [META] to [ABSTRACT].

| Paper | What it did | Effect on our gaps |
|---|---|---|
| Nandan, Arumuru & Das 2024 (J. Energy Storage 97, 112905) | Experiment. Three heat-sink geometries, two organic PCMs, three duty cycles (heating 2700 s, cooling 0.15–0.5 of that), four cycles. PCM benefit on base temperature falls from 6–9 % in cycle 1 to 3–5 % by cycle 4; thermal resistance rises with cycle number. | Supports cycle-to-cycle drift as known (G2 stays "mostly covered"). No filler fraction, no metal baseline, no GPU loads: N1 unaffected. |
| Wang H. et al. 2025 (Energy Convers. Manag. 342, 120107) | 3D model of a SiC MOSFET under sinusoidal load. Compares PCM types, expanded graphite, pin-fin shape and fin volume fraction. | Power electronics, sinusoidal, no metal-only baseline. N1 unaffected. Cite under G1. |
| Bhatti, Shah & Manzoor 2026 (Appl. Therm. Eng. 308, 133443) | Enthalpy-porosity model. 2.5D aluminium lattices (square, octagonal, honeycomb) at a fixed 20 % volume fraction in paraffin; one 20 W, 10 min ON / 80 min OFF cycle. | Topology at fixed fraction, single cycle. N1/N3 unaffected. |
| James, Mahvi & Woods 2022 (J. Energy Storage 56, 105875) | Finite-difference model of planar PCM thermal-storage heat exchangers with conductivity additives; thermal Ragone framework. Additive volume fraction **and phase-transition temperature** optimised together; optimum depends strongly on required power (higher power → transition temperature further from use temperature, more additive). Reduced models within 2 %. | **Narrows M1.** Joint Tm + filler optimisation exists for building/HVAC thermal storage. M1 must cite it and differ on: electronics, a hard throttle limit, coolant-inlet-bounded Tm window, and pulsed GPU loads. |
| Hoe, Barako, Tamraparni, Zhang, Elwany & Felts 2022 (Appl. Therm. Eng. 209, 118235) | Analytical framework for rectangular and cylindrical composite PCM heat sinks. Two regimes: rate-limited vs capacitance-limited. Closed-form optimal volume fraction per objective, form factor and boundary condition; validated against numerics and experiments. Single melting event. | **Narrows N3** (a closed-form optimum already exists for one melt). Use it: compare our solver's single-pulse optimum against Hoe's formula as a validation step, then show where it fails under repeated pulses and partial refreeze. |

**Net effect.** No paper covers N1 (PCM vs equal-volume/equal-mass copper under GPU-like repeated bursts at data-center flux). M1 is narrowed by James 2022 but survives in the electronics setting. N3 should be reframed: "Hoe 2022's single-melt optimum vs the cyclic optimum", which is also a cheap extra validation.
