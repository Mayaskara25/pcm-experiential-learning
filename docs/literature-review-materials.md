# Materials-science gap candidates (M1–M3): stress test

Date: 2026-12-16/17. This is round 2, after `docs/literature-review-ieee.md`, and it uses the same method and tags.
- [FULLTEXT]: I read the relevant section in the IEEE Xplore HTML full text.
- [ABSTRACT]: the claim is in the abstract I retrieved.
- [META]: the record exists and its DOI resolves, but I did not check the content.

N1 refers to the lead gap from round 1: "when does filler-enhanced PCM beat an equal-volume copper block under GPU bursts".

**Project constraints used for feasibility:** 4 students, about 10 weeks, simulation only, one laptop GTX 1650, a 2D conduction + enthalpy Python solver, and literature properties.

---

## 1. Method and access

- **IEEE Xplore** (built-in browser, institutional access via R V College of Engineering): 13 new queries. Full text read for 12 papers. Two SEMI-THERM records are extended abstracts with no full text and no DOI on the page.
- Queries: solid-solid PCM electronics; metallic / low-melting / Ga / Field's PCM; PCM with cold plate / liquid cooling, transient; PCM melting temperature selection or optimisation in electronics; anisotropic / pyrolytic graphite / diamond spreader with transient or hotspot; HBM / chiplet / 2.5D thermal with spreader or transient; HBM–GPU thermal; PCM with chiplet / 2.5D / HBM / interposer; graphite / graphene / diamond with PCM and spreader or hotspot; TIM pump-out or degradation under power or thermal cycling; pump-out with grease or TIM; liquid-metal / Ga TIM reliability.
- **OpenAlex**: 6 of 20 queries completed (low-melting metal PCM, Ga-alloy PCM, solid-solid PCM electronics, neopentyl glycol, pentaglycerine, polyol PCM). Then the account's daily budget ran out (HTTP 429, retry-after about 21 h).
- **Crossref search**: used as a fallback for the other 14 queries. Only 5 returned before Crossref also rate-limited.
- **Web search**: 2 queries (Ashby-style PCM selection; TIM reliability under AI power swings).
- **DOI checks**: every DOI below was checked through doi.org, and the redirect target was matched to the right IEEE document where I had guessed the DOI pattern. Two IEEE records have no DOI; they are cited by IEEE document number.
- **Effect of the API limits**: non-IEEE coverage for M2 and M3 is thinner than in round 1, so the "not found" statements for those are weaker. IEEE coverage, which is the main venue for M2 and M3, is good.

---

## 2. Verdicts at a glance

| Candidate | Verdict | Feasible for this team? | One-line reason |
|---|---|---|---|
| **M1** PCM class selection for warm-water / cold-plate GPUs | **Survives, narrowed** | **Yes** (cheap add-on to N1) | Figures of merit and class comparisons exist, but generic. No selection framed by the coolant-to-throttle window under GPU bursts was found. |
| **M2** Anisotropic spreader (+PCM) for chiplet / HBM hotspots | **Narrowed (PCM + graphite is covered in power modules)** | **Partly** (2D cross-section only; no HBM floorplan realism) | Graphite + PCM spreading is shown for SiC/IGBT modules (Cheng 2023, 2026). Diamond and graphene spreaders for 2.5D are active IEEE topics. A GPU-burst version is incremental. |
| **M3** TIM degradation under fast AI power swings | **Narrowed / premise contested; not credible as simulation-only** | **No** | Pump-out depends on ΔTj amplitude, mean Tj and frequency. One study found higher frequency gives less pump-out. Modelling it needs warpage FE, grease rheology and degradation data that are not open. |

---

## 3. M1: PCM material selection for warm-water-cooled GPUs

### What exists
- **Figures of merit (FoM) for PCM selection exist, but they ignore the temperature window.**
  - Shamberger 2015: cooling-capacity FoM (J. Heat Transfer) [META].
  - Shao et al. 2016: FoM for PCMs in thermal management [META].
  - Tripathi & Marconnet 2023: timescale-based FoM including geometry. Its future work lists composite PCMs and varied power levels [FULLTEXT].
  - Maiorine et al. 2025 (ITherm) measured density, Tm, latent heat, cp, diffusivity and solid k for nine alloys. They report a "power FoM" (kJ m⁻² K⁻¹ᐟ² s⁻¹ᐟ²) of 85.7 for Indalloy 1 (In-50Sn, Tm about 120 °C) vs about 58–61.5 for Field's metal. They state that complete property data exist only for select metallic PCMs [FULLTEXT].
- **Class comparisons exist, mostly for mobile or power electronics, not cold-plate GPUs.**
  - Metallic vs organic: Boteler 2019, time-scale matching [FULLTEXT, round 1]; Wang J. 2020, two-temperature model of PureTemp29–Ga composites [ABSTRACT]; Singh 2024 Ragone, Ga vs eicosane/Cu foam [ABSTRACT, round 1].
  - Ga in smartphones: 2013 J. Heat Transfer paper [META].
  - Solid-solid vs solid-liquid temperature levelling for chips: IJHMT 2021 [META].
  - Solid-solid PCM heat sinks: Maroliya & Saha 2025 ITherm. This is a cascaded honeycomb of commercial solid-solid PCMs X30/X40 (transitions about 29–41 °C and 39–52 °C) framed for HPC; 31.5% longer safe time, enthalpy-porosity model [FULLTEXT]. Also Akhil Krishnan 2024/2025 [META, round 1] and ATE 2024/2025 solid-solid composite heat sinks [META].
- **Melting temperature vs cooling mode, studied once at system level.** Kim, King, Miljkovic 2025 analyse different PCM melting temperatures and air vs liquid cooling under pulse width / duty cycle loads, optimised for device lifetime [ABSTRACT, round 1]. This is the closest work. Their design variables are geometry and Tm for a composite. They do not compare PCM classes or frame the problem around rising coolant inlet temperature.
- **Practical warnings that a selection map must include:**
  - Ga is incompatible with common packaging metals (McAfee et al. 2020) [META].
  - Ga-based PCMs supercool, and mitigating it is a research topic (Adv. Sci. 2024) [META].
  - Bhatasana & Marconnet (SEMI-THERM 2024): die-level PCM reduces short-timescale fluctuations but carries the usual PCM drawbacks; component-level PCM needs care with package geometry and operation profile [ABSTRACT].
  - Nowottnick et al. 2025 (THERMINIC): metallic PCM embedded in PCBs is feasible, but interface thermal resistance is the open issue [FULLTEXT].
- **Ashby charts for PCMs:** a web search found none (general search only, low confidence). Warm-water servers combined with PCM: none found in IEEE or Crossref. The closest record is a 2015 SEMI-THERM warm-water hybrid server paper without PCM [META].

### Verdict: survives, narrowed
The generic "which PCM has the best FoM" question is covered. What is not covered is a selection rule that ties the allowed Tm window to the coolant inlet temperature, the thermal resistance stack and the idle/burst powers of a GPU, and then ranks material classes inside that window by burst-buffering performance.

### Exact claim
For a cold-plate GPU, a PCM can only buffer bursts if:

T_coolant + R_sink·P_idle (+ margin for refreezing) < T_m < T_throttle − R_jc·P_peak

As warm-water inlet rises from about 30 to 45 °C, this window shrinks and moves up. It removes most paraffins and Ga/EGaIn from the window, keeps In/Bi/Sn eutectics and some solid-solid PCMs near 40–90 °C, and makes the ranking depend on the burst length. High-k metallic PCMs win for short bursts. High-latent organics win only for long bursts.

### Figures that prove it
1. A Tm-window plot: allowed Tm band vs coolant inlet temperature for 2–3 (P_idle, P_peak, R) cases. Candidate materials are drawn as horizontal bars at their Tm, or transition range for solid-solid PCMs.
2. An Ashby-style chart: volumetric latent heat ρL vs power FoM √(kρL)-type, filtered to the window, coloured by class.
3. A solver check: best-in-class materials run through the N1 map, showing that the class winner flips with τ_on.

### Closest prior work to distinguish from
Kim et al. 2025 (Tm and cooling mode, lifetime); Maiorine et al. 2025 (metallic property set and FoM); Tripathi & Marconnet 2023 (FoM with geometry); Maroliya & Saha 2025 (solid-solid PCMs for HPC); Boteler 2019 (metallic + organic time-scale matching).

### Feasibility: yes, and cheap
- The solver already takes any (ρ, cp, k, L, Ts, Tl). M1 is mainly a property table plus a window analysis plus extra solver runs.
- **Data needed:** Tm or transition range, L, ρ, cp (solid and liquid), k (solid and liquid), and hysteresis / supercooling where known, for about 10–15 materials.
- **Open sources:** Maiorine 2025 (nine alloys, full set) [FULLTEXT]; the Metals 2022 review of low-melting metals as PCMs [META]; the NPG/CuO and pentaglycerine processing papers [META]; Maroliya 2025 (X30/X40 transitions) [FULLTEXT]; vendor datasheets for RT paraffins and Indalloy series (not peer-reviewed; label them).
- **Risks:**
  - Solid-solid PCM liquid-free conductivity data are sparse.
  - Sugar alcohols mostly melt near or above the upper window, and supercooling is a known issue for them. Check each value before including it; I did not verify sugar-alcohol properties in this round.
  - Supercooling and hysteresis cannot be captured by a simple enthalpy model. Treat them as a separate refreeze temperature offset (Ts lower on cooling) and show a sensitivity case.

---

## 4. M2: anisotropic spreaders (± PCM) for chiplet / HBM hotspots under transient loads

### What exists
- **Graphite + PCM spreading under pulses is covered for power modules.**
  - Cheng, Zhang, Wei, Feng, Ran 2023 (ECCE): thermal anisotropic graphite (TAG) added to a PCM-integrated power module. Transient Tj 17.2 °C lower and steady Tj 3.9 °C lower, more uniform; FEA + experiment [FULLTEXT].
  - Cheng et al. 2026 (IEEE JESTPE): TAG–Cu composite + PCM on a 1200 V SiC half bridge. 20.6% lower thermal resistance, 9 °C lower under a 10 s 3 p.u. overcurrent, of which 2.6 °C is attributed to faster PCM activation [ABSTRACT].
- **Spreaders for hotspots under cold plates are active work.**
  - Mukhopadhyay et al. 2025 (ITherm): about 10 nm of graphene on a copper spreader under a cold plate; an analytical model within about 12% of experiment at 160 W over 1 cm². Most benefit for small hotspots and thin copper [FULLTEXT].
  - Diamond spreaders for 2.5D chiplets and interposers: IEEE has many 2024–2026 records (diamond-on-chip-on-interposer, DoCoG, diamond 3D scaffolding at IEDM 2024) [META, from result lists].
- **HBM–GPU thermal coupling is studied, but at steady state.** Son et al. 2023 (EDAPS): 3D Fluent study. GPU coupling dominates HBM temperature below about 30 W HBM power, and HBM PHY self-heating dominates above it [FULLTEXT]. Many other 2025–2026 ECTC/TCPMT papers cover HBM–GPU cooling (microfluidics, die-height steps) [META].
- **PCM with chiplet / 2.5D / HBM:** an IEEE query found none that use solid-liquid PCM. The hits used "phase change" in the sense of boiling.

### Verdict: narrowed
"Anisotropic spreader + PCM speeds PCM activation" is shown, in power modules. "Anisotropic or diamond spreaders mitigate hotspots" is well covered. The remaining gap is GPU/HBM hotspots under AI-burst transients with PCM. It is real but incremental, and it needs a 3D package floorplan to be convincing to ECTC/TCPMT reviewers.

### Exact claim (if pursued, scoped down)
In a 2D cross-section of die / spreader / PCM / cold plate, an in-plane-conductive spreader (pyrolytic graphite) between a local hotspot and the PCM layer raises the fraction of PCM that melts during a burst and lowers the peak hotspot temperature more than equal-thickness copper. The gain disappears above a burst length that scales with the lateral diffusion time.

### Figure
Peak hotspot ΔT vs burst length for {Cu, pyrolytic graphite, no spreader} × {PCM, no PCM}. An inset shows the melted-PCM fraction.

### Closest prior work
Cheng et al. 2023 and 2026; Mukhopadhyay et al. 2025; Son et al. 2023.

### Feasibility: partly
- An orthotropic k (kx ≠ ky) is a small solver change.
- In-plane / through-plane conductivity of pyrolytic graphite and CVD diamond is widely published, but I did not retrieve a specific source this round. Pick one review or datasheet and cite it.
- **Weaknesses:**
  - 2D cannot represent HBM stacks around a GPU die, or the 3D spreading from a small hotspot. Reviewers in packaging venues will expect 3D.
  - Interface resistances between graphite and copper dominate and are poorly known.
- **Recommendation:** keep M2 as one optional section ("spreader under the PCM") inside the N1 paper, not as a separate study.

---

## 5. M3: TIM degradation under fast AI power swings

### What exists
- **Pump-out mechanism and its dependence on the load profile.** Wang D. et al. 2024 (IPEMC-ECCE Asia) find three factors: the frequency of ΔTj, its amplitude and the mean Tj. Frequency correlates **negatively** with pump-out; amplitude and mean Tj correlate positively. Shown with FE and power cycling at A = 15/25/35 °C [FULLTEXT]. This contradicts the premise that faster swings are automatically worse. Faster swings are often smaller in amplitude and strain, though the number of cycles is much higher.
- **HPC-relevant TIM1 reliability under active power cycling.** Sternberg et al. 2025 (THERMINIC): a lidded thermal test vehicle under active power cycling with in-situ Rth monitoring. Degradation is local (corners vs centre depending on the material) and governed by warpage and assembly. Accelerated pump-out tests agree [FULLTEXT].
- **Accelerated pump-out tests (mechanical cycling instead of thermal):**
  - Wunderle et al. 2019 (EuroSimE) [ABSTRACT].
  - Gonzalez et al. 2024 (ITherm) [ABSTRACT]: about 2 h per sample, about 100× faster than standard CPU/GPU stress tests, by isolating mechanical deformation from thermal stress.
  - More: ITherm 2023/2024, THERMINIC 2017/2022 [META, from result lists]. A Purdue ASME HT 2025 paper reports degradation within hours [unverified web snippet].
- **Liquid-metal TIMs.** Fan et al. 2024 (ECTC): Ga oxidation changes rheology and degrades properties; organic-additive LM TIMs were developed [ABSTRACT]. Also SEMI-THERM 2025 on InGa TIM1 for AI server processors (extended abstract, no DOI) [ABSTRACT], and ECTC 2025/2026 LM TIM reliability in large 2.5D and fan-out packages [META].
- **The AI-swing angle** appears only in vendor marketing (web search), not in peer-reviewed work found here.

### Verdict: narrowed, premise contested, and not credible simulation-only
The experimental literature on pump-out vs cycling profile already exists. Wang 2024 shows that frequency, amplitude and mean temperature all matter, with frequency acting opposite to the naive expectation.

### What a credible study would need
- A thermo-mechanical warpage model of die / lid / substrate (3D FE, CTE mismatch).
- A rheology (Bingham / thixotropic) model of the grease.
- A calibrated degradation law: Rth increase per cycle vs amplitude, mean and frequency.

None of these calibration data are open, and none can be obtained without hardware. A 2D thermal solver alone cannot make a defensible degradation claim.

### What *is* feasible: a stress-proxy metric
From each GPU trace, with and without PCM, compute the Tj time series. Then apply rainflow counting of ΔTj cycles, an amplitude–mean histogram, and a damage proxy Σ n_i·ΔT_i^m with a literature exponent m, reported as relative only. This states "PCM changes the thermal-cycling spectrum seen by the TIM", not "PCM extends TIM life". It fits N1 as an extra metric and should cite Wang 2024 for why frequency must be tracked as well as amplitude. Kim 2025 already links PCM design to device lifetime [ABSTRACT, round 1], so frame this as a TIM-cycling spectrum, not a lifetime model.

---

## 6. Does combining M1 (and/or M2) with N1 give one coherent paper?

**Yes, for N1 + M1. M2 can be an optional subsection. Drop M3 except as a stress-proxy metric.**

### Combined framing
Working title: "Which phase-change material, at which melting point, and does it beat copper? A design-window map for cold-plate-cooled GPUs under bursty AI workloads"

1. **Window (M1):** derive the allowed Tm band from coolant inlet temperature, resistances and idle/peak power. Show it narrowing with warm-water cooling. Filter candidate classes into it.
2. **Usefulness map (N1):** for the in-window best of each class (metallic alloy, filler-enhanced paraffin or solid-solid PCM), map ΔT_peak vs an equal-volume / equal-mass copper block over burst length × duty cycle × h_eff. Report where each class wins.
3. **Traces:** overlay measured GPU traces (shape only, scaled) and report the TIM-cycling spectrum (rainflow) with and without PCM.
4. Optional: a spreader-under-PCM variant (M2) for a hotspot cross-section.

**Why it hangs together:** every part uses the same solver, the same metrics and the same baseline (copper). M1 decides which materials enter. N1 decides whether and when they help. The traces tie both to real workloads. Total new work beyond N1: a property table, the window analysis and about 3× more solver runs. That fits in 10 weeks if the solver is done by week 3.

### Closest prior work for the combined paper
Singh 2021 TCPMT; Kim et al. 2025; Oelkers et al. 2026; Maiorine et al. 2025; Tripathi & Marconnet 2023.

### Main reviewer risks specific to M1
- Supercooling / hysteresis of metallic and sugar-alcohol PCMs. Model it as a lower refreeze temperature and run a sensitivity case.
- Ga compatibility and leakage. State containment as out of scope and cite McAfee 2020.
- Interface resistance between the PCM layer and the die/cold plate. Sweep it as a parameter; Nowottnick 2025 identifies it as the open issue.

---

## 7. Evidence matrix (round-2 papers)

| # | Authors, year | Venue | DOI | What it did | Load | Model | Tag |
|---|---|---|---|---|---|---|---|
| 1 | Maiorine, McAfee, Patel, Wilson, Fish 2025 | ITherm | 10.1109/ITherm55376.2025.11235798 | Full property set for 9 metallic PCMs; power FoM; Indalloy 1 recommended | — (characterisation, cycling) | EXP | FULLTEXT |
| 2 | Maroliya, Saha 2025 | ITherm | 10.1109/ITherm55376.2025.11235800 | Cascaded solid-solid PCM (X30/X40) honeycomb for HPC; optimal 3:1 ratio | Constant heating to safe limit | Enthalpy-porosity | FULLTEXT |
| 3 | Bhatasana, Marconnet 2024 | SEMI-THERM (extended abstract) | none found (IEEE doc 10534920) | Die-level vs component-level PCM | Device operation profiles | — | ABSTRACT |
| 4 | Nowottnick, Novikov, Seehase, Lorenz 2025 | THERMINIC | 10.1109/THERMINIC65879.2025.11216942 | Organic vs metallic PCM embedded in PCBs; interface resistance open | Local short peaks | EXP feasibility | FULLTEXT |
| 5 | Wang J., Fish, Berman, McCann 2020 | ITherm | 10.1109/ITherm45881.2020.9190299 | Two-temperature model of PureTemp29–Ga time-scale-matched composites | Transient | Reduced model | ABSTRACT |
| 6 | McAfee, Fish, Baker, Gess et al. 2020 | ITherm | 10.1109/ITherm45881.2020.9190557 | Liquid Ga compatibility with packaging metals | — | EXP | META |
| 7 | Shamberger 2015 | J. Heat Transfer | 10.1115/1.4031252 | Cooling-capacity FoM for PCMs | — | AN | META |
| 8 | Tripathi, Marconnet 2023 | ITherm | 10.1109/ITherm55368.2023.10177527 | Timescale FoM with geometry | SP | Numerical | FULLTEXT |
| 9 | Kim S., Kim H., King, Miljkovic 2025 | Appl. Therm. Eng. 267 | 10.1016/j.applthermaleng.2025.125736 | Geometry + Tm + air/liquid cooling, lifetime | PER | ROM + GP opt. | ABSTRACT |
| 10 | (authors not retrieved) 2021 | IJHMT | 10.1016/j.ijheatmasstransfer.2021.121731 | Solid-solid vs solid-liquid PCM temperature levelling of chips | — | — | META |
| 11 | (review) 2022 | Metals 12 | 10.3390/met12060945 | Low-melting metals/alloys (Tm < 420 °C) as PCMs | — | Review | META |
| 12 | (authors not retrieved) 2024 | Adv. Sci. | 10.1002/advs.202310185 | Mitigated supercooling of porous Ga-based PCM for electronics | — | EXP | META |
| 13 | (authors not retrieved) 2013 | J. Heat Transfer | 10.1115/1.4023392 | Ga PCM for smartphones | — | — | META |
| 14 | (authors not retrieved) 2023 | Mater. Today Energy | 10.1016/j.mtener.2023.101472 | Processing effects on pentaglycerine solid-solid PCM | — | EXP | META |
| 15 | (authors not retrieved) 2018 | Eng. Sci. Technol. Int. J. | 10.1016/j.jestch.2018.07.010 | NPG/CuO solid-solid PCM in a TES heat exchanger | — | EXP | META |
| 16 | (authors not retrieved) 2024 / 2025 | Appl. Therm. Eng. | 10.1016/j.applthermaleng.2024.123183; 10.1016/j.applthermaleng.2025.125846 | Solid-solid PCM composite plate-fin / heat-pipe heat sinks for electronics | — | Num. / EXP | META |
| 17 | Cheng, Zhang, Wei, Feng, Ran 2023 | ECCE | 10.1109/ECCE53617.2023.10362882 | PCM + thermal anisotropic graphite in a power module | Pulsed | FEA + EXP | FULLTEXT |
| 18 | Cheng, Liu, Yao, Feng, Ran 2026 | IEEE JESTPE | 10.1109/JESTPE.2026.3710759 | TAG–Cu + PCM, SiC half bridge; faster PCM activation | Overcurrent 10 s, 3 p.u. | EXP | ABSTRACT |
| 19 | Mukhopadhyay et al. 2025 | ITherm | 10.1109/ITherm55376.2025.11235756 | Graphene-on-Cu spreader under a cold plate, hotspot | Steady | EXP + AN | FULLTEXT |
| 20 | Son et al. 2023 | EDAPS | 10.1109/EDAPS58880.2023.10468315 | HBM–GPU module thermal coupling vs HBM power | Steady | 3D CFD | FULLTEXT |
| 21 | (authors not retrieved) 2025 | ACM (HBM thermal vulnerability) | 10.1145/3767110.3767140 | Thermal vulnerability of 3D-stacked HBM | — | — | META |
| 22 | Wang D., Li X., Wang H., Li H. 2024 | IPEMC-ECCE Asia | 10.1109/IPEMC-ECCEAsia60879.2024.10567509 | Pump-out vs ΔTj frequency, amplitude, mean Tj | Power cycling, A = 15–35 °C | FE + EXP | FULLTEXT |
| 23 | Sternberg, May, Wargulski, Pareek, Wunderle, Abo Ras 2025 | THERMINIC | 10.1109/THERMINIC65879.2025.11216935 | TIM1 in a lidded HPC TTV under active power cycling; local degradation | Active power cycling | EXP | FULLTEXT |
| 24 | Wunderle, May, Heilmann et al. 2019 | EuroSimE | 10.1109/EuroSimE.2019.8724540 | Accelerated grease pump-out test (combined sim + exp) | Mechanical cycling | FE + EXP | ABSTRACT |
| 25 | Gonzalez, Li, Bhagwagar, Ewers 2024 | ITherm | 10.1109/ITherm55375.2024.10709469 | Accelerated pump-out test, about 100× faster than CPU/GPU stress tests | Mechanical cycling | EXP | ABSTRACT |
| 26 | Fan, Wells, Beam 2024 | ECTC | 10.1109/ECTC51529.2024.00282 | Liquid-metal TIM performance and reliability; Ga oxidation | — | EXP | ABSTRACT |
| 27 | Jensen, Jarrett, McDonough, Saums 2025 | SEMI-THERM (extended abstract) | none found (IEEE doc 10970713) | InGa liquid / hybrid metal TIM1 for AI server processors | — | — | ABSTRACT |
| 28 | Oelkers et al. 2026 | IJHMT 261 | 10.1016/j.ijheatmasstransfer.2026.128493 | h_eff sets when a PCC beats Cu (round 1) | SP pulses | EXP | ABSTRACT |
| 29 | Singh, Rangarajan, Choobineh, Sammakia 2021 | IEEE TCPMT | 10.1109/TCPMT.2021.3108054 | Closest N1 prior (round 1) | PER | 2D | FULLTEXT |
| 30 | Choukse et al. 2025 | arXiv | 10.48550/arXiv.2508.14318 | AI-training power swings (round 1) | TR | Analysis | ABSTRACT |

"Authors not retrieved" rows come from OpenAlex/Crossref title lists, where I did not open the author field after the API limits hit. Fill them in before citing.

Non-peer-reviewed sources seen, used only as context and not as evidence: Henkel marketing articles on AI TIM cycling, a Purdue HT-2025 PDF snippet, and a TechBriefs contest entry on a GPU phase-change buffer (round 1).

---

## 8. Reference list

1. Maiorine, K. T.; McAfee, R. C.; Patel, H. M.; Wilson, A. A.; Fish, M. C. (2025). Thermal characterization of select metallic phase change materials for transient load thermal management. ITherm 2025. https://doi.org/10.1109/ITherm55376.2025.11235798 [FULLTEXT]
2. Maroliya, M.; Saha, S. K. (2025). Enhanced thermal management in high-performance computing: a novel cascaded solid-solid PCM honeycomb heat sink design. ITherm 2025. https://doi.org/10.1109/ITherm55376.2025.11235800 [FULLTEXT]
3. Bhatasana, M.; Marconnet, A. (2024). Benefits and challenges of PCM-based thermal management at the die and component level. SEMI-THERM 2024 (extended abstract). IEEE Xplore document 10534920, https://ieeexplore.ieee.org/document/10534920 (no DOI found) [ABSTRACT]
4. Nowottnick, M.; Novikov, A.; Seehase, D.; Lorenz, L. (2025). Development and integration of phase change materials to limit operating temperatures. THERMINIC 2025. https://doi.org/10.1109/THERMINIC65879.2025.11216942 [FULLTEXT]
5. Wang, J.; Fish, M.; Berman, M.; McCann, M. (2020). Towards time-scale matched composites: system-level modeling of organic and metallic PCM composites using a two-temperature model. ITherm 2020. https://doi.org/10.1109/ITherm45881.2020.9190299 [ABSTRACT]
6. McAfee, R. C.; Fish, M.; et al. (2020). Compatibility analysis of liquid gallium and common packaging metals for application in electronic component thermal management. ITherm 2020. https://doi.org/10.1109/ITherm45881.2020.9190557 [META]
7. Shamberger, P. J. (2015). Cooling capacity figure of merit for phase change materials. J. Heat Transfer. https://doi.org/10.1115/1.4031252 [META; authorship taken from Singh 2021 ref. 10, FULLTEXT]
8. Tripathi, P. M.; Marconnet, A. (2023). A new thermal management figure of merit for PCM selection considering geometry. ITherm 2023. https://doi.org/10.1109/ITherm55368.2023.10177527 [FULLTEXT]
9. Kim, S.; Kim, H.; King, W. P.; Miljkovic, N. (2025). Optimal phase change material integration strategies for maximizing electronic device reliability. Appl. Therm. Eng. 267, 125736. https://doi.org/10.1016/j.applthermaleng.2025.125736 [ABSTRACT]
10. Temperature leveling of electronic chips by solid-solid PCMs compared to solid-liquid PCMs (2021). Int. J. Heat Mass Transf. https://doi.org/10.1016/j.ijheatmasstransfer.2021.121731 [META]
11. Use of low melting point metals and alloys (Tm < 420 °C) as phase change materials: a review (2022). Metals 12. https://doi.org/10.3390/met12060945 [META]
12. Sustainable thermal regulation of electronics via mitigated supercooling of porous gallium-based PCMs (2024). Adv. Sci. https://doi.org/10.1002/advs.202310185 [META]
13. Keeping smartphones cool with gallium phase change material (2013). J. Heat Transfer. https://doi.org/10.1115/1.4023392 [META]
14. Effect of processing on thermal properties of pentaglycerine-based solid-solid PCMs (2023). Mater. Today Energy. https://doi.org/10.1016/j.mtener.2023.101472 [META]
15. Experimental study on heat transfer performance of neopentyl glycol/CuO composite solid-solid PCM in a TES-based heat sink (2018). Eng. Sci. Technol. Int. J. https://doi.org/10.1016/j.jestch.2018.07.010 [META]
16. Numerical investigation and optimisation of solid–solid PCM composite-based plate-fin heat sink (2024). Appl. Therm. Eng. https://doi.org/10.1016/j.applthermaleng.2024.123183 [META]
17. Solid-solid PCM composite-based heat sink with tandem coupled heat pipe for cooling of electronics (2025). Appl. Therm. Eng. https://doi.org/10.1016/j.applthermaleng.2025.125846 [META]
18. Cheng, J.; Zhang, X.; Wei, J.; Feng, H.; Ran, L. (2023). Integrated design for enhanced power module thermal tolerance utilizing PCM and thermal anisotropic graphite. ECCE 2023. https://doi.org/10.1109/ECCE53617.2023.10362882 [FULLTEXT]
19. Cheng, J.; Liu, S.; Yao, L.; Feng, H.; Ran, L. (2026). Thermal management of power modules with heat flow spreading and phase change material. IEEE J. Emerg. Sel. Top. Power Electron. https://doi.org/10.1109/JESTPE.2026.3710759 [ABSTRACT]
20. Mukhopadhyay, A.; Pal, A.; Nemade, R. Y.; Kim, S.; Berry, V.; Megaridis, C. M. (2025). Graphene-enhanced heat spreaders for hotspot remediation in direct liquid cooling of electronics. ITherm 2025. https://doi.org/10.1109/ITherm55376.2025.11235756 [FULLTEXT]
21. Son, K.; Park, J.; Kim, S.; Sim, B.; Kim, K.; Choi, S.; et al. (2023). Thermal analysis of HBM–GPU module considering power consumption. EDAPS 2023. https://doi.org/10.1109/EDAPS58880.2023.10468315 [FULLTEXT]
22. On the thermal vulnerability of 3D-stacked high-bandwidth memory architectures (2025). ACM. https://doi.org/10.1145/3767110.3767140 [META]
23. Wang, D.; Li, X.; Wang, H.; Li, H. (2024). Influence of power module junction temperature behavior on pump-out effects of thermal interface material. IPEMC-ECCE Asia 2024. https://doi.org/10.1109/IPEMC-ECCEAsia60879.2024.10567509 [FULLTEXT]
24. Sternberg, M.; May, D.; Wargulski, D. R.; Pareek, K. A.; Wunderle, B.; Abo Ras, M. (2025). Thermal-resistance-based reliability of TIM1 materials in a lidded thermal test vehicle under active thermal load-cycling. THERMINIC 2025. https://doi.org/10.1109/THERMINIC65879.2025.11216935 [FULLTEXT]
25. Wunderle, B.; May, D.; Heilmann, J.; Arnold, J.; Hirscheider, J.; Li, Y.; et al. (2019). Accelerated pump out testing for thermal greases. EuroSimE 2019. https://doi.org/10.1109/EuroSimE.2019.8724540 [ABSTRACT]
26. Gonzalez, E.; Li, P.; Bhagwagar, D.; Ewers, T. (2024). Accelerated test for thermal grease pump-out. ITherm 2024. https://doi.org/10.1109/ITherm55375.2024.10709469 [ABSTRACT]
27. Fan, G.; Wells, J.; Beam, M. (2024). Thermal performance and reliability of liquid metal alloys as TIMs for computing electronics devices. ECTC 2024. https://doi.org/10.1109/ECTC51529.2024.00282 [ABSTRACT]
28. Jensen, T.; Jarrett, B.; McDonough, R.; Saums, D. (2025). Developments with indium-gallium TIMs for TIM1 bare-die server processors. SEMI-THERM 2025 (extended abstract). IEEE Xplore document 10970713, https://ieeexplore.ieee.org/document/10970713 (no DOI found) [ABSTRACT]
29. Oelkers, L. H.; et al. (2026). Heat transfer coefficient effect on thermal impedance of phase change composites. Int. J. Heat Mass Transf. 261, 128493. https://doi.org/10.1016/j.ijheatmasstransfer.2026.128493 [ABSTRACT]
30. Singh, A.; Rangarajan, S.; Choobineh, L.; Sammakia, B. (2021). IEEE TCPMT 11(11), 1783–1791. https://doi.org/10.1109/TCPMT.2021.3108054 [FULLTEXT]
31. Choukse, E.; et al. (2025). Power stabilization for AI training datacenters. arXiv:2508.14318. https://doi.org/10.48550/arXiv.2508.14318 [ABSTRACT]
32. Boteler, L.; Fish, M.; Berman, M.; Wang, J. (2019). Understanding trade-offs of PCMs for transient thermal mitigation. ITherm 2019. https://doi.org/10.1109/ITHERM.2019.8757253 [FULLTEXT, partial; round 1]
