"""Build report/pcm_gpu_poster.pptx from the MSE poster template (read-only source).

Run:  .venv/bin/python report/build_poster.py
Keeps the template's header, logo, colours, section headers and white content blocks; replaces placeholder text and
adds text boxes / pictures inside the blocks.  Text height is estimated with Carlito (Calibri metrics) and the build
fails if any block would overflow.  Numbers come from paper/sections/*.tex and paper/numbers.json.
"""
import re
from pathlib import Path

from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

HERE = Path(__file__).resolve().parent
TEMPLATE = "/home/mayaskara/Downloads/1. Poster Template _MSE.pptx"
OUT = HERE / "pcm_gpu_poster.pptx"
BODY_PT = 16          # all body text, captions and references
BODY_FONT = "Calibri"  # the template's own body/QR font
COLOR = RGBColor(0x00, 0x20, 0x60)  # template's dark blue used for headers/authors
FONT_R = ImageFont.truetype("/usr/share/fonts/carlito/Carlito-Regular.ttf", 100)
FONT_B = ImageFont.truetype("/usr/share/fonts/carlito/Carlito-Bold.ttf", 100)

TOK = re.compile(r"(</?(?:b|i|sub|sup)>)")


def plain(m):
    return TOK.sub("", m)


def text_w(s, bold=False):
    return (FONT_B if bold else FONT_R).getlength(s) / 100.0 * BODY_PT  # points


def n_lines(markup, width_pt):
    words = plain(markup).split(" ")
    lines, cur = 1, 0.0
    sp = text_w(" ")
    for w in words:
        ww = text_w(w) * 1.04
        if cur and cur + sp + ww > width_pt:
            lines += 1
            cur = ww
        else:
            cur = cur + sp + ww if cur else ww
    return lines


def add_runs(par, markup, italic=False):
    st = {"b": False, "i": italic, "sub": False, "sup": False}
    for tok in TOK.split(markup):
        if not tok:
            continue
        m = re.fullmatch(r"<(/?)(b|i|sub|sup)>", tok)
        if m:
            st[m.group(2)] = not m.group(1)
            continue
        r = par.add_run()
        r.text = tok
        f = r.font
        f.size = Pt(BODY_PT)
        f.name = BODY_FONT
        f.bold = st["b"]
        f.italic = st["i"]
        f.color.rgb = RGBColor(0, 0, 0)
        rPr = r._r.get_or_add_rPr()
        if st["sub"]:
            rPr.set("baseline", "-25000")
        if st["sup"]:
            rPr.set("baseline", "30000")


def set_bullet(par, kind):
    pPr = par._p.get_or_add_pPr()
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum", "a:buFont"):
        for e in pPr.findall(qn(tag)):
            pPr.remove(e)
    if kind == "none":
        pPr.set("marL", "0"); pPr.set("indent", "0")
        etree.SubElement(pPr, qn("a:buNone"))
        return
    pPr.set("marL", str(int(Inches(0.28)))); pPr.set("indent", str(-int(Inches(0.28))))
    if kind == "bullet":
        bf = etree.SubElement(pPr, qn("a:buFont")); bf.set("typeface", "Arial")
        bc = etree.SubElement(pPr, qn("a:buChar")); bc.set("char", "•")
    else:
        bn = etree.SubElement(pPr, qn("a:buAutoNum")); bn.set("type", "arabicPeriod")


SPACE_AFTER = 4  # pt


def add_textbox(slide, x, y, w, items, align=PP_ALIGN.LEFT):
    """items: list of (kind, markup) with kind in bullet|num|plain|cap. Returns height in inches."""
    width_pt = (w - 0.12) * 72
    hpt = 0.0
    for kind, mk in items:
        ind = 0.28 * 72 if kind in ("bullet", "num") else 0
        hpt += n_lines(mk, width_pt - ind) * BODY_PT * 1.2 + SPACE_AFTER
    h_in = hpt / 72 + 0.10
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h_in))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.TOP
    tf.margin_left = tf.margin_right = Inches(0.06)
    tf.margin_top = tf.margin_bottom = Inches(0.04)
    first = True
    for kind, mk in items:
        par = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        par.space_after = Pt(SPACE_AFTER)
        par.space_before = Pt(0)
        par.alignment = PP_ALIGN.CENTER if kind == "cap" else align
        set_bullet(par, kind if kind in ("bullet", "num") else "none")
        add_runs(par, mk, italic=(kind == "cap"))
    return h_in


def fill_block(slide, name, x, y, w, h, items):
    """Flow items top-down inside a content block; 'img' items are (path, width_in)."""
    cur = y
    group = []

    def flush():
        nonlocal cur, group
        if group:
            cur += add_textbox(slide, x, cur, w, group)
            group = []

    for it in items:
        if it[0] == "img":
            flush()
            path, wi = it[1], min(it[2], w)
            iw, ih = Image.open(HERE / path).size
            hi = wi * ih / iw
            slide.shapes.add_picture(str(HERE / path), Inches(x + (w - wi) / 2), Inches(cur), Inches(wi), Inches(hi))
            cur += hi + 0.03
        else:
            group.append(it)
    flush()
    used = cur - y
    status = "OK " if used <= h else "OVERFLOW"
    print(f"{status} {name:34s} used {used:5.2f} in of {h:5.2f} in")
    if used > h:
        raise SystemExit(f"block '{name}' overflows by {used - h:.2f} in; shorten the text")


def set_shape_text(shape, lines):
    """Replace placeholder text but keep the first run's formatting for each paragraph."""
    tf = shape.text_frame
    paras = tf.paragraphs
    for i, line in enumerate(lines):
        par = paras[i]
        if par.runs:
            par.runs[0].text = line
            for r in par.runs[1:]:
                r._r.getparent().remove(r._r)
    for par in paras[len(lines):]:
        for r in list(par.runs):
            r._r.getparent().remove(r._r)


def main():
    prs = Presentation(TEMPLATE)
    s = prs.slides[0]
    by = {sh.shape_id: sh for sh in s.shapes}

    # ---- header text
    title = by[91]
    set_shape_text(title, ["Where Should the Latent Heat Go? Phase-Change Buffering of Bursty GPU Loads "
                           "in Liquid-Cooled Stacks"])
    title.left, title.top, title.width, title.height = Inches(2.1), Inches(0.47), Inches(10.7), Inches(0.85)
    auth = by[92]
    set_shape_text(auth, ["Students: [Names]  |  Guide: [Guide]",
                          "USN: [USNs]  |  Dept. of [Department]"])
    auth.top, auth.height = Inches(1.40), Inches(0.62)
    set_shape_text(by[123], ["Batch No: [  ]"])

    # ---- content blocks (x, y, w, h in inches); sections follow the template's headers
    LX, LW = 0.30, 7.90
    RX, RW = 8.58, 7.66
    B = lambda t: ("bullet", t)
    N = lambda t: ("num", t)
    C = lambda t: ("cap", t)

    fill_block(s, "Introduction", LX, 2.76, LW, 1.98, [
        B("AI GPUs draw power in bursts; the peak junction temperature sets the throttling margin."),
        B("A phase-change material (PCM) is the obvious buffer, but <b>where should the latent heat go</b> in a liquid-cooled stack?"),
        B("A cold plate (h of 10<sup>4</sup>–10<sup>5</sup> W m<sup>−2</sup> K<sup>−1</sup>) makes any layer in series with the die costly."),
    ])
    fill_block(s, "Objectives", LX, 5.19, LW, 2.12, [
        B("Compare three placements of latent heat against copper and water: PCM layer, slurry coolant, PCM tank in the loop."),
        B("Build and validate an open 2D enthalpy solver."),
        B("Map where a PCM layer can beat copper across <i>h</i>, burst period, duty, fin fraction and melting point."),
    ])
    fill_block(s, "Methodology", LX, 7.76, LW, 10.07, [
        B("<b>Solver:</b> 2D enthalpy form, finite volume, backward Euler, Voller–Swaminathan linearisation; energy residual logged every step."),
        B("<b>Stack:</b> 0.75 mm Si die, 50 µm TIM, 1 mm finned buffer (Cu fins, 0.3 mm pitch), 1 mm Cu lid; 800 mm<sup>2</sup> die, 150 W idle, 700 W bursts, 35 °C coolant."),
        B("<b>Baselines:</b> equal-volume Cu, equal-mass Cu, no buffer; cycled to periodic steady state (peaks within 0.05 K)."),
        B("<b>Cold plate:</b> 50 channels (0.3 × 2 mm, 28 mm); water at 1.5 L min<sup>−1</sup> gives <i>h</i><sub>eff</sub> ≈ 4.6 × 10<sup>4</sup> W m<sup>−2</sup> K<sup>−1</sup>. Slurry compared at equal pumping power; loop model with reservoir, PCM tank and heat exchanger."),
        B("<b>Materials:</b> Rubitherm RT35HC, RT44HC, RT55, RT70HC datasheets; measured Field’s metal."),
        ("plain", "<b>Validation ladder</b>"),
        N("Analytic: Stefan melt front within 2 %."),
        N("Code-to-code: Singh 2021, 90 points, mean 0.17–0.22 °C."),
        N("Closed form: Hoe 2022 rate-limited optimum confirmed to 0.06 K; it fails without full refreeze."),
        N("Experiment: Oelkers 2026 thermal-impedance dataset, one fitted parameter."),
        N("Real GPU: GTX 1650 with a local LLM, blind 240 s burst, 2.2 K RMS."),
        ("img", "fig_hoe2022_check.png", 7.7),
        C("Hoe 2022 closed-form optimum (triangles) against our solver: (a) single melt, (b) ten pulses."),
    ])
    fill_block(s, "Empirical, Calculations, Tools", LX, 18.28, LW, 4.82, [
        B("Python (NumPy, SciPy, Matplotlib), 69 automated tests run with every code change."),
        B("Energy-balance residual about 10<sup>−11</sup> over repeated melting and freezing."),
        B("720 solver runs to periodic steady state for the PCM-layer map (48 conditions)."),
        B("GTX 1650 logged at 100 ms with nvidia-smi under a local LLM (Qwen2.5-0.5B, llama.cpp): 25 W cm<sup>−2</sup> peak."),
        B("Oelkers fit: one contact resistance, 2 × 10<sup>−3</sup> K m<sup>2</sup> W<sup>−1</sup>; everything else predicted."),
        B("Measured LLM trace scaled to 150–700 W for the data-centre case."),
    ])

    fill_block(s, "Results & Discussions", RX, 2.76, RW, 7.5, [
        ("img", "fig_n1_map.png", 7.6),
        C("Best PCM layer minus equal-volume copper, peak junction temperature (K)."),
        ("img", "fig_coolant_loop_trace.png", 7.6),
        C("(a) Slurry break-even Nusselt enhancement; (b) loop storage; (c) measured LLM trace."),
        B("PCM layer hotter than equal-volume copper at all 48 conditions: +2.0 to +9.2 K."),
        B("RT55 / RT70HC layers lose by 9–28 K; Field’s metal wins once (−1.7 K, 2 of 144 cases)."),
    ])
    fill_block(s, "Testing/Validation & Feedback", RX, 10.66, RW, 3.55, [
        ("img", "fig_validation.png", 7.6),
        C("(a) Singh 2021, 90 points; (b) Oelkers 2026, blind cases; (c) GTX 1650, blind 240 s burst."),
    ])
    fill_block(s, "Measurable Outcomes", RX, 14.66, RW, 3.45, [
        B("<b>Verdict:</b> latent heat should not sit in series with the die."),
        B("Paraffin layer: +18–19 K against copper on a measured LLM trace scaled to 700 W."),
        B("Slurry breaks even at a Nusselt enhancement of 1.0–1.3 (equal pumping power)."),
        B("PCM tank in the loop: peak −1.8 K at best, but 618 s instead of 155 s to rise near the steady peak."),
        B("PCM helps where capacity sets temperature (laptop heat sink, 46 °C: −2.4 to −2.9 K)."),
        B("<b>Future work:</b> measure slurry Nusselt enhancement; data-centre training traces."),
    ])
    fill_block(s, "References", RX, 18.52, RW, 1.86, [
        ("plain", "[1] A. Singh <i>et al.</i>, IEEE Trans. CPMT 11(11), 1783–1791, 2021."),
        ("plain", "[2] L. H. Oelkers <i>et al.</i>, Int. J. Heat Mass Transf. 261, 128493, 2026."),
        ("plain", "[3] A. Hoe <i>et al.</i>, Appl. Therm. Eng. 209, 118235, 2022."),
        ("plain", "[4] V. R. Voller, C. R. Swaminathan, Numer. Heat Transf. B 19, 1991."),
        ("plain", "[5] E. Choukse <i>et al.</i>, arXiv:2508.14318, 2025."),
    ])
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
