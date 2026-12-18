"""Build report/project_report/pcm_project_report.docx: RVCE project-report layout (cover, certificate, declaration,
abstract, contents, chapters 1-5, references). Numbers come from paper/sections, paper/numbers.json, docs/validation.md,
data/materials/properties.csv.  Run: python3 report/project_report/build_project_report.py  (needs python-docx, pandoc;
LibreOffice only for the page-number pass of the contents table).
Placeholders such as [[Student name]] are highlighted yellow in the output and must be filled in by the team."""
import csv, copy, io, re, subprocess, sys, tempfile, zipfile
from pathlib import Path
from lxml import etree
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER, WD_COLOR_INDEX
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
from docx.shared import Cm, Pt, RGBColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = HERE / "pcm_project_report.docx"
TITLE = ("Where Should the Latent Heat Go? Phase-Change Buffering of Bursty GPU Loads in Liquid-Cooled Stacks, "
         "with a Validated Enthalpy Model")
SHORT = "PCM Buffering of Bursty GPU Loads in Liquid-Cooled Stacks"
RED = RGBColor(0xC0, 0x1E, 0x1E)
FONT = "Times New Roman"

REFS = {
 "choukse": 'E. Choukse <i>et al.</i>, “Power stabilization for AI training datacenters,” arXiv:2508.14318, 2025.',
 "saha": 'S. K. Saha and P. Dutta, “Thermal management of electronics using PCM-based heat sink subjected to cyclic heat load,” <i>IEEE Trans. Compon. Packag. Manuf. Technol.</i>, vol. 2, pp. 464–473, 2012, doi:10.1109/TCPMT.2011.2180021.',
 "stupar": 'A. Stupar, U. Drofenik, and J. W. Kolar, “Optimization of phase change material heat sinks for low duty cycle high peak load power supplies,” <i>IEEE Trans. Compon. Packag. Manuf. Technol.</i>, vol. 2, pp. 102–115, 2012, doi:10.1109/TCPMT.2011.2168957.',
 "singh": 'A. Singh, S. Rangarajan, L. Choobineh, and B. Sammakia, “Thermal management of electronics during continuous and intermittent operation mode employing PCM-based heat sinks—numerical study,” <i>IEEE Trans. Compon. Packag. Manuf. Technol.</i>, vol. 11, no. 11, pp. 1783–1791, 2021, doi:10.1109/TCPMT.2021.3108054.',
 "lago": 'J. C. Lago, V. González Fernández, M. T. Barako, and P. J. Shamberger, “Thermal impedance and dynamics of phase change materials under pulse train heating,” in <i>Proc. ITherm</i>, 2023, doi:10.1109/ITherm55368.2023.10177585.',
 "oelkers": 'L. H. Oelkers, S. Kim, R. C. McAfee, A. A. Wilson, M. Fish, and P. J. Shamberger, “Heat transfer coefficient effect on thermal impedance of phase change composites,” <i>Int. J. Heat Mass Transf.</i>, vol. 261, 128493, 2026, doi:10.1016/j.ijheatmasstransfer.2026.128493.',
 "oedata": 'L. H. Oelkers, R. C. McAfee, M. Fish, and P. J. Shamberger, “Thermal boundary conditions and the limits of cumulative structure functions for phase change composites—data set,” Zenodo, 2026, doi:10.5281/zenodo.23852372.',
 "oelkers25": 'L. H. Oelkers, R. C. McAfee, A. A. Wilson, M. Fish, and P. J. Shamberger, “Measurement of thermal impedance in heterogeneous media,” in <i>Proc. ITherm</i>, 2025, doi:10.1109/ITherm55376.2025.11235688.',
 "raghavan": 'A. Raghavan <i>et al.</i>, “Computational sprinting,” in <i>Proc. HPCA</i>, 2012, pp. 1–12, doi:10.1109/HPCA.2012.6169031.',
 "shao": 'L. Shao <i>et al.</i>, “On-chip phase change heat sinks designed for computational sprinting,” in <i>Proc. SEMI-THERM</i>, 2014, pp. 29–34, doi:10.1109/SEMI-THERM.2014.6892211.',
 "skach": 'M. Skach <i>et al.</i>, “Thermal time shifting: leveraging phase change materials to reduce cooling costs in warehouse-scale computers,” in <i>Proc. ISCA</i>, 2015, pp. 439–449, doi:10.1145/2749469.2749474.',
 "dave": 'Dave, Manepalli, Mittakolu, Pullins, Barako, Graham, and Agonafer, “Design of herringbone microchannels for enhanced mixing in augmented cooling slurries,” <i>IEEE Trans. Compon. Packag. Manuf. Technol.</i>, early access, 2026, doi:10.1109/TCPMT.2026.3723697.',
 "voller": 'V. R. Voller and C. R. Swaminathan, “General source-based method for solidification phase change,” <i>Numer. Heat Transf. B</i>, vol. 19, pp. 175–189, 1991, doi:10.1080/10407799108944962.',
 "shah": 'R. K. Shah and A. L. London, <i>Laminar Flow Forced Convection in Ducts</i>. New York, NY, USA: Academic Press, 1978.',
 "thomas": 'D. G. Thomas, “Transport characteristics of suspension: VIII. A note on the viscosity of Newtonian suspensions of uniform spherical particles,” <i>J. Colloid Sci.</i>, vol. 20, pp. 267–277, 1965, doi:10.1016/0095-8522(65)90016-4.',
 "maiorine": 'K. T. Maiorine, R. C. McAfee, H. M. Patel, A. A. Wilson, and M. C. Fish, “Thermal characterization of select metallic phase change materials for transient load thermal management,” in <i>Proc. ITherm</i>, 2025, doi:10.1109/ITherm55376.2025.11235798.',
 "hoe": 'A. Hoe, M. T. Barako, A. Tamraparni, C. Zhang, A. Elwany, J. R. Felts, and P. J. Shamberger, “Objective oriented phase change material composite heat sink design,” <i>Appl. Therm. Eng.</i>, vol. 209, 118235, 2022, doi:10.1016/j.applthermaleng.2022.118235.',
 "rubi": 'Rubitherm Technologies GmbH, “Data sheets RT35HC, RT44HC, RT55, RT70HC,” version 21.01.2026. [Online]. Available: https://www.rubitherm.eu',
 "incropera": 'F. P. Incropera, D. P. DeWitt, T. L. Bergman, and A. S. Lavine, <i>Fundamentals of Heat and Mass Transfer</i>. Hoboken, NJ, USA: Wiley.',
 "numpy": 'C. R. Harris <i>et al.</i>, “Array programming with NumPy,” <i>Nature</i>, vol. 585, pp. 357–362, 2020.',
 "scipy": 'P. Virtanen <i>et al.</i>, “SciPy 1.0: fundamental algorithms for scientific computing in Python,” <i>Nature Methods</i>, vol. 17, pp. 261–272, 2020.',
 "alex": 'V. Alexiades and A. D. Solomon, <i>Mathematical Modeling of Melting and Freezing Processes</i>. Washington, DC, USA: Hemisphere, 1993.',
}

# ------------------------------------------------------------------------------------------ low-level helpers
def set_font(run, size=None, bold=None, italic=None, color=None):
    run.font.name = FONT
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), FONT)
    if size: run.font.size = Pt(size)
    if bold is not None: run.font.bold = bold
    if italic is not None: run.font.italic = italic
    if color is not None: run.font.color.rgb = color

TOK = re.compile(r"(<b>|</b>|<i>|</i>|<sub>|</sub>|<sup>|</sup>|\[\[|\]\]|\[@[a-z0-9,]+\])")
cite_order = []

def cite_text(keys):
    out = []
    for k in keys.split(","):
        if k not in REFS: raise KeyError(k)
        if k not in cite_order: cite_order.append(k)
        out.append(f"[{cite_order.index(k) + 1}]")
    return ", ".join(out)

def add_rich(par, text, size=12, bold=False, italic=False, color=None):
    st = dict(b=bold, i=italic, sub=False, sup=False, hl=False)
    for tok in TOK.split(text):
        if not tok: continue
        if tok == "<b>": st["b"] = True
        elif tok == "</b>": st["b"] = bold
        elif tok == "<i>": st["i"] = True
        elif tok == "</i>": st["i"] = italic
        elif tok == "<sub>": st["sub"] = True
        elif tok == "</sub>": st["sub"] = False
        elif tok == "<sup>": st["sup"] = True
        elif tok == "</sup>": st["sup"] = False
        elif tok == "[[": st["hl"] = True
        elif tok == "]]": st["hl"] = False
        else:
            if tok.startswith("[@"): tok = cite_text(tok[2:-1])
            r = par.add_run(tok); set_font(r, size, st["b"], st["i"], color)
            if st["sub"]: r.font.subscript = True
            if st["sup"]: r.font.superscript = True
            if st["hl"]: r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return par

def pfmt(par, align=None, before=0, after=6, line=1.15, keep_next=False, left=None, first=None, page_break=False):
    f = par.paragraph_format
    f.space_before, f.space_after, f.line_spacing = Pt(before), Pt(after), line
    if align is not None: par.alignment = align
    if keep_next: f.keep_with_next = True
    if left is not None: f.left_indent = Cm(left)
    if first is not None: f.first_line_indent = Cm(first)
    if page_break: f.page_break_before = True
    return par

def add_field(par, instr, size=11):
    for t, txt in (("begin", None), (None, instr), ("end", None)):
        r = par.add_run(); set_font(r, size)
        if t:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), t); r._element.append(fc)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = f" {instr} "; r._element.append(it)

def omml(latex):
    with tempfile.TemporaryDirectory() as d:
        md = Path(d, "e.md"); md.write_text(f"$${latex}$$\n"); out = Path(d, "e.docx")
        subprocess.run(["pandoc", str(md), "-o", str(out)], check=True)
        xml = zipfile.ZipFile(out).read("word/document.xml")
    root = etree.fromstring(xml)
    ns = {"m": "http://schemas.openxmlformats.org/officeDocument/2006/math"}
    return root.find(".//m:oMath", ns)

# ------------------------------------------------------------------------------------------ document builder
class Report:
    def __init__(self, toc_pages):
        self.toc_pages = toc_pages
        self.d = Document()
        self.chap = 0; self.sec = 0; self.fig = 0; self.tab = 0; self.eq = 0
        cite_order.clear()
        st = self.d.styles["Normal"]; st.font.name = FONT; st.font.size = Pt(12)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        self.setup_section(s)

    # sections --------------------------------------------------------------------------------
    def setup_section(self, s, fmt=None, start=None):
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.6); s.top_margin = Cm(2.3); s.bottom_margin = Cm(2.6)
        s.header_distance = Cm(1.2); s.footer_distance = Cm(0.9)
        sp = s._sectPr
        for tag in ("w:pgBorders", "w:pgNumType"):
            for e in sp.findall(qn(tag)): sp.remove(e)
        pm = sp.find(qn("w:pgMar"))
        pb = parse_xml(f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">' + "".join(
            f'<w:{x} w:val="single" w:sz="8" w:space="22" w:color="000000"/>' for x in ("top", "left", "bottom", "right"))
            + "</w:pgBorders>")
        pm.addnext(pb)
        pn = OxmlElement("w:pgNumType")
        if fmt: pn.set(qn("w:fmt"), fmt)
        if start is not None: pn.set(qn("w:start"), str(start))
        pb.addnext(pn)

    def footer(self, s, mode):
        f = s.footer; f.is_linked_to_previous = False
        for p in list(f.paragraphs)[1:]: p._element.getparent().remove(p._element)
        p = f.paragraphs[0]
        for r in list(p.runs): r._element.getparent().remove(r._element)
        p.paragraph_format.tab_stops.clear_all() if hasattr(p.paragraph_format.tab_stops, "clear_all") else None
        if mode == "body":
            p.paragraph_format.tab_stops.add_tab_stop(Cm(7.9), WD_TAB_ALIGNMENT.CENTER)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(15.8), WD_TAB_ALIGNMENT.RIGHT)
            add_rich(p, "Dept of [[Department]]\t2026-27\t", 11); add_field(p, "PAGE")
        elif mode == "roman":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER; add_field(p, "PAGE")
        p.paragraph_format.space_after = Pt(2)
        q = f.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        q.add_run().add_picture(str(HERE / "footer_strip.png"), width=Cm(15))
        q.paragraph_format.space_after = Pt(0)

    def header(self, s, text):
        h = s.header; h.is_linked_to_previous = False
        p = h.paragraphs[0]
        for r in list(p.runs): r._element.getparent().remove(r._element)
        if text:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(text); set_font(r, 11, True)

    def new_section(self, hdr="", foot="none", fmt=None, start=None):
        s = self.d.add_section(WD_SECTION.NEW_PAGE)
        self.setup_section(s, fmt, start); self.header(s, hdr); self.footer(s, foot); return s

    # blocks ----------------------------------------------------------------------------------
    def para(self, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=12, **kw):
        p = self.d.add_paragraph(); add_rich(p, text, size, kw.pop("bold", False), kw.pop("italic", False), kw.pop("color", None))
        return pfmt(p, align, **kw)

    def center(self, text, size=12, bold=False, italic=False, color=None, before=0, after=6):
        return self.para(text, WD_ALIGN_PARAGRAPH.CENTER, size, bold=bold, italic=italic, color=color, before=before, after=after)

    def picture(self, name, width_cm, align=WD_ALIGN_PARAGRAPH.CENTER):
        p = self.d.add_paragraph(); p.alignment = align
        p.add_run().add_picture(str(HERE / name), width=Cm(width_cm)); pfmt(p, align, 4, 4, 1.0, keep_next=True); return p

    def chapter(self, title, intro):
        self.chap += 1; self.sec = 0; self.fig = self.tab = self.eq = 0
        p = self.center(f"CHAPTER {self.chap}", 16, True, before=0, after=0); p.paragraph_format.page_break_before = True
        p.paragraph_format.keep_with_next = True
        self.center(title, 16, True, after=10).paragraph_format.keep_with_next = True
        self.para(intro, after=8)

    def h2(self, title):
        self.sec += 1; self.sub = 0
        p = self.d.add_paragraph(); add_rich(p, f"{self.chap}.{self.sec} {title}", 14, True)
        pfmt(p, WD_ALIGN_PARAGRAPH.LEFT, 10, 4, keep_next=True)

    def h3(self, title):
        self.sub += 1
        p = self.d.add_paragraph(); add_rich(p, f"{self.chap}.{self.sec}.{self.sub} {title}", 12, True)
        pfmt(p, WD_ALIGN_PARAGRAPH.LEFT, 6, 3, keep_next=True)

    def bullets(self, items):
        for t in items:
            p = self.d.add_paragraph(); p.paragraph_format.tab_stops.add_tab_stop(Cm(1.9))
            add_rich(p, "•\t" + t, 12); pfmt(p, WD_ALIGN_PARAGRAPH.JUSTIFY, 0, 3, left=1.9, first=-0.75)

    def equation(self, latex):
        self.eq += 1
        p = self.d.add_paragraph(); p.paragraph_format.tab_stops.add_tab_stop(Cm(7.9), WD_TAB_ALIGNMENT.CENTER)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(15.8), WD_TAB_ALIGNMENT.RIGHT)
        r = p.add_run("\t"); set_font(r, 12)
        p._p.append(omml(latex))
        r = p.add_run(f"\t({self.chap}.{self.eq})" if False else f"\t({self.eq})"); set_font(r, 12)
        pfmt(p, None, 4, 6, 1.0)

    def figure(self, name, cap, width=15.0):
        self.fig += 1; self.picture(name, width)
        self.center(f"Figure {self.chap}.{self.fig}: {cap}", 11, True, before=2, after=10)

    def table(self, cap, header, rows, widths, size=10, align=None):
        self.tab += 1
        p = self.center(f"Table {self.chap}.{self.tab}: {cap}", 11, True, before=6, after=3); p.paragraph_format.keep_with_next = True
        t = self.d.add_table(rows=1 + len(rows), cols=len(header)); t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
        for ri, row in enumerate([header] + rows):
            for ci, txt in enumerate(row):
                c = t.cell(ri, ci); c.width = Cm(widths[ci])
                c.paragraphs[0].text = ""
                add_rich(c.paragraphs[0], str(txt), size, bold=(ri == 0))
                a = WD_ALIGN_PARAGRAPH.CENTER if (ri == 0 or (align and align[ci] == "c")) else WD_ALIGN_PARAGRAPH.LEFT
                pfmt(c.paragraphs[0], a, 2, 2, 1.0)
                if ri == 0:
                    c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="D9D9D9"/>'))
        trpr = t.rows[0]._tr.get_or_add_trPr(); trpr.append(OxmlElement("w:tblHeader"))
        for row in t.rows: 
            cs = OxmlElement("w:cantSplit"); row._tr.get_or_add_trPr().append(cs)
        sp = self.d.add_paragraph(); pfmt(sp, None, 0, 4, 1.0)

    # --------------------------------------------------------------------------------------- front matter
    def front(self):
        d = self.d
        s = d.sections[0]; self.header(s, ""); self.footer(s, "none")
        self.picture("logo_header.png", 15.5).paragraph_format.space_after = Pt(18)
        self.center("DEPARTMENT OF [[DEPARTMENT NAME]]", 16, True, before=14, after=14)
        self.center(TITLE.upper(), 17, True, color=RED, after=22).paragraph_format.line_spacing = 1.3
        self.center("EXPERIENTIAL LEARNING (EL), PHASE I", 14, True, after=4)
        self.center("COMPUTATIONAL THERMAL MANAGEMENT USING PHASE CHANGE MATERIALS", 13, True, after=16)
        self.center("Experiential Learning", 13, True, after=0); self.center("REPORT", 13, True, after=12)
        self.center("Submitted by", 12, italic=True, after=4)
        for n, u in (("[[STUDENT NAME 1]]", "[[USN 1]]"), ("[[STUDENT NAME 2]]", "[[USN 2]]")):
            p = d.add_paragraph(); p.paragraph_format.tab_stops.add_tab_stop(Cm(10.2))
            p.paragraph_format.left_indent = Cm(2.6)
            add_rich(p, f"<b>{n}</b>\t<b>{u}</b>", 13, color=RED); pfmt(p, WD_ALIGN_PARAGRAPH.LEFT, 0, 2, 1.1)
        self.center("Under the guidance of", 12, italic=True, before=18, after=2)
        self.center("[[GUIDE NAME]]", 13, True, color=RED, after=0); self.center("[[Designation]]", 11, italic=True, after=14)
        self.center("In partial fulfilment for the award of degree of", 12, italic=True, after=2)
        self.center("Bachelor of Engineering", 13, True, after=0); self.center("in", 11, after=0)
        self.center("[[Department / Programme]]", 13, True, after=10); self.center("2026-2027", 13, True)

        # certificate
        self.new_section("", "none")
        self.picture("logo_center.png", 8.0)
        self.center("CERTIFICATE", 14, True, before=10, after=10)
        self.para("Certified that the Experiential Learning work titled <b><i>" + TITLE + "</i></b> is carried out by "
                  "<b>[[STUDENT NAME 1]]</b> ([[USN 1]]) and <b>[[STUDENT NAME 2]]</b> ([[USN 2]]) who are bonafide students of "
                  "RV College of Engineering, Bengaluru, in partial fulfilment for the award of degree of <b>Bachelor of Engineering "
                  "in [[Department / Programme]]</b> of the <b>Visvesvaraya Technological University</b>, Belagavi during the academic "
                  "year 2026-2027. It is certified that all corrections/suggestions indicated for the Internal Assessment have been "
                  "incorporated in the report deposited in the departmental library. The report has been approved as it satisfies the "
                  "academic requirements in respect of the experiential learning work prescribed by the institution for the said degree.",
                  line=1.5, after=60)
        t = d.add_table(rows=1, cols=2); t.autofit = False
        for i, (a, b, c) in enumerate((("Signature of Guide", "[[Guide name]]", "[[Designation]]"),
                                       ("Signature of Head of", "Department/ Program", "Coordinator"))):
            cell = t.cell(0, i); cell.width = Cm(7.9); cell.paragraphs[0].text = ""
            add_rich(cell.paragraphs[0], f"<b>{a}</b>", 12); pfmt(cell.paragraphs[0], WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 1.1)
            for line, bd in ((b, i == 0 and False or i == 1), (c, i == 1)):
                q = cell.add_paragraph(); add_rich(q, f"<b>{line}</b>" if bd else line, 11); pfmt(q, WD_ALIGN_PARAGRAPH.CENTER, 0, 0, 1.1)
        self.center("External Viva", 12, True, before=40, after=4)
        self.simple_table(["", "Name of Examiners", "Signature with Date"], [["1", "", ""], ["2", "", ""]], [1.4, 7.4, 7.0], tall=True)

        # declaration
        self.new_section("", "none")
        self.picture("logo_center.png", 8.0)
        self.center("DECLARATION", 14, True, before=10, after=10)
        self.para("We, <b>[[STUDENT NAME 1]] and [[STUDENT NAME 2]]</b>, students of [[Semester]] B.E., [[Department / Programme]], "
                  "RV College of Engineering, Bengaluru, hereby declare that the Experiential Learning work titled <b><i>“" + TITLE +
                  "”</i></b> has been carried out by us and submitted in partial fulfilment for the award of degree of <b>Bachelor of "
                  "Engineering</b> in <b>[[Department / Programme]]</b> during the academic year 2026-27.", line=1.5, after=8)
        self.para("We also declare that any Intellectual Property Rights generated out of this project carried out at RVCE will be "
                  "the property of RV College of Engineering®, Bengaluru and we will be one of the authors of the same.", line=1.5, after=14)
        self.para("Place: Bengaluru", WD_ALIGN_PARAGRAPH.LEFT, after=0); self.para("Date: &nbsp;&nbsp;/&nbsp;&nbsp;/ ".replace("&nbsp;", " "), WD_ALIGN_PARAGRAPH.LEFT, after=60)
        self.simple_table(["No.", "Name", "USN", "Signature"], [["1.", "[[STUDENT NAME 1]]", "[[USN 1]]", ""], ["2.", "[[STUDENT NAME 2]]", "[[USN 2]]", ""]],
                          [1.4, 6.0, 4.0, 4.4])

        # abstract + contents (roman)
        self.new_section("", "roman", fmt="lowerRoman", start=1)
        self.center("ABSTRACT", 14, True, after=10)
        for t in ABSTRACT: self.para(t, line=1.3, after=8)
        p = self.para("<b>Keywords:</b> phase change materials, GPU thermal management, liquid cooling, enthalpy method, phase-change slurry",
                      line=1.3); 
        p = self.center("TABLE OF CONTENTS", 14, True, after=10); p.paragraph_format.page_break_before = True
        rows = [("Abstract", "i")] + [(f"Chapter {i}: {t}", str(self.toc_pages.get(i, "0"))) for i, t in enumerate(CH_TITLES, 1)] \
               + [("References", str(self.toc_pages.get("ref", "0")))]
        p = d.add_paragraph(); add_rich(p, "<b>Contents</b>\t<b>Page No</b>", 12)
        p.paragraph_format.tab_stops.add_tab_stop(Cm(15.8), WD_TAB_ALIGNMENT.RIGHT); pfmt(p, WD_ALIGN_PARAGRAPH.LEFT, 6, 6, 1.3)
        for a, b in rows:
            p = d.add_paragraph(); p.paragraph_format.tab_stops.add_tab_stop(Cm(15.8), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            add_rich(p, f"{a}\t{b}", 12); pfmt(p, WD_ALIGN_PARAGRAPH.LEFT, 0, 4, 1.3)
        # sub-sections in the contents
        # (kept to chapters, as in the reference format)

    def simple_table(self, header, rows, widths, tall=False):
        t = self.d.add_table(rows=1 + len(rows), cols=len(header)); t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
        for ri, row in enumerate([header] + rows):
            for ci, txt in enumerate(row):
                c = t.cell(ri, ci); c.width = Cm(widths[ci]); c.paragraphs[0].text = ""
                add_rich(c.paragraphs[0], txt, 11, bold=(ri == 0)); pfmt(c.paragraphs[0], WD_ALIGN_PARAGRAPH.CENTER if ci != 1 or ri == 0 else WD_ALIGN_PARAGRAPH.LEFT, 4 if tall else 2, 4 if tall else 2, 1.0)
                if tall and ri: t.rows[ri].height = Cm(1.1)
                if ri == 0: c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="D9D9D9"/>'))

    def references(self):
        p = self.center("REFERENCES", 16, True, after=10); p.paragraph_format.page_break_before = True
        for i, k in enumerate(cite_order, 1):
            p = self.d.add_paragraph(); p.paragraph_format.tab_stops.add_tab_stop(Cm(1.25))
            add_rich(p, f"<b>[{i}]</b>\t" + REFS[k], 11); pfmt(p, WD_ALIGN_PARAGRAPH.JUSTIFY, 0, 6, 1.1, left=1.25, first=-1.25)

CH_TITLES = ["Introduction", "Solution Design", "Implementation Details", "Results and Discussion", "Conclusion and Future Scope"]

ABSTRACT = [
 "Graphics processors for artificial-intelligence work draw power in bursts. Each burst raises the junction temperature, the peak "
 "sets the margin before the chip throttles, and the repeated cycling stresses the package. A phase-change material (PCM) that melts "
 "during a burst and refreezes in between is the obvious buffer, and pulsed PCM heat sinks have been studied for more than a decade. "
 "Most of that work, however, was done for air-cooled parts. In a liquid-cooled data-centre GPU the cold plate already removes heat "
 "through a few tens of milli-kelvin per watt, and any layer placed in series with the die costs conduction.",
 "This project asks where latent heat should go in a liquid-cooled GPU stack: in a finned PCM layer in the heat path, in a "
 "microencapsulated slurry coolant, in a tank in the coolant loop, or nowhere. Each option is compared with copper and water on equal "
 "terms. For this we built an open Python simulator: a two-dimensional enthalpy (phase-change) solver coupled to a coolant-channel model "
 "and a lumped loop model. The solver is verified against the Stefan analytic solution and an energy balance (69 automated tests), and "
 "validated against a published PCM heat-sink study (90 digitized points, mean difference 0.17–0.22 °C), a closed-form design optimum, an open "
 "thermal-impedance dataset of a copper/hexadecane composite, and a laptop GPU running a local language model (blind 240 s burst, 2.2 K RMS).",
 "With datasheet properties, a 1 mm paraffin layer is hotter than equal-volume copper at all 48 combinations of cold-plate coefficient, "
 "burst period and duty, by 2–9 K at its best melting point and fin fraction; on a measured LLM power trace scaled to 700 W the "
 "penalty is 18–19 K. Only Field’s metal wins, by up to 1.7 K in 2 of 144 cases. A slurry needs a Nusselt-number enhancement of "
 "1.0–1.3 to match water at equal pumping power, and a PCM tank in the loop trims peaks by at most 1.8 K but delays the full "
 "temperature rise after a power step about fourfold. Latent heat should sit where capacity, not resistance, sets the temperature: "
 "at the heat sink or in the coolant inventory, with the melting point matched to that node, and not in series with the die.",
]

# ------------------------------------------------------------------------------------------ chapters
def body(R):
    # ---------------------------------------------------------------- Chapter 1
    R.chapter("Introduction", "This chapter explains the problem, why it matters, what earlier work left open and what the project set out to do.")
    R.h2("Problem statement")
    R.para("Graphics processors (GPUs) that train and serve large models do not draw a steady power. Compute phases alternate with "
           "communication and data-loading phases on time scales from milliseconds to minutes, and the swings are large enough to be "
           "visible on the electrical grid side [@choukse]. Every burst raises the junction temperature. The peak sets how close the chip "
           "runs to its throttling limit, and the repeated heating and cooling adds thermomechanical stress to the package.")
    R.para("A phase-change material (PCM) is the obvious buffer. It melts during a burst, absorbing heat at nearly constant temperature, and "
           "refreezes between bursts. The task of this project is to find out, with a verified simulation, <b>where in a liquid-cooled GPU "
           "stack latent heat should be placed, if anywhere</b>: in a PCM layer between the die and the cold plate, in a slurry coolant that "
           "carries encapsulated PCM, in a PCM tank in the coolant loop, or not at all. Each option has to be judged against the plain copper "
           "and water alternatives on equal terms.")
    R.h2("Significance")
    R.para("PCM buffering of pulsed electronics loads is a mature topic. Cyclic and pulsed PCM heat sinks have been analysed since at least "
           "2012 [@saha], [@stupar], including the need to refreeze between pulses and the load-dependent optimum filler fraction [@singh]. "
           "Thermal-impedance measurements now resolve how composites respond to pulse trains [@lago], [@oelkers]. “Computational "
           "sprinting” used PCM to let mobile processors exceed their sustained power for seconds [@raghavan], [@shao], and at facility scale "
           "PCM has been proposed to shift data-centre cooling load over hours [@skach]. Microencapsulated phase-change slurries have been "
           "studied as coolants with enhanced heat capacity, recently for electronics cold plates [@dave].")
    R.para("What is missing is a comparison on equal terms for the device that matters now: a liquid-cooled data-centre GPU under bursty "
           "load. A cold plate gives an effective heat-transfer coefficient of order 10<sup>4</sup>–10<sup>5</sup> W m<sup>−2</sup> K<sup>−1</sup> at the die, "
           "far above the air convection of most PCM heat-sink studies. In that regime any layer in series with the die costs conduction, "
           "and any additive in the coolant costs pumping power. Table 1.1 summarises the related work and what it leaves open for this project.")
    R.table("Related work and its relevance to this project", ["Work", "What it shows", "What it leaves open here"], [
        ["Saha and Dutta, Stupar et al. (2012) [@saha], [@stupar]", "PCM heat sinks under cyclic or low-duty-cycle pulsed load; PCM must refreeze between pulses", "Air-cooled or low-flux cases; no liquid-cooled GPU stack"],
        ["Singh et al. (2021) [@singh]", "Optimum PCM/metal filler fraction depends on load and off-time", "Reproduced here as code-to-code validation"],
        ["Hoe et al. (2022) [@hoe]", "Closed-form optimum metal fraction for a single melt", "Not tested under repeated pulses; tested here"],
        ["Lago et al. (2023), Oelkers et al. (2026) [@lago], [@oelkers]", "Thermal impedance of PCM composites under pulses; open dataset", "Used here as the experimental validation"],
        ["Raghavan et al. (2012), Shao et al. (2014) [@raghavan], [@shao]", "PCM lets mobile chips “sprint” above sustained power for seconds", "Passive or air-cooled devices, not a cold-plate stack"],
        ["Skach et al. (2015) [@skach]", "PCM to shift data-centre cooling load over hours", "Facility scale; not the burst scale of a single GPU"],
        ["Dave et al. (2026) [@dave]", "Herringbone microchannels that mix an encapsulated-PCM slurry (about 3.8 times the straight-channel h)", "Straight-channel enhancement unvalidated; break-even computed here"],
    ], [4.4, 6.0, 5.4], size=9.5)
    R.h2("Objectives")
    R.bullets([
        "Build an open two-dimensional transient enthalpy solver for melting and freezing, and verify it against analytic solutions and an energy balance.",
        "Build a liquid-cooled GPU stack (die, interface material, buffer layer, lid, cold plate) with equal-volume and equal-mass copper baselines, and run it to periodic steady state.",
        "Add a coolant-channel model for water and a phase-change slurry at equal pumping power, and a coolant-loop model with an optional PCM tank.",
        "Validate the model at several levels: against a published numerical study, a closed-form optimum, an open experimental dataset and a real GPU.",
        "Map where a PCM layer beats copper over cold-plate coefficient, burst period, duty, melting point and fin fraction, and test the verdict on a measured AI workload.",
        "Deliver the results as a paper draft, this report, a poster and an offline dashboard, with all code and data in one repository.",
    ])
    R.h2("Organisation of the report")
    R.para("Chapter 2 describes the system and the models. Chapter 3 explains how they were implemented and tested. Chapter 4 gives the "
           "validation record and the results of the studies. Chapter 5 sums up the work and lists the future scope.")

    # ---------------------------------------------------------------- Chapter 2
    R.chapter("Solution Design", "This chapter shows how the simulator is arranged, the physical models behind it and how one study is run.")
    R.h2("System architecture")
    R.para("The simulator has three parts (Figure 2.1). The <b>inputs</b> are a material table, the stack geometry, a workload (power against "
           "time) and the coolant and loop settings. The <b>models</b> in the Python package <i>pcmsim</i> are the enthalpy solver, the GPU stack "
           "builder with a periodic-steady-state runner, a channel and slurry model, and a loop model. The <b>studies and outputs</b> are the "
           "parameter sweeps, the metrics, the validation scripts, and the dashboard, paper, report and poster.")
    R.figure("fig_arch.png", "Block diagram of the simulator", 15.2)
    R.table("Main software parts and their roles", ["Part", "Module(s)", "Role"], [
        ["Enthalpy solver", "solver.py, grid.py", "Implicit 2D finite-volume solution of heat conduction with melting and freezing; boundaries and heat sources; energy log"],
        ["Materials", "materials.py, properties.csv", "PCM, metal and filler properties; conductivity models for filled composites"],
        ["GPU stack", "cases.py, study.py, design.py", "Die / TIM / buffer / lid stack; copper baselines; periodic steady state; melting-point window"],
        ["Workloads and metrics", "workloads.py, metrics.py", "Square waves, steps, recorded nvidia-smi traces; peaks, time above limit, rainflow cycle count"],
        ["Coolant and loop", "coolant.py, loop.py", "Channel with water or slurry at equal pumping power; pipes, reservoir (with PCM capsules) and heat exchanger"],
        ["Sweeps and validation", "sweep.py, benchmarks.py, laptop.py", "Parallel parameter maps; Singh, Hoe and Oelkers cases; laptop GPU model"],
        ["Dashboard", "app/", "Offline NiceGUI application: case tree, temperature and liquid-fraction views, comparison"],
    ], [3.4, 4.4, 8.0], size=9.5)
    R.h2("Main idea: three places for latent heat")
    R.para("Latent heat can be placed in three ways in a liquid-cooled GPU stack, and each is compared against the best ordinary alternative "
           "(Table 2.2). The question is always the same: does the option lower the peak junction temperature, at equal volume, mass or "
           "pumping power, once its extra resistance or viscosity is paid for?")
    R.table("Placements of latent heat and their baselines", ["Placement", "What carries the latent heat", "Baseline"], [
        ["(i) Layer in the heat path", "Finned PCM layer (copper fins plus PCM) between the interface material and the lid", "Equal-volume copper, equal-mass copper, no buffer"],
        ["(ii) Slurry coolant", "Microencapsulated PCM particles suspended in water, flowing through the cold plate", "Water at equal pumping power"],
        ["(iii) Tank in the loop", "Encapsulated PCM in the coolant reservoir", "Same loop with water only"],
    ], [3.8, 7.0, 5.0], size=9.5)
    R.h2("Enthalpy model of melting and freezing")
    R.para("Heat conduction with phase change is solved in volumetric-enthalpy form. The enthalpy <i>H</i> is the state variable, and the "
           "temperature <i>T</i> and liquid fraction follow from it:")
    R.equation(r"\frac{\partial H}{\partial t}=\nabla\cdot\left(k\nabla T\right),\qquad T=T(H)")
    R.para("Latent heat <i>L</i> is released linearly over a mushy range between the solidus <i>T</i><sub>s</sub> and the liquidus <i>T</i><sub>l</sub>, so the liquid "
           "fraction is <i>f</i><sub>l</sub> = (<i>T</i> − <i>T</i><sub>s</sub>)/(<i>T</i><sub>l</sub> − <i>T</i><sub>s</sub>) inside the range. Time is advanced with the backward-Euler "
           "scheme. The nonlinear relation <i>H</i>(<i>T</i>) is handled with the Voller–Swaminathan linearisation [@voller]: each iteration "
           "solves for <i>T</i> with")
    R.equation(r"H\approx H_k+C_k\,(T-T_k)")
    R.para("then updates <i>H</i> and resets <i>T</i> = <i>T</i>(<i>H</i>) until the iterates agree. Conductivity follows the local liquid fraction (lagged by "
           "one iteration), face conductances are harmonic means so that material interfaces are exact, and anisotropic materials carry "
           "a ratio <i>k</i><sub>x</sub>/<i>k</i><sub>y</sub>. A contact resistance can be added on faces between named material pairs. Supercooling is "
           "represented by a per-cell nucleation flag: a liquid cell keeps following the liquid branch until it falls below "
           "<i>T</i><sub>s</sub> − Δ<i>T</i><sub>sc</sub>. After every step the energy residual is logged:")
    R.equation(r"\varepsilon=\frac{\left|\sum_i V_i\,\Delta H_i-\left(Q_{in}-Q_{out}\right)\Delta t\right|}{\sum_i V_i\,|\Delta H_i|}")
    R.para("This residual is the check that no energy is created or lost; it stays at about 10<sup>−11</sup> (relative) over repeated melting and freezing.")
    R.h2("GPU stack model")
    R.para("The stack is a symmetric half unit cell of a finned buffer layer (Figure 2.2). A copper fin of half-width <i>f p</i>/2 sits beside the "
           "PCM, where <i>f</i> is the metal (fin) fraction and <i>p</i> = 0.3 mm the pitch; the side walls are adiabatic by symmetry. Heating is "
           "uniform over the die, so the cell repeats across it. The cold plate is an effective heat-transfer coefficient <i>h</i><sub>eff</sub> from the "
           "lid to coolant at 35 °C. The dimensions in Table 2.3 are assumptions for a large data-centre GPU, not data for a product.")
    R.figure("fig_stack.png", "Layers of the GPU stack model (half unit cell, not to scale)", 13.2)
    R.table("Default stack parameters", ["Item", "Value"], [
        ["Die", "Silicon, 0.75 mm thick, 800 mm² heated area"],
        ["Power", "150 W idle, 700 W bursts (square waves, steps or scaled traces)"],
        ["Thermal interface material (TIM)", "50 µm, k = 5 W m⁻¹ K⁻¹"],
        ["Buffer layer", "0.5–2 mm (default 1 mm); copper fins at pitch 0.3 mm with fin fraction 0.15–0.5; PCM, copper or none"],
        ["Lid", "Copper, 1 mm"],
        ["Cold plate", "Effective h<sub>eff</sub> = 10⁴–10⁵ W m⁻² K⁻¹ to coolant at 35 °C"],
        ["Periodic steady state", "Start at steady state for the mean power; cycle until successive peaks differ by less than 0.05 K"],
    ], [5.2, 10.6], size=10)
    R.h2("Baselines and metric")
    R.para("Every PCM buffer is compared with the same stack in which the buffer is replaced by equal-volume copper, equal-mass copper or "
           "nothing, so the comparison is on equal terms. The metric is the change in peak junction temperature at periodic steady state,")
    R.equation(r"\Delta T_{peak}=T_{peak}^{\,PCM}-T_{peak}^{\,Cu}")
    R.para("where a positive value means the PCM option is hotter than the baseline. Further outputs are the melt fraction, the time "
           "above a temperature limit and a rainflow count of temperature cycles (ASTM E1049 three-point method).")
    R.h2("Coolant channel, slurry and loop")
    R.para("The cold plate is 50 rectangular channels (0.3 × 2 mm, 28 mm long) split into segments along the flow. Each segment is a "
           "one-dimensional energy balance coupled to a 2D stack, and the coolant is advected upwind and implicitly, so the coupled energy "
           "balance is exact to round-off. Friction factor and Nusselt number are the laminar rectangular-duct values of Shah and London "
           "[@shah]. Water at 1.5 L min<sup>−1</sup> gives a Reynolds number of about 490 and <i>h</i><sub>eff</sub> ≈ 4.6 × 10<sup>4</sup> W m<sup>−2</sup> K<sup>−1</sup> per unit die area.")
    R.para("The slurry has volume-averaged density, mass-averaged specific heat, Maxwell–Eucken conductivity and Thomas viscosity [@thomas]. Inside its "
           "melting band the specific heat gains an apparent latent term:")
    R.equation(r"c_{p,app}=c_p+\frac{\eta\,w_p\,L_p}{T_l-T_s}")
    R.para("where <i>w</i><sub>p</sub> is the particle mass fraction, <i>L</i><sub>p</sub> the particle latent heat and <i>η</i> the fraction of it absorbed during the "
           "few milliseconds the coolant spends in the plate. The Nusselt number is multiplied by an enhancement factor <i>F</i><sub>Nu</sub>, and the slurry flow "
           "is solved so that its pumping power equals that of water. Particles are microcapsules with an RT35HC core (85 wt %) and an assumed "
           "shell of 1100 kg m<sup>−3</sup>, giving <i>L</i><sub>p</sub> = 178.5 kJ kg<sup>−1</sup>.")
    R.para("The loop model follows the path cold plate → hot pipe → reservoir → heat exchanger → cold pipe → cold-plate inlet. Pipes hold 0.1 L, the "
           "mixed reservoir 0.5 L (optionally with 40 vol % RT44HC capsules exchanging heat through a conductance <i>UA</i>), and the heat exchanger is "
           "an effectiveness–NTU model (<i>ε</i> = 0.7) to facility water at 30 °C. All energy flows are bookkept against the total stored energy of the solids, coolant and PCM.")
    R.h2("Workloads")
    R.para("Three kinds of load are used: square waves of burst period 1–300 s and duty 0.1–0.6; steps, for job-scale changes; and recorded "
           "<i>nvidia-smi</i> power traces. A recorded trace keeps its shape only: its low and high percentiles are mapped to the idle and burst power "
           "(150 and 700 W), so a 52 W laptop trace can drive the data-centre stack.")
    R.h2("Flow chart of a study")
    R.para("Figure 2.3 shows what happens from choosing a placement to reading the result. Each comparison needs about four periodic runs "
           "(buffer, equal-volume copper, equal-mass copper, no buffer) and takes about 2 s; sweeps run them in parallel.")
    R.figure("fig_flow.png", "Flow chart of one PCM-versus-baseline comparison", 10.5)

    # ---------------------------------------------------------------- Chapter 3
    R.chapter("Implementation Details", "This chapter explains how the simulator was built, the materials and test set-up used, and the checks run with every change.")
    R.h2("Approach")
    R.para("The simulator is written in Python with NumPy and SciPy [@numpy], [@scipy] (sparse linear algebra), Matplotlib for figures and pytest for "
           "tests. The solver code is about 2,650 lines in 14 modules under <i>src/pcmsim/</i>; the dashboard adds about 740 lines. Everything "
           "runs on the CPU, and parameter sweeps use all cores. Notebooks are used for exploration only. Scripts for each validation and "
           "study are in <i>scripts/</i>, sweep definitions in <i>configs/</i> (YAML), and inputs in <i>data/</i>.")
    R.h2("Solver implementation")
    R.para("The grid is rectilinear and cell-centred, indexed [<i>j</i>, <i>i</i>] with <i>j</i> along <i>y</i>. The model is a cross-section with a finite depth out of the plane, so powers are in "
           "watts and volumes in cubic metres. A <i>Model</i> holds the grid, its boundary conditions and heat sources. A boundary can be a prescribed "
           "flux or a Robin condition <i>h</i>(<i>T</i> − <i>T</i><sub>coolant</sub>) on part of a side; unset parts are adiabatic. A heat source delivers a "
           "time-dependent total power over a span of one side. The time loop never steps across a breakpoint of the workload, so square-wave "
           "edges are resolved exactly. Each step assembles one sparse matrix and solves it, repeating the Voller–Swaminathan iteration until "
           "the enthalpy changes are small, and the energy residual is stored with the history.")
    R.h2("Materials")
    R.para("All materials are rows of a single table (<i>data/materials/properties.csv</i>) with density, specific heats, conductivities, latent heat, melting range, "
           "supercooling, a status flag (datasheet, measured, handbook or placeholder) and the source. The PCMs used in the studies come from "
           "manufacturer datasheets [@rubi] or measurements [@maiorine]; copper, silicon and aluminium are handbook values [@incropera]. The datasheet “heat storage capacity” "
           "contains 15 K of sensible heat, so the latent heat used is <i>L</i> = capacity − <i>c</i><sub>p</sub> × 15 K (for RT70HC, 260 − 30 = 230 kJ kg<sup>−1</sup>). "
           "Entries marked placeholder (generic paraffins, gallium, neopentyl glycol) are kept for tests only.")
    rows = []
    with open(ROOT / "data/materials/properties.csv") as f:
        rd = {r["name"]: r for r in csv.DictReader(f)}
    for key, label in (("rt35hc", "Rubitherm RT35HC"), ("rt44hc", "Rubitherm RT44HC"), ("rt55", "Rubitherm RT55"), ("rt70hc", "Rubitherm RT70HC"),
                       ("fields_metal", "Field’s metal"), ("hexadecane", "Hexadecane")):
        r = rd[key]
        rows.append([label, f"{float(r['rho']):.0f}", f"{float(r['k_s']):g}", f"{float(r['L'])/1000:.1f}", f"{float(r['T_s']):g}–{float(r['T_l']):g}", r["status"]])
    R.table("PCMs used in the studies (from the materials table)", ["Material", "ρ (kg m⁻³)", "k solid (W m⁻¹ K⁻¹)", "L (kJ kg⁻¹)", "Melting range (°C)", "Status"],
            rows, [4.0, 2.2, 2.9, 2.2, 2.8, 2.0], size=9.5, align="lcccc" + "c")
    R.h2("Study tooling")
    R.para("<i>study.run_periodic</i> starts from the steady state at the mean power and cycles until peaks settle; <i>compare_with_copper</i> returns the buffer and the three baselines. "
           "<i>sweep.py</i> reads a YAML file with the stack, buffer, workload and a <i>sweep</i> section; the full product of the listed values is run in parallel and written to a CSV. "
           "The main map (<i>configs/n1_tm_map.yaml</i>) runs 720 points: four cold-plate coefficients × four burst periods × three duties × three fin fractions × five melting "
           "points; a second map with real materials runs 432 points. <i>design.melting_window</i> gives a one-dimensional estimate of the usable melting-point range "
           "(refreeze at idle, clamp below the throttle limit while melting, and actually reach melting in a long burst), which the 2D runs then check.")
    R.h2("Real-GPU test bed")
    R.para("To test the model at data-centre-like heat flux we recorded a laptop GPU (GTX 1650 Mobile, TU117 die of about 200 mm²) running a small language model "
           "(Qwen2.5-0.5B, Q4_K_M, on a CUDA build of llama.cpp) in bursts. The schedule was 60 s idle, bursts of 10, 10, 10, 30, 30 and 60 s, then 240 s on and 240 s off. Power and "
           "temperature were logged every 100 ms with <i>nvidia-smi</i>, on AC power because the driver caps the card at 10 W on battery. The trace has 8,115 samples, 1–52 W, "
           "39–61 °C and a peak flux of about 25 W cm<sup>−2</sup>, six times the highest flux of the experimental dataset used in Chapter 4.")
    R.figure("fig_trace.png", "Recorded GTX 1650 power and temperature under local-LLM bursts", 14.0)
    R.para("The die, thermal grease and copper contact block use the same stack model (<i>laptop.py</i>); everything beyond the block (heat pipes, fins, fan) is a fitted lumped heat-sink node with "
           "heat capacity <i>C</i><sub>s</sub> and resistance <i>R</i><sub>s</sub> to ambient, and optionally a slower second node for the chassis.")
    R.h2("Automated tests")
    R.para("Every solver change must keep the test suite passing. The suite has 69 tests; all pass when the Oelkers dataset is present, and one is skipped in a fresh checkout without it "
           "(68 passed, 1 skipped when run for this report).")
    R.table("What the test files check", ["Test file(s)", "Check"], [
        ["test_stefan", "Two-phase Stefan problem against the Neumann solution [@alex]: melt front within 2 %, liquid temperatures within 0.15 K"],
        ["test_steady_conduction, test_cases_design", "Si / TIM / Cu stack equals the series-resistance value to 10⁻³ K, also with contact resistances"],
        ["test_energy_balance", "Relative energy residual about 10⁻¹¹ over repeated melting and freezing"],
        ["test_supercooling, test_anisotropy", "Nucleation behaviour; direction-dependent conductivity"],
        ["test_materials, test_workloads_metrics", "Property table and composite models; traces, peaks, rainflow"],
        ["test_coolant, test_loop, test_laptop", "Channel and slurry model, loop energy bookkeeping, laptop model"],
        ["test_singh2021, test_oelkers2026, test_app_state", "Benchmark cases; dashboard state"],
    ], [5.4, 10.4], size=9.5)
    R.h2("Dashboard")
    R.para("An offline dashboard (NiceGUI, started with <i>python -m pcmsim.app</i>) shows a case tree, properties, and Temperature, Liquid-fraction, 3D, Mesh and Compare tabs with playback, "
           "charts and a dark mode. It follows the layout of the design mockup. Not yet done: bundled fonts, a menu bar, saved cases and exports; trace upload is untested.")

    # ---------------------------------------------------------------- Chapter 4
    R.chapter("Results and Discussion", "This chapter first shows that the model can be trusted, then gives the results for each placement of latent heat and discusses what they mean.")
    R.h2("Verification and validation")
    R.para("Trust in the model is built at four levels, from exact solutions to a real GPU (Table 4.1). Figure 4.1 collects the main validation plots.")
    R.table("Levels of verification and validation", ["Level", "Reference", "Result"], [
        ["1. Analytic", "Stefan problem; steady conduction; energy balance", "Front within 2 %; 10⁻³ K; residual about 10⁻¹¹"],
        ["2. Code-to-code", "Singh et al. 2021, Figs. 9 and 11 (90 digitized points) [@singh]", "Mean difference 0.17 °C and 0.22 °C; max 0.90 °C"],
        ["2b. Closed form", "Hoe et al. 2022 optimum metal fraction [@hoe]", "Rate-limited case confirmed (< 0.06 K); other regimes differ"],
        ["3. Experiment", "Oelkers et al. 2026 thermal impedance [@oedata]", "Blind peaks within 8–17 %, timing 10–25 % (q ≥ 1.28 W cm⁻²), one fitted parameter"],
        ["4. Real GPU", "GTX 1650 Mobile under local-LLM bursts", "Blind 240 s burst: 2.2 K RMS, peak 61.3 vs 61.1 °C"],
    ], [2.8, 6.6, 6.4], size=9.5)
    R.figure("fig_validation.png", "Validation. (a) Maximum base temperature against Singh et al. (90 digitized points). (b) Peak suppression of thermal impedance by melting, Oelkers dataset; the 4.25 W cm⁻² case sets the one fitted parameter. (c) GTX 1650 temperature; the two-node model is fitted left of the dashed line and predicts the 240 s burst", 15.5)
    R.h3("Analytic checks")
    R.para("For the two-phase Stefan problem the melt front is within 2 % of the Neumann solution and liquid temperatures within 0.15 K. Steady conduction through the Si/TIM/Cu stack matches the "
           "series-resistance value to 10<sup>−3</sup> K, and the energy residual stays at about 10<sup>−11</sup> over repeated melting and freezing. These checks run with every code change.")
    R.h3("Code-to-code: Singh et al. 2021")
    R.para("We rebuilt the 2D conduction-only PCM/copper heat sink of Singh et al. [@singh] (n-eicosane, ten ON/OFF cycles, three layer heights, PCM fractions 0.01–0.9) and compared the maximum base temperature "
           "with their Figs. 9 and 11, digitized from the published images by pixel analysis (about ±0.2 °C). The ambient (27 °C) is not stated in the paper; the match supports it.")
    R.table("Comparison with the digitized figures of Singh et al.", ["Figure", "Points", "Mean abs. difference", "Maximum", "Mean signed"], [
        ["Fig. 9 (three on-times, three heights)", "54", "0.17 °C", "0.90 °C (2 s, 5 mm, φ 0.9)", "+0.15 °C"],
        ["Fig. 11 (75 % and 50 % off-time)", "36", "0.22 °C", "0.89 °C (50 %, 10 mm, φ 0.9)", "+0.04 °C"],
    ], [5.0, 1.6, 3.2, 3.8, 2.2], size=9.5, align="lcccc")
    R.para("The trends are reproduced: the optimum PCM fraction is about 0.5 for 10 s pulses, moves to more metal for short pulses and tall layers, and copper alone becomes optimal when the off-time is halved. "
           "The legend labels AR 1:10 and 2:5 appear interchanged relative to their Fig. 9, so curves were matched by value.")
    R.h3("Closed-form optimum: Hoe et al. 2022")
    R.para("Hoe et al. [@hoe] give the metal fraction that minimises the heated-face temperature at a time <i>t</i>′ for a single melt under constant flux: the lower of a rate-limited value "
           "(<i>k</i><sub>m</sub> − 2<i>k</i><sub>p</sub>)/(2(<i>k</i><sub>m</sub> − <i>k</i><sub>p</sub>)) and a volume-limited value. With their materials (octadecane/AlSi12, 5 mm, 7.3 W cm<sup>−2</sup>), our solver confirms the rate-limited optimum to within one grid step and 0.06 K. "
           "In the volume-limited regime the true optimum has 0.07–0.09 more metal and the formula’s choice is 0.8–5.9 K hotter, because the sensible heat it neglects delays exhaustion of the PCM.")
    R.table("Single melt, Hoe et al. materials (our solver, 0.025 steps)", ["t′ (s)", "Hoe optimum", "Our optimum", "T at ours / at Hoe’s (°C)"], [
        ["2", "0.499", "0.525", "30.82 / 30.82"], ["4", "0.499", "0.525", "33.38 / 33.40"], ["6", "0.497", "0.525", "35.72 / 35.78"],
        ["8", "0.329", "0.400", "38.85 / 39.68"], ["10", "0.161", "0.250", "44.63 / 50.51"],
    ], [2.4, 3.6, 3.6, 6.2], size=9.5, align="cccc")
    R.para("Under repeated pulses (Singh’s cases) the formula’s PCM fraction of 0.5 holds while the PCM fully refreezes (within 1 K of the cyclic optimum). Once the off-time is cut to 75 % or 50 %, the optimum moves to 15 % PCM and then to copper alone, "
           "and the single-melt choice costs 1.1–3.9 K and 4.1–7.6 K. A design rule for bursty loads must therefore carry the refreeze time.")
    R.figure("fig_hoe2022_check.png", "(a) Single melt: heated-face temperature against metal fraction and the closed-form optimum (triangles). (b) Ten pulses: the cyclic optimum leaves 0.5 as the off-time shrinks", 13.2)
    R.h3("Experiment: Oelkers et al. 2026")
    R.para("The open dataset [@oedata] gives measured thermal impedance <i>Z</i><sub>th</sub>(<i>t</i>) of a micro-skived copper heat spreader filled with hexadecane under a power step, with a no-melting reference and melting cases at 0.43–4.25 W cm<sup>−2</sup> "
           "(HeatFlux series) and cold-side temperatures of 3.4–20.1 °C (ColdSideTemperature series). Geometry follows [@oelkers25]. Two stack resistances are fitted on the no-melting reference only; a lumped 3 J K<sup>−1</sup> for the heater, "
           "spacer and housing is taken from [@oelkers]; and one effective fin–PCM contact resistance, <i>r</i><sub>c</sub> = 2 × 10<sup>−3</sup> K m² W<sup>−1</sup>, is fitted on a single melting case (4.25 W cm<sup>−2</sup>). Everything else is predicted.")
    R.table("Oelkers validation: blind predictions", ["Series", "Mean RMS error of Z_th", "Peak suppression", "Peak time"], [
        ["HeatFlux, 0.43–4.25 W cm⁻² (cold side 17.1 °C)", "0.075 K W⁻¹", "Within 8 % for 2.1–4.25; 17 % at 1.28; 25–68 % over at 0.43–0.85 W cm⁻²", "Within 10–25 % for q ≥ 1.28 W cm⁻²"],
        ["ColdSideTemperature, 3.4–20.1 °C", "0.055 K W⁻¹", "No melting correctly predicted at ≤ 5.3 and ≥ 18.1 °C; measured suppression still smaller", "n/a"],
    ], [4.6, 3.0, 5.4, 2.8], size=9.5, align="lcll")
    R.para("Without <i>r</i><sub>c</sub> the model overpredicts the melt-driven suppression by 40–60 % and predicts it about twice too early. The fitted <i>r</i><sub>c</sub> is large (about 50 µm of air) and should be read as an effective lump for slow heat entry into the PCM, "
           "plausibly shrinkage voids when hexadecane freezes (about 10 % volume), not as a contact property. The low-flux cases remain overpredicted.")
    R.h3("Real GPU: GTX 1650 under local-LLM bursts")
    R.para("The stack model is fitted on the bursts before the 240 s one; the 240 s burst and cool-down are then predicted blind (Table 4.5). Fast bursts are captured within about 1 K. The two-node model gets the peak but cools 5 K too far afterwards, "
           "and the whole-trace fit drives the ambient temperature to its bound, because it is absorbing the unreported fan curve. The heat-sink side is therefore a fitted lump, not a validated model.")
    R.table("GTX 1650 test: fit and blind prediction", ["Model", "RMS fit (K)", "RMS blind (K)", "240 s peak, measured 61.1 °C"], [
        ["One heat-sink node", "0.81", "3.1", "57.4 °C"], ["Two nodes", "0.71", "2.2", "61.3 °C"], ["Two nodes, fit on whole trace (not blind)", "1.0", "0.9", "61.4 °C"],
    ], [6.4, 2.6, 2.8, 4.0], size=9.5, align="lccc")

    R.h2("A PCM layer in the heat path")
    R.para("Figure 4.3 maps the best finned-PCM layer (1 mm, best of five melting points 45–85 °C and three copper fin fractions 0.15–0.5) against 1 mm of copper, over cold-plate coefficients 10<sup>4</sup>–10<sup>5</sup> W m<sup>−2</sup> K<sup>−1</sup>, "
           "burst periods 1–300 s and duties 0.1–0.6 (720 runs to periodic steady state). <b>The PCM layer is hotter than equal-volume copper at all 48 conditions</b>, by 2.0–9.2 K (Table 4.6).")
    R.figure("fig_n1_map.png", "Best finned PCM layer minus equal-volume copper, peak junction temperature at periodic steady state (RT70HC properties, melting point shifted). Positive (red) means copper is cooler", 15.5)
    R.table("PCM layer minus equal-volume copper by cold-plate coefficient", ["h_eff (W m⁻² K⁻¹)", "ΔT_peak range (K)", "Copper-stack peak range (°C)"], [
        ["1 × 10⁴", "+2.0 to +9.2", "77 to 139"], ["2 × 10⁴", "+4.2 to +9.1", "65 to 96"],
        ["5 × 10⁴", "+5.6 to +9.1", "58 to 69"], ["1 × 10⁵", "+6.7 to +9.1", "56 to 61"],
    ], [4.4, 5.2, 6.2], size=10, align="ccc")
    R.para("Three features explain the result. First, the best fin fraction is always the largest one tried (0.5): the optimiser moves toward copper. Second, for periods of 60 s and longer the PCM melts fully in each burst and then only adds resistance, so the penalty saturates at about 9.1 K, "
           "the steady-state conduction penalty of the layer. Third, at 1 s the latent capacity is barely reached through the paraffin. The smallest penalty (2.0 K) occurs where the copper stack already peaks at 116 °C, beyond any throttling limit. "
           "Against equal-<i>mass</i> copper, which is about half as thick, the PCM wins only at 10<sup>4</sup> W m<sup>−2</sup> K<sup>−1</sup> (by up to 2.4 K), again in that throttled regime.")
    R.para("With real materials at their own melting points, RT55 and RT70HC layers of 0.5–2 mm lose to equal-volume copper by 9–28 K at every condition. Field’s metal, whose conductivity (19.6 W m<sup>−1</sup> K<sup>−1</sup>) is two orders above paraffin, "
           "is the only buffer that ever wins: by 1.6–1.7 K at 2 × 10<sup>4</sup> W m<sup>−2</sup> K<sup>−1</sup> in 2 of 144 cases (0.5 mm at 1 s and 30 % duty; 2 mm at 10 s and 10 % duty), and it loses by up to 12 K elsewhere.")

    R.h2("Latent heat in the coolant")
    R.para("A slurry in the cold plate spends milliseconds in the channel, so for bursts of a second or longer it acts as a coolant with a larger heat capacity, not as a transient buffer. At equal pumping power and without heat-transfer enhancement (<i>F</i><sub>Nu</sub> = 1) "
           "it is 0.03–4.8 K hotter than water, and worse at higher particle fraction because viscosity cuts the flow. It breaks even at <i>F</i><sub>Nu</sub> = 1.0–1.3 and wins by 4–10 K at <i>F</i><sub>Nu</sub> = 2. "
           "The outcome therefore rests on near-wall melting enhancement, for which no validated correlation exists in straight rectangular microchannels; an apparent-heat-capacity estimate gives about 1.0–1.1 at GPU heat flux, i.e. break-even at best. "
           "Mixing-enhanced channels, with about 3.8 times the straight-channel <i>h</i> [@dave], are where a slurry could pay off.")
    R.para("In the loop, a 0.5 L reservoir with 40 vol % RT44HC capsules (0.26 kg, 58 kJ latent) lowers the burst peak by at most 1.8 K, and only for 300–1200 s periods; at 10–60 s nothing in the loop helps, because the coolant inlet swings by less than 1.5 K. "
           "Its real benefit is time: after a 150 → 700 W step the junction stays more than 1 K below its steady peak for 618 s instead of 155 s with water. A slurry throughout the loop is worse than water in every case (+0.6 to +1.7 K).")
    R.figure("fig_coolant_loop_trace.png", "(a) Nusselt enhancement a slurry needs to match water at equal pumping power. (b) Peak change from storage in a 35 °C coolant loop, 150/700 W square waves. (c) The measured GTX 1650 LLM trace scaled to 150–700 W: peak junction temperature against 1 mm copper for each buffer", 15.5)

    R.h2("A measured AI workload")
    R.para("Scaled to 150–700 W, the recorded LLM trace gives the same verdict as the square-wave map. Every 1 mm paraffin layer, whatever its melting point, is 17.8–19.1 K hotter than 1 mm of copper, and Field’s metal 5.9 K hotter, at 2 × 10<sup>4</sup>–10<sup>5</sup> W m<sup>−2</sup> K<sup>−1</sup>. "
           "Removing the copper layer altogether is 0.8–1.9 K better still: at these time scales the copper’s heat capacity does not repay its resistance.")
    R.table("Measured LLM trace scaled to 150–700 W: peak junction temperature (°C)", ["Buffer (1 mm, 30 % Cu fins unless noted)", "h = 2 × 10⁴", "h = 5 × 10⁴", "h = 10⁵"], [
        ["No buffer", "88.3", "65.6", "57.7"], ["Copper, 1 mm", "89.1", "67.2", "59.6"], ["Field’s metal", "95.0", "73.1", "65.4"],
        ["RT70HC-class, T_m = 55 °C", "108.0", "85.4", "78.4"], ["RT70HC-class, T_m = 85 °C", "107.6", "86.2", "78.6"],
    ], [7.2, 2.9, 2.9, 2.8], size=10, align="lccc")
    R.para("On the laptop itself (fitted two-node model, measured power) a 1 mm finned RT44HC-class layer under the copper block raises the peak by 8.2 K, while 10–30 g of paraffin coupled to the heat-sink node (<i>UA</i> = 2 W K<sup>−1</sup>, assumed) lowers it by 2.4–2.9 K, "
           "but only when its melting point sits at the heat-sink temperature (46 °C), not near the die temperature; 3–6 K away the benefit falls below 1.7 K.")

    R.h2("Summary of placements")
    R.table("Where the latent heat goes: change in peak junction temperature against the matching baseline (negative = cooler)", ["Placement (baseline)", "ΔT_peak (K)"], [
        ["Paraffin layer, best T_m 45–85 °C, fins 0.15–0.5 (equal-volume Cu), 48 conditions", "+2.0 to +9.2; at least +4.2 for h ≥ 2 × 10⁴"],
        ["RT55 / RT70HC layer, 0.5–2 mm (equal-volume Cu)", "+9 to +28"],
        ["Field’s metal layer, 0.5–2 mm (equal-volume Cu)", "−1.7 (2 of 144 cases) to +12"],
        ["Slurry cold plate, F_Nu = 1 (water, equal pumping power)", "+0.03 to +4.8"],
        ["Slurry cold plate, F_Nu = 2 (water, equal pumping power)", "−4.3 to −9.9"],
        ["PCM tank in the loop (water loop)", "−1.8 at best (300–1200 s periods); 0 at 10–60 s"],
        ["Measured LLM trace at 700 W, 1 mm layer (1 mm Cu): paraffin / Field’s metal", "+17.8 to +19.1 / +5.9"],
        ["Laptop: PCM on heat sink at T_m = sink T (bare heat sink)", "−2.4 to −2.9"],
        ["Laptop: PCM layer under the block (bare)", "+8.2"],
    ], [10.6, 5.2], size=9.5, align="lc")
    R.h2("Discussion and limitations")
    R.para("The results support a simple rule: <b>in a liquid-cooled GPU stack, latent heat should not sit in series with the die.</b> A cold plate removes heat through a few tens of milli-kelvin per watt, and any layer that adds that much resistance costs more than its latent heat can buy back, "
           "because the bursts that matter either melt the PCM completely (long bursts) or reach it too slowly (short bursts). Only a metal with liquid-metal-class conductivity, and only in a narrow window, breaks even. Latent heat is useful where temperature is set by a capacity rather than a resistance: "
           "on the heat sink of an air-cooled device, or in the coolant inventory for job-scale (minutes) power steps. There the melting point must match the local temperature of that node, not the junction temperature, which is a different design target from the one usually optimised. "
           "For slurries the question reduces to one number, the near-wall Nusselt enhancement, which should be measured in GPU-like channels before slurries are pursued.")
    R.para("<b>Limitations.</b> The model is 2D and conduction-only (justified for finned composites; convection in liquid paraffin is ignored, which favours the paraffin). Volume change and degradation are not included, and including them would only widen the PCM penalty. "
           "The stack dimensions are assumptions, not data for a product. The slurry Nusselt enhancement, the loop capsule <i>UA</i> and the laptop heat-sink PCM coupling are assumed. The Oelkers validation needed one fitted effective resistance, "
           "and the laptop heat-sink side is a fitted lump. The workload is one LLM inference trace scaled to 700 W, not a training trace from a data-centre GPU. Citations in this report are checked at abstract level only.")

    # ---------------------------------------------------------------- Chapter 5
    R.chapter("Conclusion and Future Scope", "This chapter sums up the work and its use, and lists what can be done next.")
    R.h2("Key findings")
    R.para("The project met its objectives. An open, verified 2D enthalpy solver was built, coupled to a channel model and a loop model, and validated at four levels from the Stefan solution to a real GPU. With it, three places for latent heat in a liquid-cooled GPU stack were compared with copper and water on equal terms:")
    R.bullets([
        "A PCM layer in the heat path lost to equal-volume copper at all 48 cold-plate conditions (by 2–9 K at the best melting point and fin fraction) and by 18–19 K on a measured LLM trace scaled to 700 W; only Field’s metal won, by up to 1.7 K in 2 of 144 cases.",
        "A slurry coolant needs a near-wall Nusselt enhancement of 1.0–1.3 just to break even at equal pumping power.",
        "A PCM tank in the loop trims peaks by at most 1.8 K but delays the full temperature rise after a power step by about four times (618 s against 155 s).",
        "The closed-form single-melt optimum of the literature fails once the PCM does not fully refreeze between pulses, so a design rule for bursty loads must carry the off-time.",
    ])
    R.h2("Real-world relevance")
    R.para("The useful design target is the temperature of the node where storage sits, not the junction. For liquid-cooled data-centre GPUs this points away from PCM layers under the lid and towards coolant inventory and heat-sink-side storage, with melting points matched to those nodes. "
           "The simulator, its tests, the traces and every input to the figures are in one repository, so the studies can be repeated, extended with other materials or stacks, and explored in the offline dashboard.")
    R.h2("Future scope")
    R.bullets([
        "Measure the near-wall Nusselt enhancement of a phase-change slurry in straight, GPU-like microchannels, the one number on which the slurry result rests.",
        "Run the studies on a data-centre training trace instead of one laptop inference trace.",
        "Carry out a heat-sink-side PCM experiment on the laptop test bed, with a recorded fan speed, to validate the heat-sink-side result.",
        "Add convection in liquid PCM, volume change and degradation, and extend the model to three dimensions.",
        "Finish the dashboard, complete the team review of the paper and submit it to a conference.",
    ])

# ------------------------------------------------------------------------------------------ build and page pass
def build(toc):
    R = Report(toc)
    R.front()
    R.new_section(SHORT, "body", fmt="decimal", start=1)
    # first body paragraph of section is added by chapter(); remove the empty first paragraph issue handled by page_break
    body(R)
    R.references()
    R.d.save(OUT)
    return R

def page_numbers():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", d, str(OUT)], check=True, capture_output=True)
        pdf = Path(d, OUT.stem + ".pdf")
        n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout).group(1))
        pages = {}
        for i in range(1, n + 1):
            txt = subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
            for c in range(1, 6):
                if re.search(rf"^\s*CHAPTER {c}\s*$", txt, re.M) and c not in pages: pages[c] = i
            if re.search(r"^\s*REFERENCES\s*$", txt, re.M) and "ref" not in pages: pages["ref"] = i
        first = pages[1]
        return {k: v - first + 1 for k, v in pages.items()}, n

if __name__ == "__main__":
    build({})
    toc, n = page_numbers()
    build(toc)
    toc2, n2 = page_numbers()
    assert toc == toc2, (toc, toc2)
    print("pages", n2, "toc", toc2, "cites", len(cite_order))
