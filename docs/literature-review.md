# Open research gaps: PCM / nano-enhanced PCM thermal management of electronics (literature check)

Scope: PCM and filler-enhanced PCM heat sinks for electronics and data-center hardware under transient or bursty load, plus numerical modelling. Targeted at a 4-student, ~10-week, simulation-first Python project (2D enthalpy solver, laptop GTX 1650 for power traces).

**Evidence standard.** Publisher pages (Elsevier, Springer, Nature, ASME) blocked automated fetching. "VERIFIED" below means I retrieved the record and the abstract text from the NSF PAR page, Crossref, Semantic Scholar or OpenAlex, and the claim is in that abstract. "META" means title, authors, venue and DOI resolve, but no abstract text was retrievable, so I make no claim about content. "UNVERIFIED" means search snippet only. "Absence of prior work" statements reflect a limited search (about a dozen queries), not an exhaustive survey. Paywalled reviews' "future work" sections were not read, so the gaps are my synthesis from abstracts, not quotations from those sections.

## Summary table (ranked by feasibility for this project)

| # | Gap | Feasibility | Project idea | Covered by current plan? |
|---|-----|-------------|--------------|--------------------------|
| G1 | Behaviour of PCM composites under realistic, repeated/pulsed load (frequency and duty cycle, "anti-resonance") is poorly mapped | High | Square-pulse and GPU-trace sweep; map buffering vs burst duration and duty cycle | Yes |
| G2 | Regeneration: re-solidification time and multi-cycle drift limit usable buffering | High | Cycle-to-cycle peak drift and recovery-time metrics; "stored latent energy not recovered" map | Yes |
| G3 | Filler loading trades conductivity against latent capacity; best loading depends on load, not just on the material | Med-High | Filler fraction vs workload design map with explicit effective-k and latent-penalty models | Yes (partly: needs explicit k(phi), L(phi) models) |
| G4 | No shared, reproducible validation basis; each group uses its own model, geometry and tolerance | Medium | Verify against analytical (Stefan) case, then validate on 1-2 published curves; grid/dt study; report error in a table | Partly |
| G5 | Fast design-oriented (reduced-order) models of PCM sinks validated against full solvers | Medium | Fit an RC/Foster network to solver output; test on held-out traces | No (small add-on) |
| G6 | Scaling small-device PCM results to data-center power levels and chip-level hotspots | Medium | Dimensionless scaling (Biot, Stefan, pulse Fourier numbers) plus scaled GPU traces | Partly |
| G7 | Natural convection in the melt and 3D effects in PCM heat sinks | Low-Med | 2D enthalpy-porosity with buoyancy; or quantify 2D-conduction error against a published 3D case | No (stated limitation) |
| G8 | Long-term stability: filler sedimentation, latent-heat fade, leakage over thousands of cycles | Low (needs lab) | Out of scope; state as limitation | No |

## Gap detail

### G1. Pulsed / bursty load behaviour of composite PCMs
- **Known.** PCM-conductive-matrix composites can buffer transient spikes. Yang, Braun, Miljkovic and King (2021) report a Cu-foam / Field's-metal heat sink on GaN devices that cut junction temperature by 10-20 C during phase change, with cooling time up to 2x longer than solid Cu, and a validated RC model [VERIFIED, abstract].
- **Open.** Lago, Gonzalez Fernandez, Barako and Shamberger (2023) state that "the dynamics of the transient heat transfer process of such a PCM composite under high power pulses remains unclear", that numerical models predict an anti-resonance zone of maximal buffering depending on conductivity, heat capacity, latent heat and thickness, and that identifying it experimentally is hard because the response is nonlinear [VERIFIED, abstract]. Singh, Rangarajan and Sammakia (2024) show the latent energy actually stored before a cutoff temperature depends on heat rate, and use Ragone plots to choose designs [VERIFIED, abstract]. Mathew and Krishnan's review (2021) frames the field around time-varying workloads and calls for package-level R/C guidelines [VERIFIED, abstract].
- **Project idea.** Sweep pulse width and duty cycle for baseline / pure PCM / filled PCM; report peak temperature, melt fraction at end of burst, and the anti-resonance-like optimum thickness or frequency. Then repeat with scaled GTX 1650 traces (training, inference, idle, step). Effort: about 3 weeks for 2 students once the solver exists.

### G2. Regeneration and multi-cycle behaviour
- **Known.** Dubert et al. (2024) study multi-cycle melting-solidification and show timing the switch between hot and cold phases improves heat extraction, using Ga and n-eicosane [VERIFIED, abstract; fluid-dynamics setting with Marangoni convection, not electronics]. Yang et al. (2021) report longer cooling time as a cost of the PCM sink.
- **Open.** I found no electronics-oriented study that reports re-solidification time and cycle-to-cycle peak drift as design metrics under variable duty cycles (limited search). If the PCM does not fully re-freeze before the next burst, its buffering capacity drifts down.
- **Project idea.** Run N bursts in a row; define recovery time to a solid fraction threshold and peak-drift per cycle; map the minimum idle time needed per filler fraction. Effort: about 1.5 weeks on top of G1 (mostly post-processing).

### G3. Filler trade-off is workload dependent
- **Known.** Said et al. (2024) review NePCMs and note that charging and discharging are limited by low conductivity and that nanoparticle dispersion is a reliable route [VERIFIED, abstract]. Other results found only via snippets (UNVERIFIED): latent heat generally falls with added filler, and measured conductivity is often below percolation or effective-medium predictions (Critical review 2025; a 2023 study found in the same search); I did not open them and do not cite them as evidence.
- **Open.** Most results are reported as material properties or single-condition runs. Ragone-type system-level comparison exists for Cu foam (Singh et al. 2024) but not, as far as I found, for graphite/copper particle loading across a family of workloads.
- **Project idea.** Use a conductivity model k(phi) (e.g. Maxwell-Eucken, with a stated interfacial-resistance knockdown) and linear latent-heat reduction L(phi) = L0(1-phi), both from literature values; plot best phi vs burst length and duty cycle, including mass and volume constraints. Effort: about 2 weeks. Main risk: results depend on the assumed k(phi), so include a sensitivity band and say so.

### G4. Validation and reproducibility
- **Known.** Ang et al. (2024) assess and validate a PCM-heatsink numerical model on thermoelectric devices [META; title only]. Husainy, Kale and Roy (2026) validate a 3D enthalpy-porosity model against paraffin heat sinks (42 and 55 C, 60 and 120 mm, 5-15 W) with about 13% deviation [VERIFIED, abstract via Crossref].
- **Open.** A building-PCM commentary found by search says every group has its own model and benchmark results are too fragmentary for general guidelines (UNVERIFIED, snippet; building context, not electronics). Experimental curves for composites at known power levels are scarce in open form.
- **Project idea.** Three-level validation: (1) 1D Stefan analytical limit, (2) energy-balance closure, (3) one digitized published curve. Report error metrics and grid/dt convergence in a table. Effort: about 2 weeks. Risk: digitizing curves, and missing property data in papers.

### G5. Reduced-order models
- **Known.** Yang et al. (2021) validated an RC model [VERIFIED]. Motahar and Jahangiri (2020) used an ANN on experimental PCM-sink data [VERIFIED, abstract]. Silva et al. (2026) report surrogate-based optimisation of a finned PCM sink [META].
- **Open.** The accuracy limits of RC/surrogate models under trace-driven duty cycles are not established (my inference; not a claim from these papers).
- **Project idea.** Fit a small nonlinear RC network (with a temperature-dependent capacitance) to the solver, test on held-out traces, report error and speedup. Effort: about 1.5 weeks.

### G6. Data-center scale and chip-level realism
- **Known.** Ahmad and Kumar (2026) review PCM-based management for power electronics and data centers [META; abstract unavailable].
- **Open.** Power-trace characterisation of GPU workloads exists in energy/power-systems literature (UNVERIFIED snippets, mostly SSRN preprints), but I found no study that drives a PCM thermal model with measured GPU traces.
- **Project idea.** Log nvidia-smi power at 10 Hz for the GTX 1650 (note: board power is about tens of watts and nvidia-smi sampling is coarse, so state the time resolution), then scale to data-center power density by dimensionless matching rather than raw multiplication. Effort: about 1 week.

### G7. Natural convection and 3D
Ding et al. (2022), "How natural convection affect cooling performance of PCM heat sink", exists [META; no abstract]. Natural convection in the melt matters for paraffins but is weak for high-k composites and for solid-solid PCMs. A 2D conduction-only model is a stated limitation. A cheap addition is an effective-conductivity enhancement factor, flagged as an approximation.

### G8. Long-term degradation
Needs thousands of physical cycles; not feasible without hardware. State as out of scope.

## How well does the current plan cover the gaps?

Strong on G1, G2, G3 (the plan's design map is the G3 deliverable). Partial on G4 and G6. Not covered: G5, G7, G8.

**Lead with G1 + G2 (trace-driven transient and regeneration behaviour), with G3 as the headline design-map output.** This is where the plan is already pointed, it needs no hardware, and the closest prior work I found (Lago 2023, Singh 2024, Yang 2021) is experimental or single-condition, so the multi-workload, multi-cycle map is a plausible original contribution (stated with the caveat of a limited search).

**Small additions that strengthen it**
1. Add an explicit k(phi)/L(phi) model with a sensitivity band (otherwise G3 results are arbitrary).
2. Add a square-pulse sweep to locate the anti-resonance optimum, which gives a clean comparison to Lago et al.
3. Add the 1D Stefan analytical check and an energy-balance residual to the validation table.
4. Add a small RC fit (G5), roughly a week, giving a design-ready model.
5. Write the limitations (2D, no natural convection, no degradation, laptop-GPU trace scaled) on the slide.

## Slide reference check

| Ref | Resolves? | Matches slide? | Note |
|-----|-----------|----------------|------|
| [1] Said et al., Prog. Energy Combust. Sci. 104, 101162 (2024), DOI 10.1016/j.pecs.2024.101162 | Yes | Yes | NePCM review, but its abstract emphasises solar/thermal energy storage, not electronics. Abstract VERIFIED. |
| [2] Akhil Krishnan S.R. et al., Int. J. Therm. Sci. 208, 109409 (Feb 2025), DOI 10.1016/j.ijthermalsci.2024.109409 | Yes | Yes | "Binary solid-solid PCM with heat pipe and Al foam". Slide calls it "Krishnan et al."; first name is Akhil Krishnan. META only. |
| [3] Ang et al., Int. Commun. Heat Mass Transf. 155, 107524 (Jun 2024), DOI 10.1016/j.icheatmasstransfer.2024.107524 | Yes | Yes | PCM heatsink on thermoelectric devices (not a chip heat sink). META only. |
| [4] Husainy, Kale and Roy, J. Mater. Sci.: Mater. Eng. 21, 114 (Jun 2026), DOI 10.1186/s40712-026-00490-1 | Yes | Yes | 3D enthalpy-porosity, about 13% deviation, free convection, paraffin. Abstract VERIFIED. |
| [5] Wang, Chen, Han, Liu, Ding, Zou and Li, "Phase-change materials for thermal management", Nat. Rev. Mater. 11, 851-875 (Sep 2026), DOI 10.1038/s41578-026-00959-7 | Yes | Metadata yes | Abstract paywalled; content UNVERIFIED. |

No mismatch found in title, venue, volume or year.

## Suggested slide text (Research gap)

"PCM buffering of electronics is well demonstrated for single pulses, but design rules for repeated, workload-driven bursts are missing: how filler fraction trades conductivity against latent capacity, and how fast the PCM recovers between bursts. We provide a verified, reproducible 2D enthalpy framework and a filler-fraction vs workload design map (2D, conduction-only, literature properties)."

## References

1. Said, Z.; Pandey, A.; Tiwari, A.; Kalidasan, B.; Jamil, F.; Thakur, A.; Tyagi, V.; Sari, A.; Ali, H. M. (2024). Nano-enhanced phase change materials: Fundamentals and applications. Prog. Energy Combust. Sci. 104, 101162. https://doi.org/10.1016/j.pecs.2024.101162 [VERIFIED, abstract via OpenAlex]
2. Akhil Krishnan S.R.; Suresh, S.; Midhun V.C.; Kalidoss, P.; Josh Shelton, M.; Dharun, S.; Sunil Gavaskar, P. (2025). Experimental and numerical investigation on the performance of binary solid-solid PCMs with integrated heat pipe and aluminium foam based heat sink... Int. J. Therm. Sci. 208, 109409. https://doi.org/10.1016/j.ijthermalsci.2024.109409 [META]
3. Ang, E. Y. M.; Ng, P. S.; Soh, C. B.; Tay, S.; Panisilvam, J.; Wang, P. C. (2024). Assessment and validation of a numerical model for phase change materials heatsink on thermoelectric devices. Int. Commun. Heat Mass Transf. 155, 107524. https://doi.org/10.1016/j.icheatmasstransfer.2024.107524 [META]
4. Husainy, A. S. N.; Kale, S. K.; Roy, A. (2026). Experimental and numerical investigation of PCM heatsink for electronic thermal management applications. J. Mater. Sci.: Mater. Eng. 21, 114. https://doi.org/10.1186/s40712-026-00490-1 [VERIFIED, abstract via Crossref]
5. Wang, S.; Chen, X.; Han, H.; Liu, Z.; Ding, Y.; Zou, R.; Li, T. (2026). Phase-change materials for thermal management. Nat. Rev. Mater. 11, 851-875. https://doi.org/10.1038/s41578-026-00959-7 [META]
6. Mathew, J.; Krishnan, S. (2021). A review on transient thermal management of electronic devices. J. Electron. Packag. https://doi.org/10.1115/1.4050002 [VERIFIED, abstract via Crossref]
7. Lago, J. C.; Gonzalez Fernandez, V.; Barako, M. T.; Shamberger, P. J. (2023). Thermal impedance and dynamics of phase change materials under pulse train heating. ITherm 2023, pp. 1-8. https://doi.org/10.1109/ITherm55368.2023.10177585 [VERIFIED, abstract via Semantic Scholar; PAR record https://par.nsf.gov/biblio/10572256 opened]
8. Singh, A.; Rangarajan, S.; Sammakia, B. (2024). Utilizing Ragone framework for optimized PCM-based heat sink design in electronic cooling applications. Int. J. Heat Mass Transf. 227, 125518. https://doi.org/10.1016/j.ijheatmasstransfer.2024.125518 [VERIFIED, PAR page https://par.nsf.gov/biblio/10529830 opened]
9. Yang, T.; Braun, P. V.; Miljkovic, N.; King, W. P. (2021). Phase change material heat sink for transient cooling of high-power devices. Int. J. Heat Mass Transf., article 121033 (volume not checked). https://doi.org/10.1016/j.ijheatmasstransfer.2021.121033 [VERIFIED, abstract via Semantic Scholar]
10. Dubert, D.; Seta, B.; Massons, J.; Gavalda, J.; Bou-Ali, M.; Ruiz, X.; Shevtsova, V. (2024). Enhancing PCM thermal management in multi-cycle melting-solidification. Int. Commun. Heat Mass Transf., article 107741 (volume not checked). https://doi.org/10.1016/j.icheatmasstransfer.2024.107741 [VERIFIED, abstract via OpenAlex]
11. Motahar, S.; Jahangiri, M. (2020). Transient heat transfer analysis of a PCM heat sink using experimental data and artificial neural network. Appl. Therm. Eng. https://doi.org/10.1016/j.applthermaleng.2019.114817 [VERIFIED, abstract via Semantic Scholar]
12. Ding, B.; Feng, W.; Fang, J.; Li, S.; Gong, L. (2022). How natural convection affect cooling performance of PCM heat sink. Int. J. Heat Mass Transf. https://doi.org/10.1016/j.ijheatmasstransfer.2021.122272 [META]
13. Ahmad, A.; Kumar, A. (2026). Review on PCM-based thermal management for power electronics and datacenters. JOM. https://doi.org/10.1007/s11837-026-08651-5 [META]
14. Silva, L. G.; Borges Ribeiro, G.; M. S. (2026). Surrogate-based optimization of a finned heat sink during the onset of PCM melting. Appl. Therm. Eng. https://doi.org/10.1016/j.applthermaleng.2026.130956 [META]
