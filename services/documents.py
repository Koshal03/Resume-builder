"""Single-column PDF and DOCX output. The live paper uses the same layout values."""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate

from .builder import STYLES
from .profiles import destination

FONT_DIR = Path(__file__).resolve().parent.parent / "static" / "fonts"
for name, filename in (("Inter", "Inter_400Regular.ttf"), ("InterBold", "Inter_700Bold.ttf")):
    pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / filename)))


def layout(template, items):
    accent, style, align, base, gap, _ = STYLES[template]
    for i, (kind, value) in enumerate(items):
        head = kind == "heading"
        bold = kind in ("name", "heading", "entry")
        band = head and style == "band"
        title = kind in ("name", "title", "contact", "profile")
        size = {"name": 23, "title": 12, "contact": 9, "profile": 9, "heading": base + 1}.get(
            kind, base
        )
        family = style if (head or kind == "name") and style in ("serif", "mono") else "sans"
        keep = head or (
            kind in ("entry", "name", "title")
            and i + 1 < len(items)
            and items[i + 1][0] in ("body", "bullet", "title", "contact")
        )
        yield dict(
            href=destination(value.rsplit("  |  ", 1)[-1]) if kind == "profile" else "",
            value=value.upper() if head else value,
            kind=kind,
            family=family,
            size=size,
            bold=bold,
            center=title and align == "center",
            fg="#ffffff" if band else accent if kind in ("title", "heading", "name") else "#202638",
            bg=accent if band else "",
            rule=head and style in ("line", "serif", "mono"),
            gap=gap if head else 6 if kind == "entry" else 10 if kind == "paragraph" else 2,
            keep=keep,
        )


def make_pdf(template, items, name):
    stream = BytesIO()
    doc = SimpleDocTemplate(
        stream,
        pagesize=A4,
        leftMargin=39,
        rightMargin=39,
        topMargin=34,
        bottomMargin=34,
        title=name,
        author="Resume Builder",
    )
    story = []
    for b in layout(template, items):
        font = "InterBold" if b["bold"] else "Inter"
        if b["family"] != "sans" and b["value"].isascii():
            font = "Times-Bold" if b["family"] == "serif" else "Courier-Bold"
        bullet = b["kind"] == "bullet"
        style = ParagraphStyle(
            b["kind"],
            fontName=font,
            fontSize=b["size"],
            leading=b["size"] * 1.4,
            textColor=colors.HexColor(b["fg"]),
            backColor=colors.HexColor(b["bg"]) if b["bg"] else None,
            borderPadding=2 if b["bg"] else 0,
            alignment=TA_CENTER if b["center"] else TA_LEFT,
            spaceBefore=b["gap"],
            spaceAfter=4 if b["bg"] else 0,
            leftIndent=12 if bullet else 0,
            firstLineIndent=-10 if bullet else 0,
            keepWithNext=b["keep"],
            allowOrphans=0,
            allowWidows=0,
        )
        content = escape(b["value"]).replace("\n", "<br/>")
        if b["href"]:
            content = f"<link href={quoteattr(b['href'])}>{content}</link>"
        story.append(Paragraph(content, style))
        if b["rule"]:
            rule = HRFlowable(
                width="100%",
                thickness=0.65,
                color=colors.HexColor(b["fg"]),
                spaceBefore=1,
                spaceAfter=3,
            )
            rule.keepWithNext = True
            story.append(rule)
    doc.build(story)
    return stream.getvalue()


def make_docx(template, items, name):
    doc = Document()
    doc.core_properties.title = name
    doc.core_properties.author = "Resume Builder"
    section = doc.sections[0]
    section.page_width, section.page_height = Pt(A4[0]), Pt(A4[1])
    section.left_margin = section.right_margin = Pt(45)
    section.top_margin = section.bottom_margin = Pt(40)
    for b in layout(template, items):
        p = doc.add_paragraph()
        fmt = p.paragraph_format
        fmt.keep_with_next = b["keep"]
        fmt.widow_control = True
        fmt.space_before, fmt.space_after = Pt(b["gap"]), Pt(2 if b["bg"] else 0)
        fmt.line_spacing = 1.14
        if b["kind"] == "bullet":
            fmt.left_indent, fmt.first_line_indent = Pt(12), Pt(-10)
        if b["center"]:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(b["value"])
        run.bold, run.font.size = b["bold"], Pt(b["size"])
        run.font.name = {"sans": "Arial", "serif": "Times New Roman", "mono": "Courier New"}[
            b["family"]
        ]
        run.font.color.rgb = RGBColor.from_string(b["fg"][1:])
        if b["href"]:
            link = OxmlElement("w:hyperlink")
            link.set(qn("r:id"), p.part.relate_to(b["href"], RT.HYPERLINK, is_external=True))
            link.append(run._r)
            p._p.append(link)
        props = p._p.get_or_add_pPr()
        if b["bg"]:
            shade = OxmlElement("w:shd")
            shade.set(qn("w:fill"), b["bg"][1:])
            props.append(shade)
        if b["rule"]:
            border = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            for k, v in [("val", "single"), ("sz", "5"), ("color", b["fg"][1:])]:
                bottom.set(qn("w:" + k), v)
            border.append(bottom)
            props.append(border)
    stream = BytesIO()
    doc.save(stream)
    return stream.getvalue()


def render_file(template, items, extension, name):
    if not items:
        raise ValueError("Add content to the document before downloading.")
    return (make_pdf if extension == "pdf" else make_docx)(template, items, name)