import base64
import json
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.shared import Inches, Mm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.report_data import (
    ABBREVIATIONS,
    ASSETS,
    UNIVERSITY_INFO,
    read_snippet,
)

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
RAW_LGU_LOGO = Path(
    r"C:/Users/ssk/.gemini/antigravity/brain/a926aa38-a5f2-4f3e-990a-7e1463ed5876/.user_uploaded/media_1796844480997_5e42f6ec.jpg"
)
LGU_LOGO_PNG = ASSETS / "lgu_logo.png"
OUT_DOCX = ROOT / "docs" / "Indigo_ATS_Project_Documentation_LGU.docx"
OUT_PDF = ROOT / "docs" / "Indigo_ATS_Project_Documentation_LGU.pdf"


def ensure_lgu_logo_png() -> Path:
    ASSETS.mkdir(parents=True, exist_ok=True)
    if RAW_LGU_LOGO.exists():
        b64 = base64.b64encode(RAW_LGU_LOGO.read_bytes()).decode("ascii")
        html_tmp = ASSETS / "_lgu_logo_tmp.html"
        html_tmp.write_text(
            f'<!doctype html><html><body style="margin:0;background:#fff;display:flex;align-items:center;justify-content:center;width:260px;height:260px;">'
            f'<img src="data:image/jpeg;base64,{b64}" style="width:246px;height:246px;object-fit:contain;"/>'
            f"</body></html>",
            encoding="utf-8",
        )
        subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--window-size=260,260",
                f"--screenshot={LGU_LOGO_PNG}",
                html_tmp.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        html_tmp.unlink(missing_ok=True)
    return LGU_LOGO_PNG


def img_data_uri(path: Path) -> str:
    if not path.exists():
        return ""
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


class DualReportBuilder:
    """Builds synchronized editable .docx and A4 print-ready .pdf reports."""

    def __init__(self) -> None:
        self.lgu_logo = ensure_lgu_logo_png()
        self.doc = Document()
        self.html_parts: List[str] = []
        self.figures: List[Tuple[str, str]] = []
        self.tables: List[Tuple[str, str]] = []
        self.toc_entries: List[Tuple[str, str]] = []
        self._fig_counter = 0
        self._tbl_counter = 0
        self._configure_docx()

    def _configure_docx(self) -> None:
        sec = self.doc.sections[0]
        sec.page_width = Mm(210)
        sec.page_height = Mm(297)
        sec.top_margin = Inches(1.05)
        sec.bottom_margin = Inches(0.8)
        sec.left_margin = Inches(0.85)
        sec.right_margin = Inches(0.85)
        sec.different_first_page_header_footer = True

        # Page border
        pg_borders = parse_xml(
            f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
            '<w:top w:val="single" w:sz="8" w:space="18" w:color="1E3A5F"/>'
            '<w:left w:val="single" w:sz="8" w:space="18" w:color="1E3A5F"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="18" w:color="1E3A5F"/>'
            '<w:right w:val="single" w:sz="8" w:space="18" w:color="1E3A5F"/>'
            "</w:pgBorders>"
        )
        sec._sectPr.append(pg_borders)

        # Header (Pages 2+): LGU Logo on left + University Name & Department Name (matching reference image)
        header = sec.header
        hp = header.paragraphs[0]
        hp.paragraph_format.space_after = Pt(0)
        htbl = header.add_table(rows=1, cols=2, width=Inches(6.6))
        htbl.alignment = WD_TABLE_ALIGNMENT.LEFT
        # Remove table borders
        tbl_pr = htbl._tbl.tblPr
        tbl_borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:right w:val="none"/>'
            '<w:insideH w:val="none"/><w:insideV w:val="none"/>'
            '<w:bottom w:val="single" w:sz="6" w:space="4" w:color="CBD5E1"/>'
            "</w:tblBorders>"
        )
        tbl_pr.append(tbl_borders)

        c0 = htbl.cell(0, 0)
        c0.width = Inches(0.65)
        p_logo = c0.paragraphs[0]
        p_logo.paragraph_format.space_after = Pt(2)
        if self.lgu_logo.exists():
            p_logo.add_run().add_picture(str(self.lgu_logo), width=Inches(0.52))

        c1 = htbl.cell(0, 1)
        c1.width = Inches(5.95)
        p_txt = c1.paragraphs[0]
        p_txt.paragraph_format.space_after = Pt(0)
        p_txt.paragraph_format.line_spacing = 1.05
        r_uni = p_txt.add_run("LAHORE GARRISON UNIVERSITY\n")
        r_uni.font.name = "Times New Roman"
        r_uni.font.size = Pt(11.5)
        r_uni.bold = True
        r_uni.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
        r_dept = p_txt.add_run("Department of Computer Science")
        r_dept.font.name = "Times New Roman"
        r_dept.font.size = Pt(9.5)
        r_dept.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

        # Footer (Pages 2+): Project Name + Page Number
        ftr = sec.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = ftr.add_run("Indigo ATS – Advanced Agent Requirement (Web Development)   |   Page ")
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(9)
        r1.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
        fld = parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w"))
        ftr._p.append(fld)

        style = self.doc.styles["Normal"]
        style.font.name = "Times New Roman"
        style.font.size = Pt(11.5)
        style.paragraph_format.line_spacing = 1.15
        style.paragraph_format.space_after = Pt(5)

    def page_break(self) -> None:
        self.doc.add_page_break()
        self.html_parts.append('<div class="page-break"></div>')

    def h1(self, title: str, add_toc: bool = True) -> None:
        if add_toc:
            self.toc_entries.append(("H1", title))
        p = self.doc.add_heading(level=1)
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(title)
        run.font.name = "Times New Roman"
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x1E, 0x3A, 0x5F)
        self.html_parts.append(f"<h1>{self._esc(title)}</h1>")

    def h2(self, title: str, add_toc: bool = True) -> None:
        if add_toc:
            self.toc_entries.append(("H2", title))
        p = self.doc.add_heading(level=2)
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(title)
        run.font.name = "Times New Roman"
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x31, 0x2E, 0x81)
        self.html_parts.append(f"<h2>{self._esc(title)}</h2>")

    def p(self, text: str, justify: bool = True, bold: bool = False) -> None:
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY if justify else WD_ALIGN_PARAGRAPH.LEFT
        run = para.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(11.5)
        run.bold = bold
        cls = "justify" if justify else "left"
        bopen, bclose = ("<strong>", "</strong>") if bold else ("", "")
        self.html_parts.append(f'<p class="{cls}">{bopen}{self._esc(text)}{bclose}</p>')

    def bullets(self, items: List[str]) -> None:
        self.html_parts.append("<ul>")
        for it in items:
            para = self.doc.add_paragraph(style="List Bullet")
            para.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            r = para.add_run(it)
            r.font.name = "Times New Roman"
            r.font.size = Pt(11.5)
            self.html_parts.append(f"<li>{self._esc(it)}</li>")
        self.html_parts.append("</ul>")

    def code_block(self, file_label: str, code: str) -> None:
        p_lbl = self.doc.add_paragraph()
        p_lbl.paragraph_format.space_after = Pt(2)
        p_lbl.paragraph_format.keep_with_next = True
        rl = p_lbl.add_run(f"Source File: {file_label}")
        rl.font.name = "Times New Roman"
        rl.font.size = Pt(10)
        rl.bold = True

        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = tbl.cell(0, 0)
        cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F1F5F9"/>'))
        cp = cell.paragraphs[0]
        cp.paragraph_format.line_spacing = 1.05
        cp.paragraph_format.space_after = Pt(2)
        rc = cp.add_run(code)
        rc.font.name = "Consolas"
        rc.font.size = Pt(8.5)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(4)

        self.html_parts.append(
            f'<div class="code-title">Source File: {self._esc(file_label)}</div>'
            f'<pre class="code">{self._esc(code)}</pre>'
        )

    def add_table(self, caption: str, headers: List[str], rows: List[List[str]]) -> None:
        self._tbl_counter += 1
        cap_text = f"Table {self._tbl_counter}: {caption}"
        self.tables.append((f"Table {self._tbl_counter}", caption))

        cp = self.doc.add_paragraph()
        cp.paragraph_format.space_before = Pt(6)
        cp.paragraph_format.space_after = Pt(3)
        cp.paragraph_format.keep_with_next = True
        rc = cp.add_run(cap_text)
        rc.font.name = "Times New Roman"
        rc.font.size = Pt(10.5)
        rc.bold = True

        tbl = self.doc.add_table(rows=len(rows) + 1, cols=len(headers))
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

        for c_idx, h in enumerate(headers):
            cell = tbl.cell(0, c_idx)
            cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="1E3A5F"/>'))
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(h)
            r.font.name = "Times New Roman"
            r.font.size = Pt(10)
            r.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        for r_idx, row in enumerate(rows, start=1):
            for c_idx, val in enumerate(row):
                cell = tbl.cell(r_idx, c_idx)
                if r_idx % 2 == 0:
                    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>'))
                p = cell.paragraphs[0]
                p.paragraph_format.space_after = Pt(2)
                r = p.add_run(str(val))
                r.font.name = "Times New Roman"
                r.font.size = Pt(9.5)

        self.doc.add_paragraph().paragraph_format.space_after = Pt(4)

        ths = "".join(f"<th>{self._esc(h)}</th>" for h in headers)
        trs = "".join(
            "<tr>" + "".join(f"<td>{self._esc(str(v))}</td>" for v in row) + "</tr>"
            for row in rows
        )
        self.html_parts.append(
            f'<div class="tbl-cap">{self._esc(cap_text)}</div>'
            f"<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>"
        )

    def add_figure(self, img_path: Path, caption: str, width_in: float = 5.9) -> None:
        self._fig_counter += 1
        cap_text = f"Figure {self._fig_counter}: {caption}"
        self.figures.append((f"Figure {self._fig_counter}", caption))

        if img_path.exists():
            p_img = self.doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(6)
            p_img.paragraph_format.space_after = Pt(3)
            p_img.paragraph_format.keep_with_next = True
            p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_after = Pt(8)
        rc = p_cap.add_run(cap_text)
        rc.font.name = "Times New Roman"
        rc.font.size = Pt(10)
        rc.italic = True
        rc.bold = True

        uri = img_data_uri(img_path)
        self.html_parts.append(
            f'<div class="figure"><img src="{uri}" style="max-width:100%;max-height:390px;" />'
            f'<div class="fig-cap">{self._esc(cap_text)}</div></div>'
        )

    def placeholder_screenshot(self, screen_name: str) -> None:
        txt = f"[SCREENSHOT REQUIRED: {screen_name}]"
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(txt)
        r.font.name = "Times New Roman"
        r.font.size = Pt(10.5)
        r.bold = True
        r.font.color.rgb = RGBColor(0xB4, 0x53, 0x09)
        self.html_parts.append(f'<div class="placeholder">{self._esc(txt)}</div>')

    @staticmethod
    def _esc(s: str) -> str:
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def build(self) -> None:
        self._add_title_page()
        self._add_toc_and_abbreviations()
        self._add_all_chapters_continuous()

        OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
        self.doc.save(str(OUT_DOCX))
        print(f"Saved Word Document -> {OUT_DOCX}")
        self._render_pdf()

    def _add_title_page(self) -> None:
        if self.lgu_logo.exists():
            p0 = self.doc.add_paragraph()
            p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p0.paragraph_format.space_after = Pt(6)
            p0.add_run().add_picture(str(self.lgu_logo), width=Inches(1.55))

        def center_line(text: str, size: float, bold: bool = True, color=(0x0F, 0x17, 0x2A), space: int = 4):
            p = self.doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(space)
            r = p.add_run(text)
            r.font.name = "Times New Roman"
            r.font.size = Pt(size)
            r.bold = bold
            r.font.color.rgb = RGBColor(*color)

        center_line("LAHORE GARRISON UNIVERSITY", 18, True, (0x1E, 0x3A, 0x5F), 2)
        center_line("Department of Computer Science", 13.5, True, (0x47, 0x55, 0x69), 12)
        center_line("____________________________________________________________", 11, False, (0x4F, 0x46, 0xE5), 14)
        center_line(UNIVERSITY_INFO["project_title"], 18, True, (0x1E, 0x1B, 0x4B), 4)
        center_line(UNIVERSITY_INFO["subtitle"], 13, False, (0x33, 0x41, 0x55), 8)
        center_line(f"Course: {UNIVERSITY_INFO['course']}", 12, True, (0x0F, 0x17, 0x2A), 10)

        logo_wf = ASSETS / "fig_9_indigo_logo_wireframe.png"
        if logo_wf.exists():
            pw = self.doc.add_paragraph()
            pw.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pw.paragraph_format.space_after = Pt(10)
            pw.add_run().add_picture(str(logo_wf), width=Inches(3.1))

        center_line(f"Submitted To: {UNIVERSITY_INFO['submitted_to']}", 12.5, True, (0x1E, 0x3A, 0x5F), 8)
        center_line("Submitted By:", 12, True, (0x0F, 0x17, 0x2A), 4)

        tbl = self.doc.add_table(rows=len(UNIVERSITY_INFO["members"]) + 1, cols=3)
        tbl.style = "Table Grid"
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        for ci, h in enumerate(["S.No.", "Student Name", "Roll Number"]):
            c = tbl.cell(0, ci)
            c._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="1E3A5F"/>'))
            r = c.paragraphs[0].add_run(h)
            r.font.name = "Times New Roman"
            r.font.size = Pt(10.5)
            r.bold = True
            r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for ri, row in enumerate(UNIVERSITY_INFO["members"], start=1):
            for ci, v in enumerate(row):
                r = tbl.cell(ri, ci).paragraphs[0].add_run(v)
                r.font.name = "Times New Roman"
                r.font.size = Pt(10.5)

        center_line(f"\nSubmission Date: {UNIVERSITY_INFO['submission_date']}", 12, True, (0x0F, 0x17, 0x2A), 0)

        rows_html = "".join(
            f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in UNIVERSITY_INFO["members"]
        )
        self.html_parts.append(
            f"""<div class="title-page">
              <img src="{img_data_uri(self.lgu_logo)}" style="width:135px;height:135px;object-fit:contain;margin-bottom:8px;"/>
              <div class="tp-uni">LAHORE GARRISON UNIVERSITY</div>
              <div class="tp-dept">Department of Computer Science</div>
              <hr style="border:none;border-top:2px solid #4F46E5;width:72%;margin:14px auto;"/>
              <div class="tp-title">{UNIVERSITY_INFO['project_title']}</div>
              <div class="tp-sub">{UNIVERSITY_INFO['subtitle']}</div>
              <div class="tp-course">Course: {UNIVERSITY_INFO['course']}</div>
              <img src="{img_data_uri(logo_wf)}" style="width:290px;margin:10px auto;display:block;"/>
              <div class="tp-meta"><strong>Submitted To:</strong> {UNIVERSITY_INFO['submitted_to']}</div>
              <div class="tp-meta" style="margin-top:8px;"><strong>Submitted By:</strong></div>
              <table style="width:82%;margin:8px auto;"><thead><tr><th>S.No.</th><th>Student Name</th><th>Roll Number</th></tr></thead><tbody>{rows_html}</tbody></table>
              <div class="tp-meta" style="margin-top:16px;"><strong>Submission Date:</strong> {UNIVERSITY_INFO['submission_date']}</div>
            </div>"""
        )
        self.page_break()

    def _add_toc_and_abbreviations(self) -> None:
        # TABLE OF CONTENTS (styled like reference screenshot)
        p_toc_hdr = self.doc.add_paragraph()
        p_toc_hdr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_toc_hdr.paragraph_format.space_before = Pt(4)
        p_toc_hdr.paragraph_format.space_after = Pt(10)
        rt = p_toc_hdr.add_run("TABLE OF CONTENTS")
        rt.font.name = "Times New Roman"
        rt.font.size = Pt(15)
        rt.bold = True
        rt.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

        p_fld = self.doc.add_paragraph()
        p_fld.paragraph_format.space_after = Pt(6)
        r_hint = p_fld.add_run("(In Microsoft Word, right-click and select 'Update Field' to refresh exact page numbers)")
        r_hint.font.size = Pt(9)
        r_hint.italic = True
        r_hint.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
        p_fld._p.append(parse_xml(r'<w:fldSimple %s w:instr="TOC \o &quot;1-2&quot; \h \z \u"/>' % nsdecls("w")))

        toc_items = [
            ("CHAPTER 1: INTRODUCTION", "1.1 – 1.14", True),
            ("CHAPTER 2: REQUIREMENT ANALYSIS", "FR-01 – FR-20, NFR-01 – NFR-10", True),
            ("CHAPTER 3: SYSTEM ARCHITECTURE AND TECHNOLOGY STACK", "Architecture & Layers", True),
            ("CHAPTER 4: WEBSITE MODULES AND SCREEN DOCUMENTATION", "Screens 00 – 19 & Flowcharts", True),
            ("CHAPTER 5: SIX AI AGENTS AND THEIR WORKING", "6-Agent State Machine", True),
            ("CHAPTER 6: DATASETS AND DATA PREPROCESSING", "232 Resumes & 15 IT JDs", True),
            ("CHAPTER 7: AI/ML MODELS AND ALGORITHMS", "BM25, BGE-M3, RRF, Reranker", True),
            ("CHAPTER 8: DATABASE DESIGN", "22 Tables & ERD", True),
            ("CHAPTER 9: SYSTEM FLOWCHARTS AND WORKFLOWS", "End-to-End Flowcharts", True),
            ("CHAPTER 10: SOURCE CODE DOCUMENTATION", "Verified Code Snippets", True),
            ("CHAPTER 11: USER INTERFACE SCREENSHOTS", "Live Captures & Placeholders", True),
            ("CHAPTER 12: SOFTWARE TESTING AND RESULTS", "11/11 Pytest & IR Ablations", True),
            ("CHAPTER 13: SECURITY AND PRIVACY", "RBAC, Injection & Erasure", True),
            ("CHAPTER 14: CONCLUSION AND FUTURE ENHANCEMENTS", "Summary & Roadmap", True),
            ("REFERENCES & APPENDICES A–H", "IEEE Citations & Reference", True),
        ]

        toc_html_rows = []
        for label, right_txt, is_main in toc_items:
            p_row = self.doc.add_paragraph()
            p_row.paragraph_format.space_after = Pt(3)
            r_l = p_row.add_run(f"{label}  ..................................................  {right_txt}")
            r_l.font.name = "Times New Roman"
            r_l.font.size = Pt(11 if is_main else 10.5)
            r_l.bold = is_main
            toc_html_rows.append(
                f'<div class="toc-row"><span class="toc-lbl">{self._esc(label)}</span>'
                f'<span class="toc-dots"></span>'
                f'<span class="toc-sec">{self._esc(right_txt)}</span></div>'
            )

        self.html_parts.append(
            '<div class="toc-title">TABLE OF CONTENTS</div>' + "".join(toc_html_rows)
        )

        # List of Abbreviations directly below TOC (no extra wasted pages)
        self.h1("List of Abbreviations", add_toc=False)
        self.add_table("List of Abbreviations", ["Abbreviation", "Full Form"], [[a, b] for a, b in ABBREVIATIONS])
        self.page_break()

    def _add_all_chapters_continuous(self) -> None:
        # CHAPTER 1
        self.h1("Chapter 1 – Introduction")
        self.h2("1.1 Introduction to Indigo ATS")
        self.p(
            "Indigo ATS (Advanced Agent Requirement) is an AI-powered, evidence-first Applicant Tracking System built as a modular monolith. "
            "It enables recruiters to create structured job vacancies, ingest multi-format resumes, execute a six-agent retrieval and ranking state machine, "
            "verify every candidate claim against original resume spans, and route consequential hiring actions to an authenticated human Approval Center."
        )
        self.h2("1.2 Background of Applicant Tracking Systems")
        self.p(
            "Traditional Applicant Tracking Systems were designed as digital filing cabinets and Boolean keyword filters. "
            "While they help organize large applicant pools, modern technical hiring requires understanding synonyms, domain context, and verifiable evidence across diverse resume formats."
        )
        self.h2("1.3 Problem Statement")
        self.p(
            "A hiring team receiving hundreds of resumes for a single role faces a dual bottleneck: keyword-only filters discard strong candidates who phrase their experience differently, "
            "whereas sending every resume to a monolithic Large Language Model (LLM) is slow, non-reproducible, expensive, and prone to unsupported claims."
        )
        self.h2("1.4 Existing System")
        self.p(
            "Conventional recruitment portals rely on manual resume screening or basic exact-match keyword searches over raw text strings without layout awareness, skill normalization, or multi-stage ranking."
        )
        self.h2("1.5 Limitations of Existing Recruitment Systems")
        self.bullets([
            "Keyword-only search misses domain synonyms and acronyms (e.g., 'k8s' vs 'Kubernetes').",
            "Black-box scores lack criterion-level weights and verifiable page-level evidence.",
            "No explicit state machine, retry caps, or agent execution traces for auditability.",
            "Lack of human-in-the-loop approval gates and incomplete data erasure across vector stores.",
        ])
        self.h2("1.6 Proposed System")
        self.p(
            "Indigo ATS separates broad hybrid retrieval (BM25 + Dense BGE-M3 + RRF), bounded top-50 cross-encoder reranking (BGE Reranker v2 M3), "
            "deterministic score decomposition, a six-agent explicit state machine, a versioned Model Registry, and an authenticated human Approval Center."
        )
        self.h2("1.7 Project Objectives")
        self.bullets([
            "Ingest PDF, DOCX, and scanned PDF (OCR fallback) resumes with page and character-offset provenance.",
            "Implement BM25, dense vector search, RRF fusion, and bounded cross-encoder reranking as separate measurable modules.",
            "Coordinate six specialised agents via an explicit typed state machine with checkpoints, retry caps, and sanitized traces.",
            "Enforce RBAC, prompt-injection defense, audit logging, verified candidate erasure, and human-only approvals.",
        ])
        self.h2("1.8 Project Scope")
        self.p(
            "The system covers recruiter authentication, job vacancy management, multi-format resume ingestion, ESCO skill normalization, hybrid retrieval, "
            "explainable candidate ranking, human approval workflows, model registry inspection, and offline IR evaluation."
        )
        self.h2("1.9 Target Users")
        self.p(
            "Target users include Recruiters, Approvers, Recruitment Administrators, Project Evaluators, and System Operators under least-privilege Role-Based Access Control (RBAC)."
        )
        self.h2("1.10 Project Significance")
        self.p(
            "Indigo ATS demonstrates that transparent, reproducible, and responsible AI recruitment is achievable offline without sacrificing ranking quality or human accountability."
        )
        self.h2("1.11 Key Features")
        self.bullets([
            "Welcome Page with auto-playing 4-stage pipeline carousel and Light/Dark Indigo Intelligence theme.",
            "Job Analyzer Agent extracting must-have vs preferred requirements with recruiter confirmation gate.",
            "Explanation Drawer with stacked score contribution bar, evidence quotes, and click-to-view source page.",
            "Human-only Approval Center with password re-authentication on adverse decisions and full audit trail.",
        ])
        self.h2("1.12 Expected Outcomes")
        self.p(
            "A complete, offline-runnable ATS achieving >=10% nDCG@10 improvement over the BM25 baseline with 100% evidence span provenance and full test verification."
        )
        self.h2("1.13 Project Limitations")
        self.p(
            "On the current Windows development host without GPU or local Tesseract binaries, dense embeddings, cross-encoder reranking, and OCR run via deterministic local fallbacks "
            "(whereas Docker Compose provides PostgreSQL pgvector and native Tesseract OCR)."
        )
        self.h2("1.14 Future Enhancements")
        self.p(
            "Future enhancements include deploying full GPU transformer weights in production Docker environments, expanding the ESCO skill taxonomy, and integrating interview scheduling."
        )

        # CHAPTER 2 (continuous, no forced page break!)
        self.h1("Chapter 2 – Requirement Analysis")
        self.h2("2.1 Functional Requirements (FR-01 to FR-20)")
        self.add_table(
            "Software Requirements Specification (Functional Requirements)",
            ["ID", "Requirement", "Implemented Module"],
            [
                ["FR-01", "Recruiter registration & login with Argon2 + JWT", "backend/app/api/auth.py, LoginPage.tsx"],
                ["FR-02", "Role-based access control & object ownership", "backend/app/core/security.py"],
                ["FR-03–04", "Job CRUD, archiving, text or file JD ingestion", "backend/app/api/jobs.py, JobsPage.tsx"],
                ["FR-05", "Structured job criteria extraction & confirmation", "agents/job_analyzer.py, JobEditorPage.tsx"],
                ["FR-06–08", "PDF, DOCX, and scanned PDF (OCR) resume ingestion", "ai_engine/parsing/document_parser.py"],
                ["FR-09–11", "Sectioning, provenance spans, ESCO skill normalization", "ai_engine/nlp/extractor.py"],
                ["FR-12–14", "BM25, dense embeddings, and RRF rank fusion", "ai_engine/retrieval/{bm25,dense,rrf}.py"],
                ["FR-15–17", "Bounded reranking, decomposed scores, evidence drawer", "ai_engine/ranking/{reranker,scorer}.py"],
                ["FR-18", "6-agent explicit state machine with caps & traces", "agents/{state,tools,graph}.py"],
                ["FR-19", "Authenticated human approval (no auto-rejection)", "backend/app/api/approvals.py"],
                ["FR-20", "Model registry, audit logs, retention & erasure", "model_registry/registry.py, admin_privacy.py"],
            ],
        )
        self.h2("2.2 Non-Functional Requirements (NFR-01 to NFR-10)")
        self.bullets([
            "Security & Privacy (NFR-01, NFR-02): Argon2 password hashing, JWT rotation/revocation, magic-byte file checks, PII redaction, and verified candidate erasure.",
            "Concurrency & Reliability (NFR-03, NFR-09): Asynchronous 202 Accepted ranking runs, Idempotency-Key support, and bounded retries (max 2 per stage).",
            "Reproducibility & Offline Operation (NFR-04, NFR-05): Versioned ranking runs (job_version, index_version, config_version, model_ids); runs 100% offline.",
            "Auditability, Retention, Usability & Observability (NFR-06, NFR-07, NFR-08, NFR-10): Append-only audit logs, WCAG AA contrast, and Model Registry p95 latency tracking.",
        ])
        self.h2("2.3 Hardware, Software & Technology Stack")
        self.add_table(
            "Actual Technology Stack Used in Indigo ATS",
            ["Layer", "Technologies Actually Used in Project"],
            [
                ["Frontend", "React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Lucide Icons, Recharts, TanStack Query, Zustand, React Hook Form + Zod, Axios"],
                ["Backend", "Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Uvicorn"],
                ["Database", "SQLite (local) / PostgreSQL 16 + pgvector (Docker Compose)"],
                ["Parsing & NLP", "PyMuPDF (fitz), python-docx, Tesseract OCR fallback, ESCO taxonomy (skills_taxonomy.json)"],
                ["Retrieval & Ranking", "Okapi BM25, 1024-d BGE-M3 dense embeddings, RRF (k=60), BGE Reranker v2 M3"],
                ["Testing & Packaging", "pytest, FastAPI TestClient/HTTPX, Vitest, React Testing Library, Docker Compose"],
            ],
        )

        # CHAPTER 3
        self.h1("Chapter 3 – System Architecture and Technology Stack")
        self.p(
            "Indigo ATS is a modular monolith exposing REST endpoints under /api/v1 (OpenAPI 3.1.0 in docs/openapi.json). "
            "Long-running ranking requests return HTTP 202 Accepted and execute asynchronously via the 6-agent state machine."
        )
        self.add_figure(ASSETS / "fig_1_system_architecture.png", "Indigo ATS Layered Modular Monolith Architecture")

        # CHAPTER 4
        self.h1("Chapter 4 – Complete Website Modules and Screen Documentation")
        self.p("All 20 implemented pages, modals, and drawers in frontend/src/ are documented below.")
        self.add_table(
            "Complete Inventory of Implemented Website Screens",
            ["#", "Screen Name", "Route / Component", "Primary Purpose"],
            [
                ["00", "Welcome & Carousel", "/ (WelcomePage.tsx)", "Auto-playing 4-stage pipeline showcase & workspace entry"],
                ["01", "Login", "/login (LoginPage.tsx)", "Email/password authentication with Zod & Back to Welcome"],
                ["02", "Registration", "/register (RegisterPage.tsx)", "Recruiter self-registration with password strength meter"],
                ["03", "Recruiter Dashboard", "/dashboard (DashboardPage.tsx)", "KPIs, recent runs, processing alerts, audit feed"],
                ["04", "Jobs Management", "/jobs (JobsPage.tsx)", "Search, filter, table/card toggle, archive/restore"],
                ["05", "Create / Edit Job", "/jobs/new, /jobs/:id/edit", "Text/doc JD input, JobAnalyzerAgent, requirement confirm"],
                ["06", "Resume Upload", "/resumes/upload, /jobs/:id/resumes/upload", "Multi-file PDF/DOCX dropzone with target job selector"],
                ["07", "Processing Status", "/jobs/:id/processing", "5-step pipeline status, OCR/warning badges, retry"],
                ["08", "Candidate Search", "/candidates (CandidateSearchPage.tsx)", "Privacy-safe alias directory & skill filter"],
                ["09", "Ranked Shortlist", "/jobs/:id/rankings/:runId", "Decomposed scores, stage comparison toggle, CSV export"],
                ["10", "Candidate Profile", "/candidates/:id", "Normalized skills, sections, audited contact reveal"],
                ["11", "Explanation Drawer", "ExplanationDrawer.tsx", "Stacked contribution bar, evidence quotes, model chips"],
                ["12", "Shortlist Board", "/jobs/:id/shortlist", "4-stage Kanban review board"],
                ["13", "Approval Center", "/approvals (ApprovalCenterPage.tsx)", "Human-only Approve/Decline/Needs Review + re-auth"],
                ["14", "Model Registry", "/models (ModelRegistryPage.tsx)", "Registered models table + Model Card viewer"],
                ["15", "Audit & Settings", "/admin (AdminSettingsPage.tsx)", "Audit logs, retention, verified erasure, user roles"],
                ["16", "Agent Trace Viewer", "/runs/:runId/trace", "State-machine graph & sanitized event timeline"],
                ["17", "Retrieval Inspector", "/runs/:runId/retrieval", "BM25, Dense, RRF, and Rerank side-by-side lists"],
                ["18", "Evaluation Dashboard", "/evaluation (EvaluationPage.tsx)", "Real measured ablations, CIs, kappa, latency & cost"],
                ["19", "Resume Source Viewer", "ResumeSourceViewerModal.tsx", "Page navigator + highlighted evidence spans"],
            ],
        )
        self.add_figure(ASSETS / "fig_3_login_flowchart.png", "User Authentication and Sign-In Flowchart")
        self.add_figure(ASSETS / "fig_4_dashboard_flowchart.png", "Recruiter Dashboard Navigation Flowchart")
        self.add_figure(ASSETS / "fig_5_resume_upload_flowchart.png", "Resume Upload, Validation, Parsing, and Indexing Flowchart")
        self.add_figure(ASSETS / "fig_7_human_approval_flowchart.png", "Human-in-the-Loop Approval Center Flowchart")

        # CHAPTER 5
        self.h1("Chapter 5 – Six AI Agents and Their Working")
        self.p(
            "Six distinct agents coordinate through an explicit typed state machine (agents/state.py, agents/graph.py) "
            "with persisted RunCheckpoint records, retry caps (max=2), and an allowlisted ToolRegistry (agents/tools.py)."
        )
        self.add_figure(ASSETS / "fig_6_six_agents_architecture.png", "Six-Agent Architecture and Explicit State Machine")
        self.add_table(
            "Summary of All Six AI Agents in Indigo ATS",
            ["Agent Name", "Source File", "Function", "Input", "Output", "State(s)"],
            [
                ["1. PlannerAgent", "agents/planner.py", "run_planner_agent", "Confirmed job + count", "Permitted stages & top_k", "PLAN_CREATED"],
                ["2. JobAnalyzerAgent", "agents/job_analyzer.py", "analyze_job_description", "Job title + JD text", "Must-have/preferred + spans", "JOB_REQUIREMENTS_REVIEWED"],
                ["3. ResumeExtractorAgent", "agents/resume_extractor.py", "run_resume_extractor_agent", "Parsed resume records", "Verified IDs + warnings", "INDEX_READY"],
                ["4. RetrievalAgent", "agents/retrieval_agent.py", "run_retrieval_agent", "Confirmed query + corpus", "BM25, Dense, RRF lists", "RETRIEVAL → RRF_MERGED"],
                ["5. RankingAgent", "agents/ranking_agent.py", "run_ranking_agent", "Top-50 RRF shortlist", "Reranked scores & claims", "RERANKING → EXPLANATION_BUILD"],
                ["6. CriticComplianceAgent", "agents/critic_agent.py", "run_critic_agent", "Ranked results + spans", "Evidence & bias checks", "CRITIC_VALIDATION"],
            ],
        )

        # CHAPTER 6
        self.h1("Chapter 6 – Datasets and Data Preprocessing")
        self.p(
            "All dataset files are stored in data/ (documented in data/README_DATASET.md), deduplicated by SHA-256 checksum, validated by magic bytes, and filename-anonymized."
        )
        self.add_table(
            "Verified Dataset Inventory",
            ["Dataset Component", "Location", "Format", "Verified Count", "Purpose"],
            [
                ["IT Job Descriptions", "data/sample_jobs/it_jobs_15.json", "JSON", "15 JDs (6 IT roles)", "Structured queries & evaluation"],
                ["DOCX Resumes", "data/sample_resumes/docx/", ".docx (PK\\x03\\x04)", "96 unique files", "Parsing, skill extraction & ranking"],
                ["PDF Resumes", "data/sample_resumes/pdf/", ".pdf (%PDF-)", "136 unique files", "PDF parsing, chunking & ranking"],
                ["OCR Image Resumes", "data/sample_resumes/images_for_ocr/", ".jpg/.png/.jfif", "40 unique files", "Reserved for scanned-PDF OCR"],
                ["Skills Vocabulary", "data/skills/skills_taxonomy.json", "JSON", "30 canonical skills", "ESCO skill normalization"],
            ],
        )

        # CHAPTER 7
        self.h1("Chapter 7 – AI/ML Models and Algorithms")
        self.bullets([
            "Okapi BM25 (k1 = 1.5, b = 0.75): Sparse keyword scoring over tokenized resume text.",
            "Dense Embeddings (bge-m3, 1024-d): Cosine similarity max-sim pooling over 120-word chunks (25-word overlap).",
            "Reciprocal Rank Fusion (RRF, k = 60): RRF(d) = sum_r 1 / (k + rank_r(d)).",
            "Cross-Encoder Reranker (bge-reranker-v2-m3): Bounded strictly to top-50 RRF shortlist.",
            "Decomposed Score (weights-v1): S = 0.35*Skill + 0.25*Experience + 0.10*Education + 0.20*Semantic + 0.10*MustHave.",
        ])
        self.add_table(
            "Registered Models and Agent Mapping",
            ["Model ID", "Task", "Licence", "Fallback", "Used By"],
            [
                ["bge-m3", "embedding (1024-d)", "MIT", "tfidf-hash-1024-v1", "RetrievalAgent"],
                ["bge-reranker-v2-m3", "reranking", "Apache-2.0", "lexical-cross-scorer-v1", "RankingAgent"],
                ["tesseract-ocr", "ocr", "Apache-2.0", "pymupdf-image-flag", "ResumeExtractorAgent"],
                ["spacy-rule-ner-v1", "ner", "MIT", "None", "ResumeExtractorAgent"],
                ["job-analyzer-rule-v1", "rubric_judge", "MIT", "None", "JobAnalyzerAgent"],
                ["evidence-explainer-v1", "explanation", "MIT", "None", "RankingAgent / Critic"],
            ],
        )

        # CHAPTER 8
        self.h1("Chapter 8 – Database Design")
        self.p(
            "The schema is defined in backend/app/models/entities.py (22 tables) with Alembic migration 0001_initial_schema.py and PortableVector (pgvector on PostgreSQL 16, JSON on SQLite)."
        )
        self.add_figure(ASSETS / "fig_8_erd.png", "Database Entity Relationship Diagram (22 Tables)")

        # CHAPTER 9
        self.h1("Chapter 9 – System Flowcharts and Workflows")
        self.p(
            "Standard ANSI flowchart symbols are used: Ovals for Start/End, Rectangles for Processes, Diamonds for Decisions, and Parallelograms for Input/Output."
        )
        self.add_figure(ASSETS / "fig_2_complete_workflow.png", "Complete End-to-End Indigo ATS Recruitment Flowchart")

        # CHAPTER 10
        self.h1("Chapter 10 – Source Code Documentation")
        self.p("Concise code snippets extracted verbatim from the implemented project source files:")
        self.code_block("agents/state.py (State Transitions & Iteration Caps)", read_snippet("agents/state.py", 107, 134))
        self.code_block("ai_engine/retrieval/rrf.py (Reciprocal Rank Fusion)", read_snippet("ai_engine/retrieval/rrf.py", 4, 42))
        self.code_block("ai_engine/ranking/scorer.py (Decomposed Score & Evidence Gate)", read_snippet("ai_engine/ranking/scorer.py", 13, 47))
        self.code_block("backend/app/api/approvals.py (Human-Only Approval Gate)", read_snippet("backend/app/api/approvals.py", 35, 76))

        # CHAPTER 11
        self.h1("Chapter 11 – User Interface Screenshots")
        self.p("Live screenshots captured from the running frontend application (localhost:5173) and placeholders for authenticated screens:")
        self.add_figure(ASSETS / "screen_00_welcome.png", "Welcome Page with Auto-Playing 4-Stage Working Carousel (/)")
        self.add_figure(ASSETS / "screen_01_login.png", "Sign-In Page with Back to Welcome Navigation (/login)")
        for scr in [
            "Recruiter Dashboard (/dashboard)",
            "Jobs Management & Job Editor (/jobs, /jobs/:id/edit)",
            "Resume Upload & Processing Status (/resumes/upload, /jobs/:id/processing)",
            "Ranked Shortlist & Explanation Drawer (/jobs/:id/rankings/:runId)",
            "Candidate Profile & Resume Source Viewer (/candidates/:id)",
            "Approval Center (/approvals)",
            "Model Registry (/models) & Evaluation Dashboard (/evaluation)",
            "Agent Trace Viewer (/runs/:runId/trace) & Audit Settings (/admin)",
        ]:
            self.placeholder_screenshot(scr)

        # CHAPTER 12
        self.h1("Chapter 12 – Software Testing and Results")
        self.p("Automated test execution: pytest (11/11 passed in 3.55s) and Vitest (2/2 passed), plus offline IR evaluation on 232 real resumes and 15 IT jobs.")
        eval_path = ROOT / "data" / "qrels" / "eval_summary.json"
        if eval_path.exists():
            ev = json.loads(eval_path.read_text(encoding="utf-8"))
            rows = [
                [a["stage"], str(a["ndcg_10"]), str(a["ndcg_10_ci"]), str(a["recall_50"]), str(a["mrr"]), f"{a['p95_latency_ms']} ms"]
                for a in ev.get("ablations", [])
            ]
            self.add_table(
                "Measured Offline Retrieval Ablation Results (232 Resumes, 15 IT Jobs)",
                ["Stage", "nDCG@10", "95% Bootstrap CI", "Recall@50", "MRR", "p95 Latency"],
                rows,
            )
        self.add_table(
            "Verified Automated Test Suite Results",
            ["Test ID", "Test Scenario", "Actual Result", "Status"],
            [
                ["TC-01", "BM25 reproducibility & dense 1024-d search", "Deterministic order & metadata verified", "PASSED"],
                ["TC-02", "RRF merge (single list, both lists, ties)", "Exact 1/(k+rank) ordering verified", "PASSED"],
                ["TC-03", "Bounded cross-encoder reranking (top 50)", "60 inputs bounded to 50 outputs", "PASSED"],
                ["TC-04", "Score breakdown & evidence verification gate", "Ungrounded claims stripped", "PASSED"],
                ["TC-05", "State machine invalid transition & retry cap", "InvalidTransitionError & IterationCapExceededError raised", "PASSED"],
                ["TC-06", "Full E2E: Auth, Job Confirm, Upload, Rank, Approve, Erase", "202 run completed; Approver approved; verified_erased=True", "PASSED"],
                ["TC-07", "Prompt injection & RBAC negative test", "injection.docx flagged; Operator 403; Recruiter approval 403", "PASSED"],
                ["TC-08", "Frontend Vitest & Vite production build", "2/2 Vitest passed; 2562 modules built cleanly", "PASSED"],
            ],
        )

        # CHAPTER 13
        self.h1("Chapter 13 – Security and Privacy")
        self.p(
            "Implemented controls include Argon2 password hashing, JWT rotation/revocation, auth rate limiting, magic-byte file validation, "
            "SHA-256 content-addressed storage, PII redaction in logs/traces, prompt-injection detection, human-only approvals, and verified end-to-end erasure (docs/security_report.md)."
        )
        self.h2("13.1 Role-Based Access Control (RBAC) & Permissions Matrix")
        self.p(
            "Indigo ATS enforces least-privilege Role-Based Access Control (RBAC) across both frontend routes/navigation (AppLayout.tsx) "
            "and backend FastAPI dependencies (require_roles in backend/app/core/security.py) with object-level ownership checks. "
            "Self-registration (/register) assigns the recruiter role by default; an authenticated admin can update roles via Audit & Settings (/admin)."
        )
        self.add_table(
            "RBAC Role Definitions and Module Access Matrix",
            ["Role", "Accessible UI Modules", "Permitted Actions & Restrictions"],
            [
                [
                    "recruiter",
                    "Dashboard, Upload Resumes, Jobs, Candidates, Approvals (Read-only), Model Registry, Evaluation",
                    "Create/edit/analyze/confirm own jobs; upload resumes; start ranking runs; manage shortlist; view contact (audited). Blocked (403) from POST /approvals and admin settings.",
                ],
                [
                    "approver",
                    "Dashboard, Jobs (read-only), Candidates, Approvals, Model Registry, Audit & Settings (Logs & Deletions)",
                    "Review pending candidates with evidence; record Approve, Needs Review, or Decline (with password re-auth) via POST /approvals; view audit logs and deletion status.",
                ],
                [
                    "admin",
                    "All Modules (Dashboard, Upload Resumes, Jobs, Candidates, Approvals, Model Registry, Evaluation, Audit & Settings)",
                    "Full access: manage user roles (PATCH /admin/users/{id}/role), retention policy, deletion/erasure requests, audit logs, and record human approvals.",
                ],
                [
                    "evaluator",
                    "Dashboard, Model Registry, Evaluation, Audit & Settings (Audit Logs & Deletions)",
                    "Strictly read-only access to jobs, candidates, rankings, approvals, model cards, agent traces, retrieval inspector, and offline IR evaluation metrics.",
                ],
                [
                    "operator",
                    "Dashboard, Model Registry, Audit & Settings (Audit Logs)",
                    "Operational health only (ranking run status, model latency/registry, audit logs). Blocked (403) from all candidate PII, resumes, jobs, and approvals.",
                ],
            ],
        )
        self.h2("13.2 Seeded System Accounts")
        self.p(
            "For offline evaluation and role-based verification, scripts/seed.py provisions five synthetic accounts (all using Argon2-hashed passwords):"
        )
        self.add_table(
            "Seeded Role Accounts (scripts/seed.py)",
            ["Role", "Email", "Password", "Primary Purpose"],
            [
                ["recruiter", "recruiter@ats.example", "Password123!", "Job creation, resume upload, ranking runs, shortlist (Approvals read-only)"],
                ["approver", "approver@ats.example", "Password123!", "Human-in-the-loop Approve / Needs Review / Decline decisions"],
                ["admin", "admin@ats.example", "Password123!", "User role assignment, retention policy, erasure requests, full access"],
                ["evaluator", "evaluator@ats.example", "Password123!", "Read-only inspection of IR metrics, traces, model cards, and audit logs"],
                ["operator", "operator@ats.example", "Password123!", "System monitoring and run status without candidate PII access"],
            ],
        )

        # CHAPTER 14
        self.h1("Chapter 14 – Conclusion and Future Enhancements")
        self.p(
            "Indigo ATS combines broad hybrid retrieval, bounded cross-encoder reranking, explicit six-agent orchestration, and human-in-the-loop oversight. "
            "Future enhancements include full GPU transformer deployment in Docker and expanded ESCO taxonomy coverage."
        )

        # REFERENCES & APPENDICES
        self.h1("References")
        self.bullets([
            "[1] S. Robertson and H. Zaragoza, 'The Probabilistic Relevance Framework: BM25 and Beyond,' Foundations and Trends in Information Retrieval, 2009.",
            "[2] G. V. Cormack, C. L. A. Clarke, and S. Buettcher, 'Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods,' SIGIR, 2009.",
            "[3] J. Chen et al., 'BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings,' BAAI, 2024.",
            "[4] S. Ramírez, 'FastAPI Framework Documentation,' https://fastapi.tiangolo.com/, 2024.",
            "[5] Meta / React Team, 'React 18 Documentation,' https://react.dev/, 2024.",
            "[6] European Commission, 'ESCO — European Skills, Competences, Qualifications and Occupations,' https://esco.ec.europa.eu/.",
        ])

        self.h1("Appendices")
        self.h2("Appendix A – Group Members & Wireframe Logos")
        self.add_table("Group Members", ["S.No.", "Student Name", "Roll Number"], [list(m) for m in UNIVERSITY_INFO["members"]])
        self.add_figure(ASSETS / "fig_9_indigo_logo_wireframe.png", "Indigo ATS Website Logo (Wireframe Representation)", 3.4)
        self.add_figure(ASSETS / "fig_10_agent_logo_wireframe.png", "AI Agent Orchestrator Logo (Wireframe Representation)", 3.4)
        self.h2("Appendix B – API, Schema & Evaluation Reference")
        self.p(
            "OpenAPI 3.1.0 specification: docs/openapi.json. Database schema: backend/app/models/entities.py. "
            "Evaluation report: docs/evaluation.md. Security report: docs/security_report.md."
        )

    def _render_pdf(self) -> None:
        logo_uri = img_data_uri(self.lgu_logo)
        html_doc = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8"/>
<style>
  @page {{
    size: A4;
    margin: 28mm 16mm 18mm 16mm;
    @bottom-center {{
      content: "Indigo ATS – Advanced Agent Requirement (Web Development)   |   Page " counter(page) " of " counter(pages);
      font-family: "Times New Roman", serif;
      font-size: 9pt;
      color: #475569;
    }}
  }}
  @page :first {{
    margin: 16mm 16mm 16mm 16mm;
    @bottom-center {{ content: none; }}
  }}
  body {{
    font-family: "Times New Roman", Times, serif;
    font-size: 11.5pt;
    line-height: 1.38;
    color: #0F172A;
    margin: 0;
  }}
  /* Fixed running header matching reference image on pages 2+ */
  .running-header {{
    position: fixed;
    top: -22mm;
    left: 0;
    right: 0;
    display: flex;
    align-items: center;
    gap: 10px;
    border-bottom: 1px solid #CBD5E1;
    padding-bottom: 4px;
  }}
  .rh-uni {{ font-size: 11.5pt; font-weight: bold; color: #1E3A5F; line-height: 1.1; }}
  .rh-dept {{ font-size: 9.5pt; color: #475569; line-height: 1.1; }}
  .page-break {{ page-break-after: always; }}
  .title-page {{
    position: relative;
    z-index: 2;
    background: #FFFFFF;
    text-align: center;
    padding: 28px 18px;
    border: 1.5px solid #1E3A5F;
    min-height: 245mm;
    box-sizing: border-box;
  }}
  .tp-uni {{ font-size: 18pt; font-weight: bold; color: #1E3A5F; }}
  .tp-dept {{ font-size: 13.5pt; font-weight: bold; color: #475569; }}
  .tp-title {{ font-size: 18pt; font-weight: bold; color: #1E1B4B; margin-bottom: 4px; }}
  .tp-sub {{ font-size: 13pt; color: #334155; margin-bottom: 8px; }}
  .tp-course {{ font-size: 12pt; font-weight: bold; margin-bottom: 10px; }}
  .tp-meta {{ font-size: 12pt; margin: 6px 0; }}
  .toc-title {{ font-size: 15pt; font-weight: bold; text-align: center; margin: 6px 0 14px 0; color: #0F172A; }}
  .toc-row {{ display: flex; align-items: baseline; margin: 5px 0; font-size: 11pt; }}
  .toc-lbl {{ font-weight: bold; white-space: nowrap; }}
  .toc-dots {{ flex: 1; border-bottom: 1px dotted #475569; margin: 0 6px; }}
  .toc-sec {{ font-size: 10pt; color: #334155; white-space: nowrap; }}
  h1 {{ font-size: 16pt; color: #1E3A5F; border-bottom: 1.5px solid #4F46E5; padding-bottom: 3px; margin-top: 16px; page-break-after: avoid; }}
  h2 {{ font-size: 13pt; color: #312E81; margin-top: 10px; page-break-after: avoid; }}
  p.justify {{ text-align: justify; }}
  table {{ width: 100%; border-collapse: collapse; margin: 6px 0 12px 0; font-size: 9.5pt; }}
  th, td {{ border: 1px solid #94A3B8; padding: 5px 7px; text-align: left; vertical-align: top; }}
  th {{ background: #1E3A5F; color: #FFFFFF; font-weight: bold; }}
  tr:nth-child(even) td {{ background: #F8FAFC; }}
  .tbl-cap {{ font-weight: bold; font-size: 10.5pt; margin-top: 8px; page-break-after: avoid; }}
  .figure {{ text-align: center; margin: 10px 0; page-break-inside: avoid; }}
  .fig-cap {{ font-style: italic; font-weight: bold; font-size: 10pt; margin-top: 4px; }}
  .code-title {{ font-weight: bold; font-size: 10pt; margin-top: 8px; page-break-after: avoid; }}
  pre.code {{ background: #F1F5F9; border: 1px solid #CBD5E1; padding: 8px; font-family: Consolas, monospace; font-size: 8.5pt; white-space: pre-wrap; page-break-inside: avoid; }}
  .placeholder {{ border: 1.5px dashed #D97706; background: #FFFBEB; color: #B45309; padding: 12px; text-align: center; font-weight: bold; margin: 8px 0; }}
</style>
</head>
<body>
  <div class="running-header">
    <img src="{logo_uri}" style="width:40px;height:40px;object-fit:contain;"/>
    <div>
      <div class="rh-uni">LAHORE GARRISON UNIVERSITY</div>
      <div class="rh-dept">Department of Computer Science</div>
    </div>
  </div>
  {''.join(self.html_parts)}
</body>
</html>"""
        html_tmp = ROOT / "docs" / "_report_print.html"
        html_tmp.write_text(html_doc, encoding="utf-8")
        subprocess.run(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                f"--print-to-pdf={OUT_PDF}",
                html_tmp.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        html_tmp.unlink(missing_ok=True)
        print(f"Saved PDF Document  -> {OUT_PDF}")


if __name__ == "__main__":
    DualReportBuilder().build()
