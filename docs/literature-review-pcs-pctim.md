# Phase-change slurry coolants (P1) and phase-change TIMs (P2): stress test

Date: 2026-12-17. This is round 3, after `literature-review-ieee.md` (N1) and `literature-review-materials.md` (M1–M3). It uses the same method and evidence tags.
- [FULLTEXT]: I read the relevant section in the IEEE Xplore HTML full text.
- [ABSTRACT]: the claim is in the abstract I retrieved.
- [META]: the record exists and its DOI resolves, but I did not check the content.

**Context from the coordinator (early runs, placeholder properties; final datasheet results are in README).** With placeholder properties, a PCM layer placed in series loses to equal-volume copper by 5–60 K at cold-plate h (5×10⁴ W/m²K). It wins by a few K only at weak cooling (h ≈ 3×10³). So the question here is where latent storage can go without adding series resistance.

---

## 1. Method and access

- **IEEE Xplore**, built-in browser (tab `tab-1`). The original `seed` tab was gone, and the first navigation attempt on it was refused. Seven queries:
  - (slurry OR microencapsulated OR emulsion) AND "phase change" AND (microchannel OR "cold plate" OR "heat sink");
  - "phase change slurry" / "PCM slurry" / "encapsulated phase change" / "phase change emulsion";
  - "phase change" AND "thermal interface material" AND (resistance OR reliability OR cycling);
  - "thermal interface" AND "phase change" AND (model OR transient OR "bond line");
  - (TES OR "phase change") AND (data center OR rack OR server) AND (liquid cooling OR cold plate OR coolant);
  - plus the round-2 pump-out and TIM queries, reused.
- Full text read for 8 papers. Abstracts only for 5 (no HTML full text).
- **OpenAlex and Semantic Scholar**: still HTTP 429 (daily budget). **Crossref search**: HTTP 429 on all 10 queries this round, so no new non-IEEE abstracts. Instead I reused the OpenAlex records cached from rounds 1–2, which contain 25 slurry, emulsion, NEPCM and phase-change-TIM records with abstracts.
- **Web search**: 3 queries (transient MPCS microchannel; unsteady / periodic MPCS minichannel; PTM7950 before/after melt). These were used only to locate sources. Vendor and enthusiast pages are context, not evidence.
- **DOI checks**: all DOIs were checked through doi.org (HTTP 302). Records without a DOI on the IEEE page are cited by document number.
- **Main limit**: Elsevier and ASME journals hold most of the slurry literature, and I could not search them this round. "Not found" for transient MPCS studies is therefore moderately confident, not strong.

---

## 2. Verdicts at a glance

| | Verdict | Feasible? | Recommendation |
|---|---|---|---|
| **P1** Phase-change slurry / emulsion coolant in GPU cold plates under bursts | **Survives** (steady-state MPCS is covered; transient/bursty MPCS not found) | **Yes**, with a 1D coolant-advection model and apparent-cp properties | **Adopt as the new core architecture comparison.** It answers the series-penalty problem directly. |
| **P2** Phase-change TIMs (PTM7950-class, metallic, hybrid) | **Narrowed; low payoff** | **No** for a degradation or state-resistance claim (no open calibration data). Trivial as a sensitivity parameter. | Use it as a parameter only: R_TIM before and after activation. The latent heat in a TIM bond line is negligible for buffering (estimate in §4). |

---

## 3. P1: phase-change slurry coolants under bursty loads

### What exists
- **Steady-state MPCS/NEPCS in micro- and minichannels is a mature topic.**
  - Chai et al. 2018 (Appl. Therm. Eng.): review of N/MPCS heat transfer and hydrodynamics in mini- and microchannels [META].
  - Rajabifar et al. 2016 (ASME J. Heat Transfer): 3D conjugate model of an NEPCM-cooled micro pin-fin heat sink. Varies volume fraction, inlet velocity and wall temperature; reports Nu and Euler-number trends [ABSTRACT].
  - Deng et al. 2017 (Procedia Eng.): analytical fin and porous-media models of an MPCM-slurry microchannel at **constant heat flux** for chip cooling [ABSTRACT].
  - Ho et al. 2025 (Case Stud. Therm. Eng.): water vs phase-change nano-emulsion in stacked mini/microchannels, varying flow ratio, total flow and heat flux [ABSTRACT].
  - Li et al. 2025 (IJHMT): machine-learning prediction for an MPCM slurry in a gradient metal-foam heat sink [META].
  - Cabaleiro et al. 2025 (Appl. Therm. Eng.): methyl-myristate nanoemulsions in EG–water for laminar flow, with DSC-measured melting near 9–10 °C [ABSTRACT]. Note the low temperature range.
  - Liu, Niu, Wu 2021 (Materials): review of PCM emulsion stability; instability and supercooling are the two main barriers [ABSTRACT].
- **Latest IEEE work (2026) is still steady state.** Dave, Manepalli, Mittakolu, Pullins, Barako, Graham 2026 (IEEE TCPMT):
  - In straight microchannels at low Re, weak transverse mixing limits particle melting and latent-heat use.
  - Herringbone ribs fix this. They give regression correlations for Nu and friction factor (NSGA-II optimisation).
  - Best case: h ≈ 7.3×10⁴ W/m²K at 37.9 kPa, about 3.8× straight-channel MEPCM and about 1.6× herringbone with water [ABSTRACT].
  - This is the closest IEEE prior work, and it supplies usable Nu and f correlations.
- **ePCM coolants for power electronics are in progress, with no water comparison published yet.**
  - Ghufran & Huitink 2023 (ITherm): synthesised SiO₂ and TiO₂ nano-encapsulated paraffin; latent heat 115 and 73.5 J/g, sizes about 265 and 239 nm [FULLTEXT].
  - Ghufran & Huitink 2024 (ITherm): built and verified a test rig (Nu within 9.5% of theory). Comparing ePCM fluids with DI water is listed as **future work** [FULLTEXT].
  - Older or related: an ITherm 2012 experiment with PCM slurry through a porous channel; a 2019 theoretical evaluation of PCM emulsions with figures of merit; 2022 MPCS in wavy microchannels [META, IEEE result lists]; a DTIC report and patent US 8,109,324 on MEPCM microchannel sinks (steady, about 100 W/cm² claimed) [web; not peer-reviewed evidence]. Ga-in-glycerol PCM emulsions (Mater. Adv. 2025) are a high-k metallic variant [ABSTRACT].
- **Transient, pulsed or bursty MPCS cold plates: none found.** Not in IEEE (the slurry queries returned 4 and 15 records, all steady or synthesis), not in the cached OpenAlex sets, and not in two web searches. The web results explicitly turned up only constant-heat-flux studies.
- **GPU / AI / data-center loops with slurry: none found.** Data-center thermal storage is facility-level:
  - Zheng, Ma, Wang 2015 (IEEE TC), TE-Shave: chilled-water/ice tanks for power shaving, driven by real workload traces [ABSTRACT].
  - Skach et al. 2015/2018: wax in servers (round 1).
  - ISCA warm-water datacenter papers 2019/2020 [META].
- **Equal-pumping-power comparison under bursts: none found.** Dave 2026 reports pressure drop alongside h, at steady state. One web snippet notes a 44% higher ΔP for 5 wt% MPCS in a wavy minichannel vs water, which is unverified.

### Models used in the literature (for the solver choice)
- **Homogeneous apparent-cp (effective heat capacity) model**: the slurry is a single fluid whose cp(T) carries the latent heat over the melting range. This is the most common approach for channels (DTIC report and HEFAT 2014 paper per the web summary; Deng 2017 analytical) [ABSTRACT/web].
- **3D conjugate finite-volume models with mixture properties**: Rajabifar 2016 [ABSTRACT]; Dave 2026 (numerical; appears to resolve particle melting) [ABSTRACT].
- **Two-phase / particle-melting-lag models**: needed when latent use is incomplete. Dave 2026's main point is that straight channels under-use the latent heat [ABSTRACT].
- **Open property correlations.** The standard ingredients in MPCS papers are:
  - mass-weighted ρ and cp, with latent heat spread over the melting range as a cp(T) bump;
  - Maxwell-type effective k;
  - Einstein / Vand / Thomas-type relative viscosity vs volume fraction.

  I did not retrieve a source for the viscosity correlations this round; take them from the Chai 2018 review or a specific MPCS paper. Dave 2026 provides Nu and f correlations for herringbone channels [ABSTRACT]. Commercial MPCM latent heats (about 100–200 J/g of capsule) appear in Ghufran 2023 (115 J/g, SiO₂ shell) [FULLTEXT].

### Verdict: survives
The specific gap is: phase-change slurry as a GPU cold-plate coolant under repeated bursts, compared with water at **equal pumping power**, and with the slurry melting range tuned so that latent heat engages only during bursts.

### Why it fits the physics (worth checking in the existing model first)
- At a cold plate, the die-to-inlet temperature rise has three parts: conduction through die/TIM/lid, convection, and the coolant's caloric rise ΔT_f ≈ P/(ṁ c_p). Slurry attacks only the last two.
  - Caloric rise: apparent cp is several times higher inside the melting band.
  - Convection: only if the Nu enhancement survives (it often does not in straight channels).
- Rough scale: 700 W into water at 1 L/min gives ΔT_f ≈ 10 K. That is large enough to matter; at high flow it shrinks.
- **Suggested first check (one day):** in the current model, compute what share of the peak die temperature rise is fluid caloric rise plus convection, across flow rates. If it is a few K, P1 cannot help much. If it is 10+ K at realistic pumping power, P1 is worth the 10 weeks.

### Exact claim
For a cold plate under bursty GPU power (300–700 W, burst lengths of seconds to minutes), an MPCS or emulsion coolant whose melting band sits between the idle and burst outlet temperatures lowers the peak die temperature compared with water **at equal pumping power**. It also adds no series conduction resistance, unlike a PCM layer. The benefit is bounded by:
- (i) latent utilisation in the channel (mixing-limited, per Dave 2026);
- (ii) viscosity-driven loss of flow rate at fixed pumping power;
- (iii) the share of fluid caloric rise and convection in the total temperature rise.

### Proving figures
1. **Peak die temperature vs pumping power** under a fixed burst train, for water, slurry at 5/10/20 wt% (with a latent-utilisation factor η = 0.3/0.6/1.0), and the in-series PCM layer from the current results. One panel per burst length.
2. **Benefit map**: ΔT_peak (slurry − water at equal pumping power) over burst length × duty cycle, with a ΔT = 0 contour. This reuses the N1 map format.
3. **Melting-band window**: idle and burst outlet temperatures vs coolant inlet temperature, with candidate MPCM melting ranges overlaid. This reuses the M1 window logic.

### Closest prior work to distinguish from
Dave et al. 2026 TCPMT (steady, herringbone, correlations); Ghufran & Huitink 2024 ITherm (rig; water comparison pending); Rajabifar et al. 2016 (steady 3D NEPCM); Ho et al. 2025 (steady nano-emulsion, stacked channels); Chai et al. 2018 review.

### Feasibility: yes
- **Model**: 1D advection–energy equation along the channel, ρc_p,app(T)·u·∂T/∂x + ρc_p,app(T)·∂T/∂t = q′(x,t)/A. Couple it to the existing 2D solid conduction through h(x) from a Nu correlation, with explicit or semi-implicit time stepping. Pumping power = ΔP·V̇, with ΔP from f-correlations and slurry viscosity. Estimated effort: about 1–1.5 weeks for one student.
- **Data**:
  - water properties;
  - MPCM capsule latent heat and melting range (DSC values in Ghufran 2023, Cabaleiro 2025; vendor MPCM datasheets, labelled as such);
  - a viscosity correlation vs volume fraction (standard; cite a specific source);
  - Nu and f (Dave 2026 for herringbone; laminar water correlations for straight channels).
- **Risks and reviewer attacks, with defences**:
  - *Homogeneous model overstates latent use.* Sweep η and show where conclusions hold (Dave 2026 supports the need).
  - *Slurry stability, capsule breakage, supercooling.* State them as limitations; cite Liu 2021.
  - *Refreezing in the loop.* Assume the CDU heat exchanger returns the slurry below its solidus; check the residence time.
  - *No experiment.* Validate the 1D channel model against a published steady MPCS case (Nu vs Re) and against water correlations.

### How P1 combines with N1 + M1
The paper becomes **"Where should the latent heat go?"**:
- (a) PCM layer in series under the lid: the current result, which loses at cold-plate h. This is a useful negative result and keeps the Singh 2021 reproduction and N1 map.
- (b) Latent heat in the coolant (P1).
- (c) Plain water at higher flow, as the honest baseline at equal pumping power.

M1's melting-point window carries over directly: for the layer, Tm sits between the idle and burst die-side temperatures; for the slurry, the melting band sits between the idle and burst outlet temperatures. The GPU traces and rainflow ΔTj metric from round 2 still apply. **P1 replaces "PCM layer in series" as the headline candidate and keeps it as the comparison.**

Working title: "Where Should the Latent Heat Go? Series PCM Layers vs Phase-Change Slurry Coolants for GPU Cold Plates Under Bursty AI Workloads"

---

## 4. P2: phase-change thermal interface materials

### What exists
- **A compact model of PCM as a TIM exists.** Shaikh, Chang, Tang 2018 (EDAPS, Intel authors): an apparent-heat-capacity compact model in Icepak for PCM used as TIM in bare-die mobile packages under burst power. Validated against experiment and against detailed CFD; sensitivity study over commercial PCMs [ABSTRACT]. It models latent capacity, not state-dependent contact resistance.
- **Pre-conditioning changes BLT, pressure and resistance.** Rodriguez Chacon 2024 (ITherm, PC cooling): pressure mapping at high temperature during PC-TIM activation. Initial vs final thickness and heatsink load set the achieved resistance. Multiple sequential pre-conditionings appear to lower resistance further (limited data) [FULLTEXT].
- **Reliability: PC-TIM vs grease.** Yang J. et al. 2021 (ECTC): PC-TIM was better in thermal cycling, grease was more stable in power cycling, degradation was local to hot spots, and PC-TIM was better under uniform loading [FULLTEXT].
- **Server TIM2.** Shia & Yang 2020 (ITherm): PCM TIM2 for 300+ W server CPUs (k about 2–7 W/mK). Tester data (impedance vs BLT and pressure) do not represent real warped surfaces [ABSTRACT].
- **New materials.** Lv et al. 2026 (Adv. Funct. Mater.): a PC-TIM for AI electronics at 0.03 °C·cm²/W with leakage below 0.3 wt% [ABSTRACT]. Yuan et al. 2026 (Appl. Therm. Eng.): dual-function PC-TIM with storage [META]. Metallic / liquid-metal TIM reliability: Fan et al. 2024 ECTC and IMAPS 2024 (power cycling, thermal cycling, ageing) [ABSTRACT]; see round 2.
- **Pump-out and power-cycling profile** (round 2): pump-out falls with ΔTj frequency and rises with amplitude and mean Tj (Wang D. 2024) [FULLTEXT]. Location-dependent TIM1 degradation in an HPC test vehicle (Sternberg 2025) [FULLTEXT].
- **PTM7950 specifically**: vendor datasheet values and one enthusiast test-lab article measuring burn-in. The blog reports that resistance drops during burn-in and that only a partial phase change occurs (web; not peer-reviewed). No peer-reviewed resistance-vs-temperature-and-history data found.

### Verdict: narrowed; low payoff for this project
- A state-dependent compact model of PC-TIM resistance (unactivated → activated; molten during a burst vs re-solidified at idle) used in system simulation under bursty loads was **not found**. So it is technically open.
- But the data to calibrate it are not open. Only vendor numbers and a blog exist. Shia 2020 shows tester data do not transfer to real interfaces.
- **The thermal payoff is small.** Rough estimate: a 50 µm bond line holds about 5×10⁻⁹ m³ per cm². At a volumetric latent heat of order 10⁸ J/m³ that is about 0.5–1 J/cm². At about 90 W/cm² (700 W over about 8 cm²) it buffers for roughly 10 ms. That is irrelevant for bursts of seconds to minutes.
- The resistance change after first activation is a one-time assembly effect. Rodriguez Chacon 2024 treats it as pre-conditioning. It is not a cycle-by-cycle effect, as far as the retrieved papers show.

### If pursued anyway (scoped)
- **Claim:** across the plausible range of PC-TIM resistance (activated vs unactivated, from vendor and literature values), the choice of TIM state shifts peak die temperature by X K. That is compared with Y K from slurry or a PCM layer.
- **Figure:** a tornado chart of peak-temperature sensitivity to R_TIM, h, coolant inlet temperature and latent-storage option.
- **Feasibility:** trivial as a parameter sweep in the existing solver. A degradation or BLT-drift claim is not feasible: no open data, and warpage FE plus rheology would be needed (as with M3).

### Combination
Include R_TIM as a swept parameter (two states) in the P1/N1 paper. Do not build a study around P2.

---

## 5. Evidence matrix (round 3)

| # | Authors, year | Venue | DOI | What it did | Load | Model | Tag |
|---|---|---|---|---|---|---|---|
| 1 | Dave, Manepalli, Mittakolu, Pullins, Barako, Graham 2026 | IEEE TCPMT | 10.1109/TCPMT.2026.3723697 | Herringbone microchannels for MEPCM slurry; Nu/f correlations; NSGA-II | Steady | Numerical | ABSTRACT |
| 2 | Ghufran, Huitink 2024 | ITherm | 10.1109/ITherm55375.2024.10709487 | Rig and method for ePCM nanofluid coolant; water comparison is future work | Steady | EXP | FULLTEXT |
| 3 | Ghufran, Huitink 2023 | ITherm | 10.1109/ITherm55368.2023.10177663 | SiO₂/TiO₂ nano-encapsulated paraffin; latent heat 115/73.5 J/g | — | Synthesis | FULLTEXT |
| 4 | Chai, Shaukat, Wang L., Wang H. S. 2018 | Appl. Therm. Eng. | 10.1016/j.applthermaleng.2018.02.068 | Review of N/MPCS in mini/microchannels | — | Review | META |
| 5 | Rajabifar, Seyf, Zhang, Khanna 2016 | ASME J. Heat Transfer | 10.1115/1.4032834 | NEPCM in micro pin-fin heat sink, 3D conjugate | Steady | 3D FV | ABSTRACT |
| 6 | Deng, Wang S., Wang J., Zhang 2017 | Procedia Eng. | 10.1016/j.proeng.2017.10.194 | Analytical MPCM-slurry microchannel models for chip cooling | Constant flux | AN | ABSTRACT |
| 7 | Ho, Liao, Chen, Rashidi 2025 | Case Stud. Therm. Eng. | 10.1016/j.csite.2025.105799 | Water vs phase-change nano-emulsion, stacked mini/microchannels | Steady | Numerical | ABSTRACT |
| 8 | Li, Yang, Gong, Cui 2025 | IJHMT | 10.1016/j.ijheatmasstransfer.2025.127610 | ML prediction for MPCM slurry in gradient metal-foam heat sink | — | ML + CFD | META |
| 9 | Cabaleiro, Morimoto, Fukuda, Hermida-Merino 2025 | Appl. Therm. Eng. | 10.1016/j.applthermaleng.2025.128493 | Methyl-myristate PCM nanoemulsions, laminar flow | Steady | EXP | ABSTRACT |
| 10 | Liu, Niu, Wu 2021 | Materials | 10.3390/ma15010121 | Review of PCM emulsion stability; supercooling | — | Review | ABSTRACT |
| 11 | Park, Kim S., Song, Kim J. 2025 | Mater. Adv. | 10.1039/d5ma00152h | Ga-in-glycerol PCM emulsions, high k and latent heat | — | EXP | ABSTRACT |
| 12 | Zheng, Ma, Wang 2015 | IEEE Trans. Comput. | 10.1109/TC.2015.2394381 | TE-Shave: data-center TES tanks for power shaving, real traces | TR | Sim | ABSTRACT |
| 13 | Shaikh, Chang, Tang 2018 | EDAPS | 10.1109/EDAPS.2018.8680873 | Apparent-cp compact model of PCM as TIM (Icepak), mobile burst power | Burst | Compact + CFD + EXP | ABSTRACT |
| 14 | Rodriguez Chacon 2024 | ITherm | 10.1109/ITherm55375.2024.10709526 | PC-TIM pre-conditioning: pressure mapping, BLT, resistance | Activation heating | EXP | FULLTEXT |
| 15 | Yang J., Lai, Pan, Xu, Mikjaniec, Cain 2021 | ECTC | 10.1109/ECTC32696.2021.00312 | PC-TIM vs grease under thermal and power cycling | Cycling | EXP | FULLTEXT |
| 16 | Shia, Yang J. 2020 | ITherm | 10.1109/ITherm45881.2020.9190178 | PCM TIM2 for server CPUs; warpage vs tester | — | AN + Num + EXP | ABSTRACT |
| 17 | Lv, Pang, Liang, Qiao et al. 2026 | Adv. Funct. Mater. | 10.1002/adfm.202600063 | PC-TIM for AI electronics, 0.03 °C·cm²/W | — | EXP | ABSTRACT |
| 18 | Yuan et al. 2026 | Appl. Therm. Eng. | 10.1016/j.applthermaleng.2026.132850 | Dual-function PC-TIM (conductivity + storage) | — | — | META |
| 19 | Fan, Kurish, Lamb, Wicher 2024 | IMAPSource | 10.4071/001c.94310 | LM pastes with metal particles; power/thermal cycling, ageing | Cycling | EXP | ABSTRACT |
| 20 | Fan, Wells, Beam 2024 | ECTC | 10.1109/ECTC51529.2024.00282 | LM TIM reliability, Ga oxidation | — | EXP | ABSTRACT (round 2) |
| 21 | Wang D. et al. 2024 | IPEMC-ECCE Asia | 10.1109/IPEMC-ECCEAsia60879.2024.10567509 | Pump-out vs ΔTj frequency, amplitude, mean | Power cycling | FE + EXP | FULLTEXT (round 2) |
| 22 | Sternberg et al. 2025 | THERMINIC | 10.1109/THERMINIC65879.2025.11216935 | Local TIM1 degradation, HPC test vehicle | Active power cycling | EXP | FULLTEXT (round 2) |
| 23 | Gonzalez et al. 2024 | ITherm | 10.1109/ITherm55375.2024.10709469 | Accelerated pump-out test | Mechanical | EXP | ABSTRACT (round 2) |
| 24 | Singh et al. 2021 | IEEE TCPMT | 10.1109/TCPMT.2021.3108054 | Reproduced by the solver (N1 baseline) | PER | 2D | FULLTEXT (round 1) |
| 25 | Oelkers et al. 2026 | IJHMT | 10.1016/j.ijheatmasstransfer.2026.128493 | h_eff sets when a PCC beats Cu; consistent with the series-penalty result | SP | EXP | ABSTRACT (round 1) |
| 26 | Kim S. et al. 2025 | Appl. Therm. Eng. | 10.1016/j.applthermaleng.2025.125736 | PCM heat sink with air vs liquid cooling, lifetime | PER | ROM | ABSTRACT (round 1) |
| 27 | Choukse et al. 2025 | arXiv | 10.48550/arXiv.2508.14318 | AI-training power swings | TR | — | ABSTRACT (round 1) |

IEEE records seen in result lists only, no DOI retrieved [META]: MPCS in wavy microchannels (2022, doc 9960617); PCM emulsions and figures of merit (2019, doc 8937651); PCM slurry through porous channel (ITherm 2012, doc 6231515); a 2026 review of AI-CFD for nano-PCM microchannel cooling (doc 11654701); encapsulated-PCM power module (IEEE TPEL 2025, doc 11106813; encapsulated PCM inside the module, not a coolant).

Non-peer-reviewed context only: DTIC MEPCM microchannel report (ADA505991); US patent 8,109,324; Kuravi HEFAT 2014 PDF; UMD herringbone MEPCM thesis; Honeywell/Solstice PTM7950 datasheet; IgorsLab PTM7950 burn-in article.

---

## 6. Recommendation

1. **Run the one-day check first.** In the current model, measure the share of peak die temperature rise that comes from coolant caloric rise plus convection, at realistic pumping power. If it is 10 K or more, adopt P1.
2. **Adopt P1** as the headline: "Where should the latent heat go?" Compare (a) the series PCM layer (current negative result plus the N1 map), (b) slurry coolant, (c) water at equal pumping power. Reuse the M1 melting-window logic for the slurry melting band.
3. **Add a 1D advection channel** with apparent cp(T), a latent-utilisation factor η, slurry viscosity, and Nu/f correlations (water, and Dave 2026 for herringbone). Validate it against water correlations and one published steady MPCS case.
4. **Use P2 only as a sensitivity parameter** (R_TIM activated vs unactivated). Drop PC-TIM degradation.
5. **Venues** are unchanged (ITherm / THERMINIC, then TCPMT). Dave 2026 (TCPMT) and Ghufran & Huitink (ITherm) show these venues publish MPCS coolant work.
