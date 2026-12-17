# Data extraction, round 4 (IEEE Xplore, 2026-12-17)

Access: IEEE Xplore pages showed "Access provided by: R V College of Engineering". HTML full text was available for all
ITherm/ICPRE/ESTC/DUE papers below. The Dave 2026 TCPMT early-access article has no HTML full text, and the in-browser PDF viewer
did not render, so it stays at abstract level. SSRN showed a bot check (not bypassed). Elsevier/ASME/AIAA items were checked by metadata only
(Crossref/OpenAlex).

Tags: [FULLTEXT] read in the paper's HTML text or table/figure images; [ABSTRACT]; [META] metadata only;
[DERIVED] my arithmetic from [FULLTEXT] numbers; [RECALL] from memory of the literature, not checked against the source in this session, so verify it before use.
All DOIs below returned HTTP 302 from doi.org unless marked otherwise.

---

## 1. Oelkers et al. skived-copper / hexadecane phase-change composite (PCC)

### Sources
| Item | DOI / ID | Access |
|---|---|---|
| Oelkers, McAfee, Wilson, Fish, Shamberger, "Measurement of Thermal Impedance in Heterogeneous Media", ITherm 2025, Dallas | 10.1109/ITherm55376.2025.11235688 (doc 11235688) | **[FULLTEXT]** (now visible; the previous failure was probably a page-load timing issue) |
| Oelkers, Kim, McAfee, Wilson, Fish, Shamberger, "Heat transfer coefficient effect on thermal impedance of phase change composites", IJHMT 2026 | 10.1016/j.ijheatmasstransfer.2026.128493; preprint 10.2139/ssrn.5365083 | [ABSTRACT] (OpenAlex). ScienceDirect not tried (blocked); SSRN showed a bot check |
| TCPMT paper "Thermal Boundary Conditions and the Limits of Cumulative Structure Functions for Phase Change Composites" | not found | Not in IEEE Xplore (author search for Oelkers/Shamberger 2022–2026 and a "structure function" + "phase change" search). Not in Crossref/OpenAlex except as the Zenodo dataset. Probably still under review |
| Lago, Gonzalez Fernandez, Barako, Shamberger, ITherm 2023 (predecessor rig) | 10.1109/itherm55368.2023.10177585 | [FULLTEXT]. Copper **foam** + hexadecane, not skived |
| Morphew ... Shamberger, "Rate of Thermal Energy Storage in Composite PCM Slabs", ITherm 2025 | 10.1109/ITherm55376.2025.11235710 | [FULLTEXT] checked. Hexadecane-EG and salt-hydrate-EG slabs in a flow loop, **not** the skived sample |
| Lago et al., "Thermal impedance in pulsed energy storage systems with PCMs", J. Appl. Phys. 139 (2026) | 10.1063/5.0304273 | [META] only. Same group, not opened |

No other 2023–2026 ITherm/TCPMT paper by Shamberger/Oelkers/McAfee/Fish/Wilson uses the skived sample (IEEE author search).

### Geometry, all from ITherm 2025 §II.A [FULLTEXT] unless tagged
| Quantity | Value |
|---|---|
| Heat sink | Copper micro-skived heat sink (MyHeatSinks Inc.), lamellar (plate) fins |
| Outer dimensions | 25.38 ± 0.01 × 25.41 ± 0.01 × 3.98 ± 0.01 mm |
| Footprint | 644.9 mm² ≈ 1 in² [DERIVED] |
| Solid base thickness | 2.13 ± 0.01 mm |
| Fin height | 1.85 ± 0.01 mm (2.13 + 1.85 = 3.98 mm total) |
| Fin thickness d_fin | 0.109 mm (mean of 20 optical-microscope measurements) |
| Gap (channel) width d_gap | 0.183 mm (same method) |
| Fin pitch | 0.292 mm [DERIVED]; about 87 fins across 25.4 mm [DERIVED] |
| "Porosity" Φ = d_fin/(d_fin + d_gap) | measured 0.375, design 0.333, deviation 0.126. **Note:** this formula gives the *copper* fraction of the fin layer, not the porosity. The averages give 0.373 |
| Copper volume fraction | fin layer 0.375 (PCM 0.625); whole 3.98 mm slab (2.13 + 1.85·0.375)/3.98 = 0.71 [DERIVED] |
| Copper volume / mass | ≈ 1.82 cm³ / 16.2 g [DERIVED, ρ = 8.90 g/cm³] |
| PCM volume / mass | ≈ 0.746 cm³ / 0.574 g (liquid ρ), latent capacity ≈ 130 J [DERIVED, gaps only]. **Not stated in the paper.** PCM may also fill clearance inside the housing; the IJHMT paper may give the fill mass |
| Fin orientation | Fins point **down**, with the fin tips on the cold-plate TIM. The heater is on the solid base (top). Fig. 3 [FULLTEXT image] |

### Materials used in the paper [FULLTEXT]
- Hexadecane, Sigma-Aldrich, 99 %. DSC (TA Q2000, 2 °C/min, ASTM E794/E793): **T_fus = 17.4 °C, L = 226.5 ± 0.04 J/g**.
  The Zenodo README gives 17.3 °C; the 2023 paper gave 17.9 °C and 225.3 J/g for a different hexadecane lot.
- Hexadecane, cited values: k = 0.143 W/m·K, c_p = 500 "W/mol·K" (a unit typo for J/mol·K, i.e. **2.21 J/g·K** using M = 226.4 g/mol [DERIVED]),
  ρ = 0.770 "W/cm³" (a typo for g/cm³). These are liquid values. **No solid-phase k, c_p or ρ are given.**
- Copper C11000: k = 394 W/m·K, c_p = 0.386 (labelled "W/mol·K"; the value is J/g·K), ρ = 8.90 g/cm³.

### Heater/sensor stack, top to bottom [FULLTEXT, text and Fig. 3]
1. T-shaped weight on 3/4 in Buna-N insulating foam (McMaster 8635K169). Applied pressure **2.08 N/cm²**.
2. Polyimide film heater, Minco HK5163R157L12A, 15.7 Ω, max 20.75 V (27.42 W = 20.75² / 15.7 → **4.25 W/cm²** on 1 in²).
3. **T_h**: 0.13 mm bare welded K-type thermocouple **between the heater and the heat sink**. In the Fig. 3C circuit, T_h sits between R_heater and R_int,1, so the epoxy (R_int,1) lies between T_h and the copper.
4. Silver epoxy EPO-TEK H20E, about 1.8 g. k = 2.5 W/m·K (Hot Disk) or 29 W/m·K (manufacturer thermal-resistance data). Bond-line thickness not given.
5. Copper base 2.13 mm, then fins plus hexadecane 1.85 mm.
6. TIM (R_int,2): pyrolytic graphite sheet, Panasonic EYGS091210 (chosen for low, repeatable contact resistance above 1.7 N/cm²).
7. Cold plate: Wakefield-Vette 345-1424-ND liquid cold plate (0.05 °C/W at 4 L/min), fed by a PolyScience LS51M11A110C chiller (14.8 L/min, ±0.1 °C).
8. **T_0 (cold side)**: a second 0.13 mm K-type thermocouple **between the insulating ABS housing and the cold plate**, i.e. on the cold-plate surface beside the sample, not under it.
   At 27.42 W the steady cold-side temperature rose **1.22 ± 0.047 °C**, so the boundary is quasi-isothermal, not ideal.
- Housing: 3D-printed ABS (acetone-smoothed, 90 s) with a 1/16 in Viton O-ring (McMaster 1284N133). A lab-ambient thermocouple is calibrated to 0.1 °C. DAQ: NI cDAQ-9174 + 9212 + 9252 at 50 Hz.
- **Z_th = (T_h − T_0)/q** (eq. 1 writes q″, but the results are in °C/W). The dataset's "Tf" corresponds to the cold-side set point T_o,initial (10, 15, 25 °C in the paper; 3.4–20.1 °C in the dataset). The model boundary should be **the measured T_0 at the cold-plate surface, with R_TIM + R_cold-plate in series**, not a fixed temperature at the fin tips.

### Test protocol and results [FULLTEXT]
- Step-wise steady tests: 0 → 4.25 W/cm² in six equal voltage steps. Pulse trains: DF 0.01–0.5, on-times 0.01–250 s. Cycle convergence: successive peaks within 0.05 °C (t_on < 1 s) or 0.2 °C (t_on > 1 s). The next pulse starts when T_h − T_0 < 0.1 °C.
- Configurations: 15 Full (melting), Empty, 25 Full (liquid, no melting, recommended reference), 15/25 Wet (PCM only at the TIM).
- Results: PCM vs empty gives 0.20 °C/W lower Z_th at long on-times (the PCM also acts as a TIM at R_int,2). Melting gives 0.11 °C/W lower Z_th at 10 s, with suppression between 0.5 and 50 s; the extra suppression is largest at 6–25 s on-times. The largest error source is heat loss.
- Model: only a lumped thermal circuit (Fig. 3C: R_heater, R_int,1, composite slab = R_metal ∥ (R, C_PCM), R_int,2, R_cold-plate). **No numerical model.**

### IJHMT 2026 [ABSTRACT]
Same slab: 4.25 W/cm² pulses, on-times 0.01–2000 s. h_eff was set to 500–5000 W/m²K **by adding insulation layers between the PCC and the cold plate**. The baseline is a solid copper block of equal volume. If the Zenodo series include h_eff variants, their layer stack is described only in that paper.

### Still missing
Exact PCM fill mass; epoxy bond-line thickness; graphite-sheet thickness and resistance as used; housing clearance volume; solid-hexadecane properties used; the insulation-layer stack for the h_eff series. These are probably in the IJHMT paper (ScienceDirect blocked) or available from the authors.

---

### 1b. Oelkers et al. IJHMT 261 (2026) 128493 (full text read locally, PDF not in git)
doi:10.1016/j.ijheatmasstransfer.2026.128493. Same group and rig, but a different sample and a different experiment (h_eff
varied with 1–5 layers of 0.025 mm polyimide tape instead of the graphite sheet). Its data are "available on request", so
the Zenodo set (named TCPMT_Zth_data) belongs to another paper; keep the ITherm 2025 geometry for that set. [FULLTEXT]
- Sample: 25.38 x 25.41 x 3.97 mm; 2.13 mm base; 1.84 mm finned region; gap 0.20 ± 0.01 mm, fin 0.195 ± 0.01 mm
  (optical, 20 measurements); void fraction 0.51 ± 0.01; "fully impregnated" with PCM. So fill = 1 (hexadecane ≈ 0.47 g for
  this sample; for the ITherm sample, gap fraction 0.625 gives ≈ 0.57 g).
- Hexadecane (99 %), DSC at 2 °C/min, ASTM E793-06, three samples: T_m 17.3 ± 0.3 °C, L 233.1 ± 25 J/g, hysteresis
  2.6 ± 0.2 °C. Table 1: k 0.143, cp 2200, rho 0.770, same for both phases (assumed).
- Heater: Minco HK5163R157L12 polyimide film, 15.7 Ω, 20.75 V (27.4 W). Bonded with 1.8 g silver epoxy EPO-TEK H20E
  (k 2.5 W/mK datasheet, 0.9 measured, their ref. [67]). 3/4-inch Buna-N rubber spacer on top, steel weight, 2.1 N/cm².
- Thermocouples: 0.13 mm K-type, ±0.1 °C; T_h between heater and spreader, T_0 at the cold-plate interface.
- Cold plate Wakefield-Vette 345-1424-ND (0.05 °C/W at 4 L/min); chiller 14.8 L/min, ±0.1 °C. Pyrolytic graphite sheet
  Panasonic EYGS091210 (low contact resistance above 1.7 N/cm²).
- 0-D model needed a lumped apparatus capacity of 3 J/K (heater, rubber, housing; "the heater delivers heat
  bidirectionally"), else it melted too early. Used in `pcmsim.benchmarks` as `c_app`.
- h_eff range studied 500–5000 W/m²K; the h_eff sets the pulse length over which the PCC beats an equal-volume Cu block.

## 2. MPCS laminar heat-transfer enhancement

### What was found
| Source | Type | Geometry | What it gives | Tag |
|---|---|---|---|---|
| Charunyakorn, Sengupta, Roy 1991, IJHMT 34:819 (10.1016/0017-9310(91)90128-2) | Numerical, sphere-melting source term + particle-induced conductivity | Circular duct, laminar | Governing parameters: c, bulk Stefan number Ste_b, duct/particle radius ratio, k_p/k_f, modified Pe. At low temperature, Ste_b and c dominate. Wall heat flux **2–4×** single-phase | [ABSTRACT] |
| Goel, Roy, Sengupta 1994, IJHMT 37:593 (10.1016/0017-9310(94)90131-7) | Experiment, n-eicosane MPCM | Circular tube, constant wall heat flux, laminar | Wall-temperature reduction vs single-phase correlated mainly with Ste and c; up to about 50 % lower wall superheat | [META]; results [RECALL] |
| Alisetti & Roy 2000, JTHT 14:115 (10.2514/2.6499) | Numerical, effective-c_p | Circular duct, laminar, constant heat flux | Shape of c_p(T) unimportant; melting range and Ste matter | [META]; results [RECALL]. The OpenAlex abstract is corrupted |
| Roy & Avanic 2001, ICHMT 28:895 (10.1016/s0735-1933(01)00293-7) | Numerical | Laminar duct | Nu vs Ste and melting range | [META] |
| Sabbah, Farid, Al-Hallaj 2009, Appl. Therm. Eng. 29:445 (10.1016/j.applthermaleng.2008.03.027) | 3D conjugate numerical, effective-c_p | **Straight rectangular microchannel heat sink**, water + MPCM | Higher h and more uniform base temperature, with less benefit once the PCM fully melts at high flux | [META]; results [RECALL] |
| Sabbah, Seyed-Yagoobi, Al-Hallaj 2011, J. Heat Transfer 133 (10.1115/1.4004450) | Numerical | Tube | **No fully developed state while particles melt.** Local h depends on where the melt zone is; the thermal entry length grows. So Pe-only correlations do not apply | [ABSTRACT] |
| Kuravi et al. 2009, J. Heat Transfer 131 (10.1115/1.3084123) | 3D numerical, NEPCS | Manifold microchannel | Effects of c, inlet temperature, melting range, flux vs pure fluid | [ABSTRACT] |
| Zeng et al. 2009, Appl. Energy 86:2661 (10.1016/j.apenergy.2009.04.025) | Experiment | Laminar tube, constant flux | Not read | [META] |
| **Dave, Manepalli, Mittakolu, Pullins, Barako, Graham 2026, IEEE TCPMT early access** (10.1109/TCPMT.2026.3723697, doc 11655222) | Numerical + regression Nu and f correlations, NSGA-II | **Herringbone** microchannels vs straight | Straight channels: limited transverse mixing at low Re restricts melting and latent use. Optimum herringbone + MEPCM: h = 7.3×10⁴ W/m²K at ΔP = 37.9 kPa, **≈3.8× straight-channel MEPCM** and **≈1.6× herringbone water**. Correlation variables: rib height, rib thickness, Re, MEPCM volume concentration. The exact form and ranges are in the full text (not readable) | [ABSTRACT] |
| Ghufran & Huitink, ITherm 2024 (10.1109/itherm55375.2024.10709487) | Experimental method only | 15 rectangular Al minichannels, 2.5 × 2.4 mm (D_h 2.45 mm), hot-water heated | No slurry data yet. Water Nu within 9.5 % of Shah & London. Defines EF = (Nu_ePCM − Nu_w)/Nu_w and FOM = (h_ePCM/h_w)/(PP_ePCM/PP_w)^{1/3} | [FULLTEXT] |
| Zhang, Zhang, Hua, ICPRE 2022 (10.1109/icpre55555.2022.9960617) | COMSOL, 10 wt % MPCS | Wavy microchannels, 5 cross-sections, Re 50–400 | Shape comparison only, with no water baseline. The Stanton number stops rising when the outlet leaves the melt band | [FULLTEXT] |

**No validated closed-form correlation for Nu enhancement in straight rectangular microchannels was retrieved in full text.**
The classic laminar results (1991–2001) are for circular tubes, and the only enhanced-channel correlation (Dave 2026) is for herringbone channels and not readable here.

Particle-induced conductivity [RECALL, verify in Charunyakorn 1991 before use]: k_b/k_f = 1 + B·c·Pe_p^m, where Pe_p = γ̇ d_p²/α_f, with
B = 3.0, m = 1.5 (Pe_p < 0.67); B = 1.8, m = 0.18 (0.67–250); B = 3.0, m = 1/11 (> 250).

### Estimate for our case
Setup: 10 vol % paraffin-class MPCM in water; channel 0.3 × 2 mm (D_h 0.52 mm); 1.5 L/min over 50 channels gives U ≈ 0.83 m/s and Re ≈ 540 [DERIVED].
Latent heat per slurry volume ≈ 0.1 × 900 kg/m³ × 170 kJ/kg ≈ 15 MJ/m³, against sensible ρc_p ≈ 3.9 MJ/m³K. Over a 5 K rise, latent/sensible ≈ 0.8 (Ste_b ≈ 1.3).
Capsule melt time for d_p ≈ 10 µm is about 0.25 ms, much shorter than the ~35 ms residence time, so capsules melt locally.

Quick check (scratch script, not in repo; numbers [DERIVED]): parallel plates with gap 0.3 mm, both walls at uniform flux, parabolic flow, apparent-c_p (top-hat) slurry, implicit marching over 30 mm.
Nu is based on the **enthalpy-mixed bulk temperature** and compared with the same fluid without latent heat (same ρc_p, k).
The single-phase check gave Nu = 8.48 at the outlet (fully developed 8.235).

| Wall flux | Wall–bulk ΔT (single phase) | Melt band (inlet 30 °C) | Length-averaged Nu ratio |
|---|---|---|---|
| 3×10⁴ W/m² | ≈ 4 K | T_m 31–34 °C, width 1–3 K | **1.06–1.31** |
| 1×10⁵ W/m² (≈ 700 W on our plate) | ≈ 13 K | same | **1.01–1.11** |

The mechanism: Nu only changes when c_p varies across the section. In fully developed flow with uniform c_p, the profile shape and Nu do not depend on c_p.
At GPU heat flux the wall–bulk film ΔT (~13 K) is far wider than the melt band, so the near-wall fluid is fully melted and the latent sink sits in the core.
Particle micro-convection (formula above, Pe_p ≈ 2–10 at γ̇ ≈ 1.4×10⁴ s⁻¹, d_p 5–10 µm) could add about ×1.2 to k near the wall. Maxwell's static k for paraffin in water (≈ 0.92 k_w) partly offsets that, for a net of roughly ×1.1 [DERIVED from RECALL].

**Answer:**
- In **straight** channels, a Nu enhancement of **1.0–1.1×** is realistic at our flux. 1.3× would need a wall–bulk ΔT comparable to the melt band (low flux) or real micro-convection gains, and no validated microchannel data shows those.
- Dave 2026 (≈3.8× herringbone vs straight for MEPCM) also points to straight channels underusing latent heat at low Re.
- So the lower half of the break-even range (1.0–1.1) is plausible but marginal. Reaching ≥1.3× probably needs enhanced channels (herringbone/wavy), at a pressure-drop cost.
- **Caution:** many MPCS papers define bulk temperature from a base-fluid energy balance. Their "Nu enhancement" then includes the heat-capacity gain, which our model already counts through apparent c_p. Do not apply such factors on top of apparent c_p.

---

## 3. Material properties

### Maiorine, McAfee, Patel, Wilson, Fish, ITherm 2025 (10.1109/ITherm55376.2025.11235798) [FULLTEXT]
Methods: DSC (PerkinElmer 8500, 10 °C/min, 100 mg, cycles 2–4) for L and onset T_m; MDSC (TA DSC250, ±1 °C/120 s on 2 °C/min, <10 mg) for c_p(s,l); fluid displacement (Mettler XP26) for ρ; xenon flash (TA DXF500, ASTM E1461) for solid diffusivity, giving **k_s only**. **No liquid k was measured, and no Ga or Ga-In alloys were tested.**

Table II, measured values (\* = vendor value from the Indium Corp. Solder Alloy Directory 2008, not measured):

| ID | Composition (wt %) | ρ (g/cm³) | T_m (°C, onset) | L (J/g) | c_p,s (J/g·K) | c_p,l (J/g·K) | k_s (W/m·K) | FOM (kJ/m²K^0.5s^0.5) |
|---|---|---|---|---|---|---|---|---|
| FM (Field's) | Bi32.5-In51-Sn16.5 | 7.863 ± 0.544 | 61.09 | 24.51 | 0.237 | 0.266 | 19.6 | 61.5 |
| Ind 1 | In50-Sn50 | 7.344 ± 0.468 | 119.04 | 25.82 | 0.312 | 0.256 | 38.7 | 85.7 |
| Ind 27 | Bi54.02-In29.68-Sn16.3 | 8.562 ± 0.448 | 80.44 | 37.619 | 0.151 | 0.129 | 11.56 | 61.1 |
| Ind 174 | Bi57-In26-Sn17 | 8.619 ± 0.578 | 78.53 | 36.447 | 0.148 | 0.09 | 15.5 | 69.8 |
| Ind 39 | Bi52-Pb30-Sn18 | 9.6\* | 87.90 | 22.41 | 0.151\* | 0.167\* | 13\* | 52.9 |
| Ind 117 | Bi44.7-Pb22.6-In19.1-Sn8.3-Cd5.3 | 9.16\* | 46.90 | 26.69 | 0.163\* | 0.197\* | 15\* | 60.6 |
| Ind 136 | Bi49-In21-Pb18-Sn12 | 9.01\* | 55.88 | 25.32 | 0.167\* | 0.201\* | 10\* | 47.8 |
| Ind 158 | Bi50-Pb26.7-Sn13.3-Cd10 | 9.58\* | 69.37 | 28.69 | 0.146\* | 0.184\* | 18\* | 70.3 |
| Ind 255 | Bi55.5-Pb44.5 | 10.44\* | 125.22 | 20.08 | 0.126\* | 0.155\* | 4\* | 28.9 |

Table I literature values for Field's metal: ρ 7.89, T_m 59.0–62, L 27.1 J/g, c_p,s 0.287, c_p,l 0.218, k_s 16.9–19.21. In50Sn50 vendor: T_m 118–125, k 34.

Hysteresis (end of melt peak to start of freeze peak, Fig. 3, read by eye ±0.5 K). This is an **upper bound on supercooling** (it includes peak width):
- Ind1: 6.3 / 6.7 / 9.4 / 13.2 / 16.6 K at 1 / 2.5 / 5 / 10 / 20 °C/min.
- At 1 °C/min: Ind174 ≈ 6.5, Ind27 ≈ 9.6, Ind117 ≈ 5.9, Ind136 ≈ 4.8, Ind158 ≈ 7.2, Ind39 ≈ 8.8, Ind255 ≈ 9.5 K.
- **Field's metal is not in Fig. 3.**

Inconsistencies in the paper:
- The abstract gives Field's FOM as 58, while Table II and the conclusion give 61.5.
- Ind27/174 c_p,l (0.129, 0.09) is lower than c_p,s, which is unusual. Use with caution.
- Ind27, 174 and 158 show double freezing peaks, and their L is below the vendor values.

### Erythritol (IEEE full text)
- Shobo, Mawire, Lentswe, DUE 2019 (IEEE doc 8734338; no DOI found, and 10.23919/DUE.2019.8734338 returned 404) [FULLTEXT]:
  - L ≈ 339.8 kJ/kg and T_m ≈ 118 °C, both cited from their ref. [5].
  - **Measured supercooling in a spherical macro-capsule: 10.32, 35.49, 25.95, 38.43 K** at HTF flow 3, 6, 9, 12 mL/s (Table I). It rises roughly with discharge rate.
- Maxa et al., ESTC 2018 (10.1109/estc.2018.8546441) [FULLTEXT], electronics thermal-buffer coating:
  - Erythritol/myo-inositol 93/7 wt % eutectic: T_m calculated 117 °C, **measured 110 °C**.
  - **k = 0.78 W/m·K** for that pure eutectic. With 25 % diamond (C) it is 1.22, with 25 % Al₂O₃ 1.37, and with 25 % hBN 0.72.
  - D-mannitol/dulcitol 70/30: measured 153 °C, k 0.83.
- Zhelezny et al., NAP 2025 (doc 11216206) [FULLTEXT]: the ERYSTA C40 erythritol datasheet gives T_m 119–123 °C. The latent heat is cited as about 331 kJ/kg (the value is truncated in the HTML).

### Neopentyl glycol
**Nothing on IEEE Xplore.** The "neopentyl glycol" search returned only dielectric-oil and resin papers, and a solid-solid / plastic-crystal search returned only pentaerythritol/SiB₆ (2014). Sources need to come from Elsevier or ACS journals, which this browser cannot reach.

### Proposed CSV rows (format of `data/materials/properties.csv`; SI units, T in °C, T_supercool in K)
Status `measured` means the paper measured it. Columns marked "vendor"/"cited"/"placeholder" in the source string are not measured values.

```csv
fields_metal,pcm,7863,237,266,19.6,19.6,24510,61.1,62,2,measured,"Maiorine et al. 2025 ITherm doi:10.1109/ITherm55376.2025.11235798 Table II: rho, cp_s, cp_l, k_s, L, T_m onset 61.09 measured; k_l not measured (set = k_s, placeholder); T_l = upper lit. bound 62 (Table I); supercool not reported (2 K placeholder)"
indalloy1_in50sn50,pcm,7344,312,256,38.7,38.7,25820,119.0,125,6.3,measured,"Maiorine 2025 Table II measured rho, cp_s, cp_l, k_s, L, T_m onset 119.04; vendor range 118-125 (non-eutectic); k_l not measured (placeholder = k_s); T_supercool = melt-end to freeze-start hysteresis at 1 C/min (Fig. 3, upper bound)"
indalloy27_bi54in30sn16,pcm,8562,151,129,11.56,11.56,37619,80.4,81,9.6,measured,"Maiorine 2025 Table II measured; k_l placeholder = k_s; cp_l < cp_s suspicious; double freezing peak; hysteresis 1 C/min Fig. 3"
indalloy174_bi57in26sn17,pcm,8619,148,90,15.5,15.5,36447,78.5,79,6.5,measured,"Maiorine 2025 Table II measured; k_l placeholder = k_s; cp_l 0.09 J/gK suspicious; double freezing peak; hysteresis 1 C/min Fig. 3"
indalloy117_bipbinsncd_47c,pcm,9160,163,197,15,15,26690,46.9,47,5.9,unverified,"Maiorine 2025 Table II: T_m 46.90 and L 26.69 J/g measured; rho, cp, k are Indium Corp. vendor values; contains Pb and Cd; hysteresis 1 C/min Fig. 3"
indalloy136_biinpbsn_58c,pcm,9010,167,201,10,10,25320,55.9,58,4.8,unverified,"Maiorine 2025 Table II: T_m 55.88 and L 25.32 J/g measured; rho, cp, k vendor; contains Pb; hysteresis 1 C/min Fig. 3"
erythritol,pcm,1400,1380,2760,0.73,0.33,339800,117,119,25,unverified,"L 339.8 kJ/kg cited in Shobo 2019 DUE (IEEE 8734338); supercooling 10-38 K measured there in a macro-capsule (25 K mid value); rho, cp, k unchanged and unverified (Maxa 2018 ESTC doi:10.1109/estc.2018.8546441 measured k 0.78 for 93/7 erythritol/myo-inositol eutectic, Tm 110 C)"
hexadecane,pcm,770,2210,2210,0.143,0.143,226500,17.4,17.4,0,measured,"Oelkers 2025 ITherm doi:10.1109/ITherm55376.2025.11235688: Tm 17.4 C and L 226.5 J/g measured (DSC); k 0.143, cp 500 J/molK (=2.21 J/gK), rho 0.770 g/cm3 are cited liquid values; solid columns are placeholders = liquid (not in paper)"
copper_c11000,solid,8900,386,386,394,394,0,0,0,0,handbook,"Values used by Oelkers 2025 ITherm for C11000 (their ref. [20])"
```
I left neopentyl_glycol and gallium unchanged because no IEEE source was found. Maiorine has no Ga or Ga-In data.
