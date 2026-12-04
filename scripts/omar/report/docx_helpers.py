# Small python-docx helpers for Omar Tabsh's Sprint II report
# Omar Tabsh - 202400798

from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT  # noqa: F401  (kept for landscape pages if needed)
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

AUTHOR = "Omar Tabsh"
MAX_WIDTH_CM = 16.5
MAX_HEIGHT_CM = 21.0


CONSOLE_BACKGROUND = (12, 12, 12)
TRIMMED = Path(__file__).resolve().parents[3] / "docs" / "omar" / "screenshots" / "_trimmed"


def trim_console(path):
    """For console screenshots only: drop the empty black rows below the last line of output.

    The original screenshot is kept unchanged; a trimmed copy (same pixels, shorter) is placed in the report.
    """
    with Image.open(path) as image:
        rgb = image.convert("RGB")
        width, height = rgb.size
        if rgb.getpixel((width // 2, height - 20)) != CONSOLE_BACKGROUND:
            return path                                    # not a console window
        pixels = rgb.load()
        last = height - 8                                  # skip the window border
        while last > 60 and all(pixels[x, last] == CONSOLE_BACKGROUND for x in range(8, width - 24, 4)):
            last -= 1
        if last > height - 40:
            return path
        TRIMMED.mkdir(parents=True, exist_ok=True)
        target = TRIMMED / path.name
        rgb.crop((0, 0, width, min(height, last + 24))).save(target)
        return target


class Report:
    def __init__(self, screenshots_dir):
        self.doc = Document()
        self.screenshots = Path(screenshots_dir)
        self.figure_number = 0
        self.used_figures = []
        self.allow_missing = False
        self.missing = []
        section = self.doc.sections[0]
        section.page_height, section.page_width = Cm(29.7), Cm(21.0)
        for side in ("left_margin", "right_margin"):
            setattr(section, side, Cm(2.0))
        section.top_margin = section.bottom_margin = Cm(2.0)
        normal = self.doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(10.5)
        normal.paragraph_format.space_after = Pt(5)
        for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11.5)):
            style = self.doc.styles[name]
            style.font.size = Pt(size)
            style.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
        caption = self.doc.styles["Caption"]
        caption.font.size = Pt(9)
        caption.font.italic = True
        caption.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        self._footer()

    # ---------------------------------------------------------------- structure
    def _footer(self):
        paragraph = self.doc.sections[0].footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run("EECE 435L Sprint II - Omar Tabsh - page ")
        run.font.size = Pt(8)
        self._field(paragraph, "PAGE", size=8)

    def _field(self, paragraph, code, size=None):
        run = paragraph.add_run()
        if size:
            run.font.size = Pt(size)
        begin, instruction, separate, text, end = (OxmlElement("w:fldChar"), OxmlElement("w:instrText"),
                                                   OxmlElement("w:fldChar"), OxmlElement("w:t"), OxmlElement("w:fldChar"))
        begin.set(qn("w:fldCharType"), "begin")
        instruction.set(qn("xml:space"), "preserve")
        instruction.text = code
        separate.set(qn("w:fldCharType"), "separate")
        text.text = "1"
        end.set(qn("w:fldCharType"), "end")
        for element in (begin, instruction, separate, text, end):
            run._r.append(element)

    def toc(self):
        title = self.doc.add_paragraph()
        run = title.add_run("Table of Contents")
        run.bold = True
        run.font.size = Pt(16)
        run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
        paragraph = self.doc.add_paragraph()
        self._field(paragraph, 'TOC \\o "1-3" \\h \\z \\u')
        self.page_break()

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def h1(self, text):
        return self.doc.add_heading(text, level=1)

    def h2(self, text):
        return self.doc.add_heading(text, level=2)

    def h3(self, text):
        return self.doc.add_heading(text, level=3)

    def p(self, text, bold_prefix=None, italic=False, size=None, align=None):
        paragraph = self.doc.add_paragraph()
        if bold_prefix:
            paragraph.add_run(bold_prefix).bold = True
        run = paragraph.add_run(text)
        run.italic = italic
        if size:
            run.font.size = Pt(size)
        if align == "center":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return paragraph

    def bullets(self, items):
        for item in items:
            paragraph = self.doc.add_paragraph(style="List Bullet")
            if isinstance(item, tuple):
                paragraph.add_run(item[0]).bold = True
                paragraph.add_run(item[1])
            else:
                paragraph.add_run(item)

    def code(self, text, size=7.5):
        """Monospace listing of a generated or configuration file (shown as content, not as proof)."""
        table = self.doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.rows[0].cells[0]
        shading = OxmlElement("w:shd")
        shading.set(qn("w:val"), "clear")
        shading.set(qn("w:fill"), "F2F4F7")
        cell._tc.get_or_add_tcPr().append(shading)
        cell.paragraphs[0].text = ""
        lines = text.rstrip("\n").split("\n")
        for index, line in enumerate(lines):
            paragraph = cell.paragraphs[0] if index == 0 else cell.add_paragraph()
            paragraph.paragraph_format.space_after = Pt(0)
            run = paragraph.add_run(line if line else " ")
            run.font.name = "Consolas"
            run._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
            run.font.size = Pt(size)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def table(self, header, rows, widths=None, size=9):
        table = self.doc.add_table(rows=1, cols=len(header))
        table.style = "Light Grid Accent 1"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for cell, text in zip(table.rows[0].cells, header):
            cell.text = ""
            run = cell.paragraphs[0].add_run(str(text))
            run.bold = True
            run.font.size = Pt(size)
        for row in rows:
            cells = table.add_row().cells
            for cell, text in zip(cells, row):
                cell.text = ""
                cell.paragraphs[0].add_run(str(text)).font.size = Pt(size)
        if widths:
            for row in table.rows:
                for cell, width in zip(row.cells, widths):
                    cell.width = Cm(width)
        self.doc.add_paragraph().paragraph_format.space_after = Pt(2)
        return table

    def figure(self, name, service, requirement, operation, explanation=None, width_cm=None):
        """Explanation, then the screenshot, then the caption - all together."""
        path = self.screenshots / f"{name}.png"
        if not path.exists():
            if not self.allow_missing:
                raise FileNotFoundError(f"missing screenshot {path}")
            self.missing.append(name)
            self.p(f"[DRAFT - screenshot {name} not captured yet]", italic=True)
            return None
        if explanation:
            self.p(explanation).paragraph_format.keep_with_next = True
        path = trim_console(path)
        with Image.open(path) as image:
            pixel_width, pixel_height = image.size
        width = width_cm or MAX_WIDTH_CM
        height = width * pixel_height / pixel_width
        if height > MAX_HEIGHT_CM:
            width = MAX_HEIGHT_CM * pixel_width / pixel_height
        picture_paragraph = self.doc.add_paragraph()
        picture_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        picture_paragraph.paragraph_format.keep_with_next = True
        picture_paragraph.add_run().add_picture(str(path), width=Cm(width))
        self.figure_number += 1
        caption = self.doc.add_paragraph(style="Caption")
        caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption.add_run(f"Figure {self.figure_number}: {AUTHOR} - {service} - {requirement} - {operation}")
        self.used_figures.append(name)
        return self.figure_number

    def save(self, path):
        self.doc.core_properties.author = AUTHOR
        self.doc.core_properties.title = "Sprint II - Omar Tabsh"
        self.doc.save(path)
