"""Build report/pcm_gpu_report.docx from the user's IEEE A4 conference template.

Run:  .venv/bin/python report/build_report.py
The template (read-only, Strict OOXML) is converted to a Transitional temp copy so python-docx can open it;
the original file is never modified.  All numbers are copied from paper/sections/*.tex and paper/numbers.json.
"""
import copy
import os
import re
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from tpl_convert import convert  # noqa: E402

TEMPLATE = "/home/mayaskara/Downloads/2. conference-template-a4.docx"
OUT = HERE / "pcm_gpu_report.docx"
FIG_W = Cm(17.6)  # full text width is 17.8 cm

TITLE = ("Where Should the Latent Heat Go? Phase-Change Buffering of Bursty GPU Loads in Liquid-Cooled Stacks, "
         "with a Validated Enthalpy Model")

# --------------------------------------------------------------------------------------------- references
REFS = {
    "choukse2025": 'E. Choukse <i>et al.</i>, “Power stabilization for AI training datacenters,” arXiv:2508.14318, 2025.',
    "saha2012": 'S. K. Saha and P. Dutta, “Thermal management of electronics using PCM-based heat sink subjected to cyclic heat load,” <i>IEEE Trans. Compon. Packag. Manuf. Technol.</i>, vol. 2, pp. 464–473, 2012, doi:10.1109/TCPMT.2011.2180021.',
    "stupar2012": 'A. Stupar, U. Drofenik, and J. W. Kolar, “Optimization of phase change material heat sinks for low duty cycle high peak load power supplies,” <i>IEEE Trans. Compon. Packag. Manuf. Technol.</i>, vol. 2, pp. 102–115, 2012, doi:10.1109/TCPMT.2011.2168957.',
    "singh2021": 'A. Singh, S. Rangarajan, L. Choobineh, and B. Sammakia, “Thermal management of electronics during continuous and intermittent operation mode employing PCM-based heat sinks—numerical study,” <i>IEEE Trans. Compon. Packag. Manuf. Technol.</i>, vol. 11, no. 11, pp. 1783–1791, 2021, doi:10.1109/TCPMT.2021.3108054.',
    "lago2023": 'J. C. Lago, V. González Fernández, M. T. Barako, and P. J. Shamberger, “Thermal impedance and dynamics of phase change materials under pulse train heating,” in <i>Proc. ITherm</i>, 2023, doi:10.1109/ITherm55368.2023.10177585.',
    "oelkers2026": 'L. H. Oelkers, S. Kim, R. C. McAfee, A. A. Wilson, M. Fish, and P. J. Shamberger, “Heat transfer coefficient effect on thermal impedance of phase change composites,” <i>Int. J. Heat Mass Transf.</i>, vol. 261, 128493, 2026, doi:10.1016/j.ijheatmasstransfer.2026.128493.',
    "oelkers2026data": 'L. H. Oelkers, R. C. McAfee, M. Fish, and P. J. Shamberger, “Thermal boundary conditions and the limits of cumulative structure functions for phase change composites—data set,” Zenodo, 2026, doi:10.5281/zenodo.23852372.',
    "oelkers2025": 'L. H. Oelkers, R. C. McAfee, A. A. Wilson, M. Fish, and P. J. Shamberger, “Measurement of thermal impedance in heterogeneous media,” in <i>Proc. ITherm</i>, 2025, doi:10.1109/ITherm55376.2025.11235688.',
    "raghavan2012": 'A. Raghavan <i>et al.</i>, “Computational sprinting,” in <i>Proc. HPCA</i>, 2012, pp. 1–12, doi:10.1109/HPCA.2012.6169031.',
    "shao2014": 'L. Shao <i>et al.</i>, “On-chip phase change heat sinks designed for computational sprinting,” in <i>Proc. SEMI-THERM</i>, 2014, pp. 29–34, doi:10.1109/SEMI-THERM.2014.6892211.',
    "skach2015": 'M. Skach <i>et al.</i>, “Thermal time shifting: leveraging phase change materials to reduce cooling costs in warehouse-scale computers,” in <i>Proc. ISCA</i>, 2015, pp. 439–449, doi:10.1145/2749469.2749474.',
    "dave2026": 'Dave, Manepalli, Mittakolu, Pullins, Barako, Graham, and Agonafer, “Design of herringbone microchannels for enhanced mixing in augmented cooling slurries,” <i>IEEE Trans. Compon. Packag. Manuf. Technol.</i>, early access, 2026, doi:10.1109/TCPMT.2026.3723697.',
    "voller1991": 'V. R. Voller and C. R. Swaminathan, “General source-based method for solidification phase change,” <i>Numer. Heat Transf. B</i>, vol. 19, pp. 175–189, 1991, doi:10.1080/10407799108944962.',
    "shah1978": 'R. K. Shah and A. L. London, <i>Laminar Flow Forced Convection in Ducts</i>. New York: Academic Press, 1978.',
    "thomas1965": 'D. G. Thomas, “Transport characteristics of suspension: VIII. A note on the viscosity of Newtonian suspensions of uniform spherical particles,” <i>J. Colloid Sci.</i>, vol. 20, pp. 267–277, 1965, doi:10.1016/0095-8522(65)90016-4.',
    "maiorine2025": 'K. T. Maiorine, R. C. McAfee, H. M. Patel, A. A. Wilson, and M. C. Fish, “Thermal characterization of select metallic phase change materials for transient load thermal management,” in <i>Proc. ITherm</i>, 2025, doi:10.1109/ITherm55376.2025.11235798.',
    "hoe2022": 'A. Hoe, M. T. Barako, A. Tamraparni, C. Zhang, A. Elwany, J. R. Felts, and P. J. Shamberger, “Objective oriented phase change material composite heat sink design,” <i>Appl. Therm. Eng.</i>, vol. 209, 118235, 2022, doi:10.1016/j.applthermaleng.2022.118235.',
    "rubitherm": 'Rubitherm Technologies GmbH, “Data sheets RT35HC, RT44HC, RT55, RT70HC,” version 21.01.2026, https://www.rubitherm.eu.',
}

# --------------------------------------------------------------------------------------------- content
# markup: <i> <b> <sub> <sup>, citations as [@key,key]
ABSTRACT = (
    "GPUs for AI workloads draw power in bursts, and phase-change materials (PCMs) are an obvious buffer. We ask where "
    "latent heat helps in a liquid-cooled GPU stack: in a finned PCM layer in the heat path, in a microencapsulated slurry "
    "coolant, or in the coolant loop, each against copper and water on equal terms. An open 2D enthalpy solver is verified "
    "against the Stefan solution and validated against a published PCM heat-sink study (90 points, mean 0.17–0.22 °C), an open "
    "thermal-impedance dataset, and a laptop GPU running a local LLM workload (blind 240 s burst, 2.2 K RMS). With datasheet "
    "properties, a 1 mm paraffin layer is hotter than equal-volume copper at all 48 conditions, by 2–9 K at its best melting "
    "point and fin fraction; on a measured LLM power trace scaled to 700 W the penalty is 18–19 K. A slurry needs a Nusselt "
    "enhancement of 1.0–1.3 to match water at equal pumping power, and a PCM tank in the loop trims peaks by at most 1.8 K. "
    "Latent heat should sit where capacity, not resistance, sets the temperature."
)
KEYWORDS = ("phase change materials, GPU thermal management, liquid cooling, enthalpy method, phase-change slurry")

B = []  # blocks: (kind, payload)


def h1(t): B.append(("h1", t))
def h2(t): B.append(("h2", t))
def p(t): B.append(("p", t))
def bl(t): B.append(("bullet", t))
def eq(t, n): B.append(("eq", (t, n)))
def fig(path, cap, wide=True): B.append(("fig", (path, cap, wide)))
def table(cap, rows): B.append(("table", (cap, rows)))


h1("Introduction")
p("GPUs that train and serve large models draw power in bursts, on time scales from milliseconds to minutes, and the swings "
  "are large enough to show up on the grid side [@choukse2025]. Each burst raises the junction temperature; the peak sets "
  "the throttling margin, and the cycling adds thermomechanical stress. Latent heat is the obvious buffer: a PCM that melts "
  "during a burst and refreezes in between absorbs energy at nearly constant temperature.")
p("PCM buffering of pulsed electronics loads is a mature topic. Cyclic and pulsed PCM heat sinks have been analysed since at "
  "least 2012 [@saha2012,stupar2012], including the need to refreeze between pulses and the load-dependent optimum filler "
  "fraction [@singh2021]. Thermal-impedance measurements resolve how composites respond to pulse trains [@lago2023,oelkers2026], "
  "“computational sprinting” used PCM to let mobile processors exceed their sustained power for seconds [@raghavan2012,shao2014], "
  "and PCM has been proposed to shift data-centre cooling load over hours [@skach2015]. Separately, microencapsulated "
  "phase-change slurries (MPCS) have been studied as coolants with enhanced heat capacity, recently for electronics cold "
  "plates [@dave2026].")
p("What is missing is a comparison <i>on equal terms</i> for a liquid-cooled data-centre GPU under bursty load. A cold plate "
  "gives an effective heat-transfer coefficient of order 10<sup>4</sup>–10<sup>5</sup> W m<sup>−2</sup> K<sup>−1</sup> at the die, "
  "far above the air convection of most PCM heat-sink studies, so any layer in series with the die costs conduction and any "
  "additive in the coolant costs pumping power. We therefore ask where in a liquid-cooled GPU stack latent heat should go, if "
  "anywhere, and compare three placements against copper and water: (i) a finned PCM layer between the thermal interface "
  "material (TIM) and the lid, against equal-volume and equal-mass copper; (ii) an MPCS coolant in the cold plate at equal "
  "pumping power; and (iii) a PCM tank in the coolant loop. Our contributions are:")
bl("an open, verified 2D enthalpy solver coupled to a segmented coolant-channel model and a lumped loop model;")
bl("validation at four levels: analytic (Stefan), code-to-code against [@singh2021] and the closed-form optimum of [@hoe2022] "
   "(which we show fails without full refreeze), an open experimental dataset [@oelkers2026data], and a real GPU (GTX 1650) "
   "running a local large-language-model (LLM) workload at about 25 W cm<sup>−2</sup>;")
bl("maps of where a PCM layer beats copper across cold-plate <i>h</i>, burst period, duty, fin fraction and melting point, "
   "the slurry break-even Nusselt enhancement at equal pumping power, and the limits of loop-level storage.")

h1("Models")
h2("Enthalpy solver")
p("Heat conduction with phase change is solved in volumetric-enthalpy form")
eq("<i>∂H</i>/<i>∂t</i> = ∇·(<i>k</i>∇<i>T</i>),   <i>T</i> = <i>T</i>(<i>H</i>)", "(1)")
p("on a cell-centred finite-volume grid with backward-Euler time stepping and the Voller–Swaminathan linearisation "
  "[@voller1991]. Latent heat is released linearly over a mushy range [<i>T</i><sub>s</sub>, <i>T</i><sub>l</sub>]; conductivity "
  "follows the local liquid fraction, face conductances are harmonic means, and thermal contact resistances and supercooling "
  "can be added. The energy residual is logged every step.")
h2("GPU stack")
p("The stack is a symmetric half unit cell of a finned buffer layer: die (0.75 mm Si), TIM (50 µm, <i>k</i> = 5 W m<sup>−1</sup> "
  "K<sup>−1</sup>), buffer (copper fin of half-width <i>f p</i>/2 beside PCM, pitch <i>p</i> = 0.3 mm), copper lid (1 mm), and an "
  "effective <i>h</i><sub>eff</sub> to the coolant at 35 °C on top of the lid. Heating is uniform over an 800 mm<sup>2</sup> die, "
  "with 150 W idle and 700 W bursts. The baselines are the same stack with the buffer replaced by equal-volume copper, "
  "equal-mass copper, or nothing. Each case is cycled until successive peaks change by less than 0.05 K (periodic steady state).")
h2("Coolant channel, slurry and loop")
p("The cold plate is 50 rectangular channels (0.3 × 2 mm, 28 mm long) split into segments along the flow, each a 1D energy "
  "balance coupled to the 2D stack, with laminar rectangular-duct friction and Nusselt values [@shah1978]. Water at "
  "1.5 L min<sup>−1</sup> gives <i>Re</i> ≈ 490 and <i>h</i><sub>eff</sub> ≈ 4.6 × 10<sup>4</sup> W m<sup>−2</sup> K<sup>−1</sup> per die area. "
  "The slurry has volume-averaged density, an apparent latent term inside its melting band, Maxwell–Eucken conductivity and "
  "Thomas viscosity [@thomas1965]; <i>η</i> is the fraction of particle latent heat absorbed in the plate and Nu is multiplied by an "
  "enhancement factor <i>F</i><sub>Nu</sub>. Its flow is solved so that the pumping power equals that of water. The loop model adds "
  "pipes, a mixed reservoir (optionally with encapsulated PCM) and an <i>ε</i>-NTU heat exchanger to 30 °C facility water.")
h2("Materials")
p("PCM properties come from manufacturer datasheets (Rubitherm RT35HC, RT44HC, RT55, RT70HC [@rubitherm]) and measurements "
  "(Field’s metal [@maiorine2025]). The datasheet heat storage capacity combines latent and sensible heat over a 15 K window, "
  "so <i>L</i> = <i>Q</i><sub>15 K</sub> − <i>c</i><sub>p</sub> · 15 K (e.g. 230 kJ kg<sup>−1</sup> for RT70HC). For the melting-point study the "
  "RT70HC properties are kept and the melting range is shifted, i.e. a hypothetical grade of the same class. Slurry particles "
  "are microcapsules with an RT35HC core (85 wt%) and an assumed shell, giving <i>L</i><sub>p</sub> = 178.5 kJ kg<sup>−1</sup>.")

h1("Verification and Validation")
h2("Analytic checks")
p("For the two-phase Stefan problem the melt front is within 2 % of the Neumann solution and liquid temperatures within 0.15 K. "
  "Steady conduction through a Si/TIM/Cu stack matches the series-resistance value to 10<sup>−3</sup> K, also with contact "
  "resistances. Over repeated melting and freezing the relative energy residual is about 10<sup>−11</sup>. These checks run with "
  "every code change (69 automated tests).")
h2("Code-to-code: Singh et al. 2021")
p("We rebuilt the 2D conduction-only PCM/copper heat sink of [@singh2021] (n-eicosane, ten ON/OFF cycles, three layer heights, "
  "PCM fractions 0–0.9) and compared the maximum base temperature with their Figs. 9 and 11, re-digitized from the published "
  "large images by pixel analysis (90 points, about ±0.2 °C): 54 from Fig. 9 (all three on-times and heights) and 36 from "
  "Fig. 11 (75 % and 50 % OFF-time). The mean absolute difference is 0.17 °C (max 0.90) for Fig. 9 and 0.22 °C (max 0.89) "
  "for Fig. 11 (Fig. 1a). The trends are reproduced: the optimum PCM fraction is about 0.5 for 10 s pulses, moves to more "
  "metal for short pulses and tall layers, and copper alone becomes optimal when the off-time is halved. (The figure "
  "legend’s AR 1:10 and 2:5 labels appear interchanged relative to their Fig. 9; we matched curves by value.)")
h2("Closed-form optimum: Hoe et al. 2022")
p("Hoe et al. [@hoe2022] give the metal fraction that minimises the heated-face temperature at a time <i>t</i>′ for a single melt "
  "under constant flux: the lower of a rate-limited and a volume-limited value, from a quasi-steady analysis that neglects "
  "sensible heat. With their materials (octadecane/AlSi12, 5 mm, 7.3 W cm<sup>−2</sup>) our solver confirms the rate-limited "
  "optimum to within one grid step and 0.06 K. In the volume-limited regime the true optimum has 0.07–0.09 more metal and the "
  "formula’s choice is 0.8–5.9 K hotter, because the neglected sensible heat delays exhaustion of the PCM. Under repeated "
  "pulses the formula’s 0.5 holds when the PCM fully refreezes (within 1 K of the cyclic optimum), but once the off-time is "
  "cut to 75 % or 50 % the optimum moves to 15 % PCM and to copper alone, and the single-melt choice costs 1.1–3.9 and "
  "4.1–7.6 K. A design rule for bursty loads must therefore carry the refreeze time.")
h2("Experiment: Oelkers et al. 2026")
p("The open dataset [@oelkers2026data] gives the measured thermal impedance <i>Z</i><sub>th</sub>(<i>t</i>) of a micro-skived copper "
  "heat spreader filled with hexadecane under a power step, with a no-melting reference and melting cases at "
  "0.43–4.25 W cm<sup>−2</sup> (HeatFlux series) and <i>T</i><sub>f</sub> = 3.4–20.1 °C (ColdSideTemperature series). Geometry follows "
  "[@oelkers2025]; two stack resistances are fitted on the no-melting reference only, a lumped 3 J K<sup>−1</sup> for the heater "
  "and housing is taken from [@oelkers2026], and one effective fin–PCM contact resistance, <i>r</i><sub>c</sub> = 2 × 10<sup>−3</sup> "
  "K m<sup>2</sup> W<sup>−1</sup>, is fitted on a single melting case (4.25 W cm<sup>−2</sup>). Everything else is predicted. Without "
  "<i>r</i><sub>c</sub> the model overpredicts the melt-driven suppression of <i>Z</i><sub>th</sub> by 40–60 %. With the apparatus capacity and "
  "<i>r</i><sub>c</sub>, the blind HeatFlux cases at <i>q</i> ≥ 1.28 W cm<sup>−2</sup> have the suppression peak within 8–17 % and its timing "
  "within 10–25 %; mean RMS errors are 0.075 (HeatFlux) and 0.055 K W<sup>−1</sup> (ColdSideTemperature) (Fig. 1b). The model "
  "correctly predicts no melting at <i>T</i><sub>f</sub> ≤ 5.3 and ≥ 18.1 °C, but low flux (0.43–0.85 W cm<sup>−2</sup>) is still overpredicted "
  "by 25–68 %. The fitted <i>r</i><sub>c</sub> is large (about 50 µm of air) and should be read as an effective lump, plausibly "
  "shrinkage voids on freezing, not a contact property.")
h2("Real GPU: GTX 1650 under local-LLM bursts")
p("To test the stack model at data-centre-like flux we recorded a laptop GTX 1650 (TU117, about 200 mm<sup>2</sup> die) running "
  "Qwen2.5-0.5B inference on a CUDA build of llama.cpp in bursts of 10–60 s and one of 240 s, logging power and temperature "
  "at 100 ms (1–52 W, 25 W cm<sup>−2</sup> peak, 39–61 °C). The die, grease and copper block use the stack model; everything "
  "beyond the block is a fitted lumped heat-sink node, with an optional slower second node. Fitted on the bursts before the "
  "240 s one, the one-node model predicts the 240 s burst with 3.1 K RMS and a peak 3.6 K low; the two-node model gives "
  "2.2 K RMS and a peak within 0.2 K (61.3 vs 61.1 °C), but cools 5 K too far afterwards (Fig. 1c). Fast bursts are captured "
  "within about 1 K; the heat-sink side is a fitted lump, not a validated model.")
fig("fig_validation.png",
    "Validation. (a) Maximum base temperature against Singh et al. [@singh2021] Figs. 9 and 11 (90 points). (b) Peak suppression "
    "of <i>Z</i><sub>th</sub> by melting, HeatFlux series of [@oelkers2026data]; the 4.25 W cm<sup>−2</sup> case sets the one fitted melting "
    "parameter, the rest are blind. (c) GTX 1650 temperature under local-LLM bursts; the model (two-node heat sink) is fitted "
    "left of the dashed line and predicts the 240 s burst and cool-down.")

h1("Results")
h2("A PCM layer in the heat path")
p("Fig. 2 maps the best finned-PCM layer (1 mm, best of five melting points 45–85 °C and three copper fin fractions 0.15–0.5) "
  "against 1 mm of copper over <i>h</i><sub>eff</sub> = 10<sup>4</sup>–10<sup>5</sup> W m<sup>−2</sup> K<sup>−1</sup>, burst periods 1–300 s and duties "
  "0.1–0.6 (720 runs to periodic steady state). <b>The PCM layer is hotter than equal-volume copper at all 48 conditions</b>, "
  "by 2.0–9.2 K. The smallest penalty (2.0 K) occurs at <i>h</i><sub>eff</sub> = 10<sup>4</sup>, 10 s period and 10 % duty, where the copper "
  "stack already peaks at 116 °C, beyond any throttling limit; at <i>h</i><sub>eff</sub> ≥ 2 × 10<sup>4</sup> the penalty is at least 4.2 K. "
  "Three features explain it. First, the best fin fraction is always the largest one tried (0.5): the optimiser moves toward "
  "copper. Second, for periods of 60 s and longer the PCM melts fully in each burst and then only adds resistance, so the "
  "penalty saturates at about 9.1 K. Third, at 1 s the latent capacity is barely reached through the paraffin. Against "
  "equal-<i>mass</i> copper, which is about half as thick, the PCM layer wins only at <i>h</i><sub>eff</sub> = 10<sup>4</sup> (by up to 2.4 K), "
  "again in the throttled regime.")
fig("fig_n1_map.png",
    "Best finned PCM layer (RT70HC properties, melting point shifted; best of <i>T</i><sub>m</sub> = 45–85 °C and fin fraction 0.15–0.5) "
    "minus equal-volume copper, peak junction temperature at periodic steady state. 800 mm<sup>2</sup> die, 150 W idle, 700 W "
    "bursts, coolant 35 °C. Numbers: difference (K) and the best <i>T</i><sub>m</sub>; the best fin fraction was 0.5 everywhere. "
    "Positive (red) means copper is cooler.")
p("With real materials at their own melting points (Table I), RT55 and RT70HC layers of 0.5–2 mm lose to equal-volume copper "
  "by 9–28 K at every condition. Field’s metal, whose conductivity (19.6 W m<sup>−1</sup> K<sup>−1</sup>) is two orders above paraffin, "
  "is the only buffer that ever wins: by 1.6–1.7 K at <i>h</i><sub>eff</sub> = 2 × 10<sup>4</sup> in 2 of 144 cases, and it loses by up to "
  "12 K elsewhere.")
h2("Latent heat in the coolant")
p("A slurry in the cold plate spends milliseconds in the channel, so for bursts of a second or longer it acts as a coolant with "
  "a larger heat capacity, not as a transient buffer. At equal pumping power and without heat-transfer enhancement "
  "(<i>F</i><sub>Nu</sub> = 1) it is 0.03–4.8 K hotter than water (worse at higher particle fraction, because viscosity cuts the flow). "
  "It breaks even at <i>F</i><sub>Nu</sub> = 1.0–1.3 (Fig. 3a) and wins by 4–10 K at <i>F</i><sub>Nu</sub> = 2. The outcome therefore rests on "
  "near-wall melting enhancement, for which we found no validated correlation in straight rectangular microchannels; an "
  "apparent-heat-capacity estimate gives about 1.0–1.1 at GPU heat flux, i.e. break-even at best. Mixing-enhanced channels, "
  "with about 3.8 times the straight-channel <i>h</i> [@dave2026], are where a slurry could pay off.")
p("In the loop (Fig. 3b), a 0.5 L reservoir with 40 vol% RT44HC capsules (0.26 kg, 58 kJ latent) lowers the burst peak by at "
  "most 1.8 K, and only for 300–1200 s periods; at 10–60 s nothing in the loop helps, because the coolant inlet swings by "
  "less than 1.5 K. Its real benefit is time: after a 150→700 W step the junction stays more than 1 K below its steady peak "
  "for 618 s instead of 155 s with water. A slurry throughout the loop is worse than water in every case (+0.6 to +1.7 K).")
fig("fig_coolant_loop_trace.png",
    "(a) Nusselt enhancement a slurry needs to match water at equal pumping power (RT35HC-core microcapsules, 700 W bursts at "
    "30 % duty; <i>η</i> = latent utilisation). (b) Peak change from storage in a 35 °C coolant loop, 150/700 W square waves. "
    "(c) The measured GTX 1650 LLM trace scaled to 150–700 W: peak junction temperature against 1 mm of copper for each "
    "buffer (1 mm, 30 % copper fins).")
h2("A measured AI workload")
p("Scaled to 150–700 W, the recorded LLM trace (Fig. 3c) gives the same verdict as the square-wave map. Every 1 mm paraffin "
  "layer, whatever its melting point, is 17.8–19.1 K hotter than 1 mm of copper, and Field’s metal 5.9 K hotter, at "
  "<i>h</i><sub>eff</sub> = 2 × 10<sup>4</sup>–10<sup>5</sup>. On the laptop itself (fitted two-node model, measured power), a 1 mm finned "
  "RT44HC-class layer under the copper block raises the peak by 8.2 K, while 10–30 g of RT44HC-class paraffin coupled to the "
  "heat-sink node (<i>UA</i> = 2 W K<sup>−1</sup>, assumed) lowers it by 2.4–2.9 K, but only when its melting point sits at the "
  "heat-sink temperature (46 °C), not near the die temperature; 3–6 K away the benefit falls below 1.7 K. Table I summarises "
  "all placements.")
table("Change in peak junction temperature, Δ<i>T</i><sub>peak</sub> (K), against the matching baseline (negative = cooler); "
      "data-centre stack unless noted",
      [("Paraffin layer, any <i>T</i><sub>m</sub>, fins 0.15–0.5 (equal-volume Cu)", "+2.0 to +9.2; +4.2 or worse at <i>h</i> ≥ 2 × 10<sup>4</sup>"),
       ("RT55 / RT70HC layer, 0.5–2 mm (equal-volume Cu)", "+9 to +28"),
       ("Field’s metal layer, 0.5–2 mm (equal-volume Cu)", "−1.7 (2 of 144 cases) to +12"),
       ("Slurry cold plate, <i>F</i><sub>Nu</sub> = 1 (water, equal pump power)", "+0.03 to +4.8"),
       ("Slurry cold plate, <i>F</i><sub>Nu</sub> = 2 (water, equal pump power)", "−4.3 to −9.9"),
       ("PCM tank in loop (water loop)", "−1.8 at best (300–1200 s periods); 0 at 10–60 s"),
       ("Laptop: PCM on heat sink at <i>T</i><sub>m</sub> = sink <i>T</i> (bare heat sink)", "−2.4 to −2.9"),
       ("Laptop: PCM layer under the block (bare)", "+8.2")])

h1("Discussion and Limitations")
p("The results support a simple rule: <i>in a liquid-cooled GPU stack, latent heat should not sit in series with the die</i>. "
  "A cold plate removes heat through a few tens of milli-kelvin per watt, and any layer that adds that much resistance costs "
  "more than its latent heat can buy back, because the bursts that matter either melt the PCM completely (long bursts) or "
  "reach it too slowly (short bursts). Only a metal with liquid-metal-class conductivity, and only in a narrow window, breaks "
  "even. Latent heat is useful where temperature is set by a capacity rather than a resistance: the heat sink of an air-cooled "
  "device, or the coolant inventory for job-scale power steps, with the melting point matched to the local temperature of "
  "that node, not to the junction. For slurries the question reduces to one number, the near-wall Nusselt enhancement, which "
  "should be measured in GPU-like channels.")
p("<b>Limitations.</b> The stack model is 2D and conduction-only (pure paraffin convection is ignored, which favours the "
  "paraffin). Fin–PCM contact resistance, volume change and degradation are not included; including them would only widen "
  "the PCM penalty. Data-centre stack dimensions are assumptions, not data for a product. The slurry Nusselt enhancement, the "
  "loop capsule <i>UA</i> and the laptop heat-sink PCM coupling are assumed, the Oelkers validation needed one fitted melting "
  "parameter whose value is an effective lump, and the laptop heat-sink side is a fitted lumped model. The workload is one "
  "LLM inference trace scaled to 700 W, not a training trace from a data-centre GPU.")

h1("Conclusion")
p("We compared three places for latent heat in a liquid-cooled GPU stack with a verified, openly available enthalpy model. A "
  "PCM layer in the heat path lost to copper across the whole cold-plate design space and on a measured AI workload; a slurry "
  "coolant needs a near-wall heat-transfer enhancement of 1.0–1.3 just to break even at equal pumping power; and a PCM tank "
  "in the loop buys time on job-scale power steps rather than lower peaks. The useful design target is the temperature of "
  "the node where storage sits, not the junction. Next steps are a measured Nusselt enhancement for slurries in GPU-like "
  "channels, data-centre training traces, and a heat-sink-side PCM experiment on the laptop test bed used here.")


# --------------------------------------------------------------------------------------------- machinery
def cite_order(blocks):
    order = []
    texts = []
    for kind, pl in blocks:
        if kind in ("h1", "h2", "p", "bullet"):
            texts.append(pl)
        elif kind == "fig":
            texts.append(pl[1])
        elif kind == "table":
            texts.append(pl[0])
    for t in texts:
        for m in re.finditer(r"\[@([^\]]+)\]", t):
            for k in m.group(1).split(","):
                if k not in order:
                    order.append(k)
    return order


ORDER = cite_order(B)
NUM = {k: i + 1 for i, k in enumerate(ORDER)}


def fmt_cite(m):
    nums = sorted(NUM[k] for k in m.group(1).split(","))
    out, i = [], 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            out.append("[%d]–[%d]" % (nums[i], nums[j]))
        else:
            out.extend("[%d]" % n for n in nums[i:j + 1])
        i = j + 1
    return ", ".join(out)


def resolve(t):
    return re.sub(r"\[@([^\]]+)\]", fmt_cite, t)


TOK = re.compile(r"(</?(?:i|b|sub|sup)>)")


def add_runs(par, markup, size=None, bold=None, italic=None):
    st = {"i": False, "b": False, "sub": False, "sup": False}
    for tok in TOK.split(resolve(markup)):
        if not tok:
            continue
        m = re.fullmatch(r"<(/?)(i|b|sub|sup)>", tok)
        if m:
            st[m.group(2)] = not m.group(1)
            continue
        r = par.add_run(tok)
        if st["i"] or italic:
            r.italic = True
        if st["b"] or bold:
            r.bold = True
        if st["sub"]:
            r.font.subscript = True
        if st["sup"]:
            r.font.superscript = True
        if size:
            r.font.size = Pt(size)
    return par


def main():
    tmp = Path(tempfile.mkdtemp())
    conv = tmp / "tpl_transitional.docx"
    convert(TEMPLATE, str(conv))
    doc = Document(str(conv))
    body = doc.element.body
    ps = doc.paragraphs
    sp_title = copy.deepcopy(ps[3]._p.pPr.find(qn("w:sectPr")))
    sp_body = copy.deepcopy(ps[89]._p.pPr.find(qn("w:sectPr")))
    sp_auth = copy.deepcopy(ps[8]._p.pPr.find(qn("w:sectPr")))
    tbl_pr = copy.deepcopy(doc.tables[0]._tbl.tblPr)
    final = body.find(qn("w:sectPr"))
    for ch in list(body):
        if ch is not final:
            body.remove(ch)
    for ch in list(final):
        final.remove(ch)
    for ch in copy.deepcopy(sp_body):
        final.append(ch)

    def mk_sect(kind):
        s = copy.deepcopy(sp_body)
        cols = s.find(qn("w:cols"))
        for a in list(cols.attrib):
            del cols.attrib[a]
        if kind == 1:
            cols.set(qn("w:space"), "720")
        elif kind == 2:
            cols.set(qn("w:num"), "2")
            cols.set(qn("w:space"), "360")
        return s

    def end_section(par, sect):
        pPr = par._p.get_or_add_pPr()
        old = pPr.find(qn("w:sectPr"))
        if old is not None:
            pPr.remove(old)
        pPr.append(sect)

    def last_par():
        from docx.text.paragraph import Paragraph
        el = body[-2]
        assert el.tag == qn("w:p"), "section break needs a preceding paragraph"
        return Paragraph(el, doc._body)

    # ---- title section (1 column, first-page footer from template)
    tp = doc.add_paragraph(style="paper title")
    add_runs(tp, TITLE)
    ep = doc.add_paragraph(style="Author")
    ep.paragraph_format.line_spacing = 0.1
    ep.paragraph_format.space_before = Pt(0)
    ep.paragraph_format.space_after = Pt(0)
    end_section(ep, sp_title)

    # ---- authors: 4 columns
    cols = sp_auth.find(qn("w:cols"))
    cols.set(qn("w:num"), "4")
    cols.set(qn("w:space"), "360")
    for n in range(1, 5):
        ap = doc.add_paragraph(style="Author")
        ap.paragraph_format.space_before = Pt(4)
        ap.paragraph_format.space_after = Pt(4)
        if n > 1:
            ap.add_run().add_break(__import__("docx.enum.text", fromlist=["WD_BREAK"]).WD_BREAK.COLUMN)
        add_runs(ap, "[Author %d]" % n, size=9)
        for line in ("Dept. of [Department],", "R V College of Engineering,", "Bengaluru, India", "[email]"):
            r = ap.add_run()
            r.add_break()
            r2 = ap.add_run(line)
            r2.font.size = Pt(9)
            r2.italic = line != "[email]"
    end_section(last_par(), sp_auth)

    # ---- abstract + keywords (start of 2-column body)
    ap = doc.add_paragraph(style="Abstract")
    r = ap.add_run("Abstract")
    r.italic = True
    ap.add_run("—")
    add_runs(ap, ABSTRACT)
    kp = doc.add_paragraph(style="Keywords")
    kp.add_run("Keywords—")
    r = kp.add_run(KEYWORDS)
    r.bold = False

    # ---- main blocks
    for kind, pl in B:
        if kind == "h1":
            doc.add_paragraph(pl, style="Heading 1")
        elif kind == "h2":
            doc.add_paragraph(pl, style="Heading 2")
        elif kind == "p":
            add_runs(doc.add_paragraph(style="Body Text"), pl)
        elif kind == "bullet":
            add_runs(doc.add_paragraph(style="bullet list"), pl)
        elif kind == "eq":
            text, num = pl
            e = doc.add_paragraph(style="equation")
            e.add_run().add_tab()
            add_runs(e, text)
            e.add_run().add_tab()
            e.add_run(num)
        elif kind == "fig":
            path, cap, wide = pl
            if wide:
                end_section(last_par(), mk_sect(2))
            fp = doc.add_paragraph(style="Normal")
            fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            fp.paragraph_format.keep_with_next = True
            fp.paragraph_format.space_before = Pt(4)
            fp.add_run().add_picture(str(HERE / path), width=FIG_W if wide else Cm(8.4))
            cp = doc.add_paragraph(style="figure caption")
            add_runs(cp, cap)
            if wide:
                end_section(cp, mk_sect(1))
        elif kind == "table":
            cap, rows = pl
            th = doc.add_paragraph(style="table head")
            th.paragraph_format.keep_with_next = True
            add_runs(th, cap)
            n = len(rows) + 1
            t = doc.add_table(rows=n, cols=2)
            old = t._tbl.tblPr
            t._tbl.replace(old, copy.deepcopy(tbl_pr))
            widths = (2950, 1914)  # twips; 2-column text width is 8.58 cm = 4864 twips
            tw = t._tbl.tblPr.find(qn("w:tblW"))
            tw.set(qn("w:w"), str(sum(widths)))
            tw.set(qn("w:type"), "dxa")
            grid = t._tbl.find(qn("w:tblGrid"))
            for gc, w in zip(grid.findall(qn("w:gridCol")), widths):
                gc.set(qn("w:w"), str(w))
            hdr = ("Placement (baseline)", "Δ<i>T</i><sub>peak</sub> (K)")
            for ri in range(n):
                row = t.rows[ri]
                if ri == 0:
                    trPr = row._tr.get_or_add_trPr()
                    trPr.append(OxmlElement("w:cantSplit"))
                    trPr.append(OxmlElement("w:tblHeader"))
                for ci in range(2):
                    c = row.cells[ci]
                    c.width = Cm(widths[ci] / 567.0)
                    c.vertical_alignment = 1  # center
                    par = c.paragraphs[0]
                    par.style = doc.styles["table col head" if ri == 0 else "table copy"]
                    par.alignment = WD_ALIGN_PARAGRAPH.LEFT if ri else WD_ALIGN_PARAGRAPH.CENTER
                    add_runs(par, hdr[ci] if ri == 0 else rows[ri - 1][ci])
            # small spacer so the next paragraph does not touch the table
            sp = doc.add_paragraph(style="Normal")
            sp.paragraph_format.space_after = Pt(0)
            sp.paragraph_format.line_spacing = Pt(4)

    # ---- references
    doc.add_paragraph("References", style="Heading 5")
    for k in ORDER:
        add_runs(doc.add_paragraph(style="references"), REFS[k])

    # ---- housekeeping: clear template placeholder footer text, set properties
    for sec in doc.sections:
        for ft in (sec.first_page_footer, sec.footer):
            for fp_ in ft.paragraphs:
                for r in fp_.runs:
                    r.text = ""
    doc.core_properties.title = TITLE
    doc.core_properties.author = "[Author 1], [Author 2], [Author 3], [Author 4]"
    doc.core_properties.subject = "Phase-change buffering of bursty GPU loads"
    doc.save(str(OUT))
    print("wrote", OUT, "refs cited:", len(ORDER))


if __name__ == "__main__":
    main()
