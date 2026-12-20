#!/usr/bin/env python3
"""
generate_pdf.py - Deterministic renderer for the CERT-In Advisory Gist.

Takes a structured JSON payload (assembled and audited by Claude from a single
CERT-In advisory URL) and renders a single-page A4 portrait PDF that reproduces
the editorial design of assets/reference-master.pdf.

Usage:
    python3 generate_pdf.py INPUT.json OUTPUT.pdf [--min-scale 0.89]

Exit codes:
    0  success (one page produced; the scale actually used is printed as JSON)
    2  bad input / schema error
    3  content cannot be fitted on one A4 page within the readability floor
    4  rendering engine error

The renderer never silently drops content. If the content does not fit on one
page at the minimum readable scale, it fails with exit code 3 instead of
producing a truncated or multi-page document.

Inline markup accepted inside any text / cell value:
    **bold**        -> bold
    `mono`          -> monospaced (Courier), for versions, commands, paths
Everything else is treated as literal text and XML-escaped safely, so version
strings, shell commands, URLs and Unicode cannot corrupt the PDF.
"""
import json
import re
import sys
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm  # noqa: F401 (kept for readability of geometry)
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle, Spacer, Frame
from reportlab.lib.styles import ParagraphStyle

# --------------------------------------------------------------------------- #
# Design constants extracted from assets/reference-master.pdf (see
# references/visual-specification.md for the measurement method).
# --------------------------------------------------------------------------- #
PAGE_W, PAGE_H = A4                      # 595.276 x 841.89 pt
MARGIN_L = 45.4
MARGIN_R = 45.4
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R  # 504.6
RULE_Y_FROM_TOP = 31.2                   # top red rule
RULE_WIDTH = 2.0
FRAME_TOP_FROM_TOP = 40.0                # body frame starts here
FOOTER_Y = 34.0                          # footer baseline from bottom
FRAME_BOTTOM = 52.0                      # body frame bottom (leaves footer room)

NAVY = HexColor("#14213d")
RED = HexColor("#b3261e")
ORANGE = HexColor("#c2410c")
GREEN = HexColor("#1e7a46")
BODY = HexColor("#222222")
MUTED = HexColor("#5f6368")
ALT_ROW = HexColor("#f1f3f6")
BORDER = HexColor("#d0d5dd")

MONO = "Courier"
SANS = "Helvetica"
SANS_B = "Helvetica-Bold"

# Base point sizes (scaled uniformly by the auto-fit loop).
SZ_TITLE = 15.0
SZ_SECTION = 10.5
SZ_BODY = 8.0
SZ_SUB = 7.4
SZ_TABLE = 7.3
SZ_FOOTER = 7.5
BANNER_H = 19.0
HEADER_ROW_H = 15.0

MIN_SCALE_FLOOR = 0.85   # hard floor; 7.3 * 0.89 ~= 6.5 (spec readability floor)


# --------------------------------------------------------------------------- #
# Markup / escaping
# --------------------------------------------------------------------------- #
def rt(text):
    """Convert mini-markup to safe ReportLab inline markup.

    Supported: **bold**, `mono`, and [label](https://url) clickable links.
    """
    if text is None:
        return ""
    s = str(text)
    # Escape XML metacharacters first so source content can never inject markup.
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    # [label](url) -> real hyperlink annotation, shown in blue with no underline.
    # Only http/https schemes are allowed, so a source string can never inject
    # javascript:/file: links.
    s = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        r'<a href="\2" color="#1a5fb4">\1</a>',
        s,
    )
    # `mono` -> Courier (process before bold; backticks don't nest with **).
    s = re.sub(r"`([^`]+)`", r'<font name="Courier">\1</font>', s)
    # **bold** -> <b>
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    return s


# --------------------------------------------------------------------------- #
# Styles (rebuilt per scale so auto-fit is deterministic)
# --------------------------------------------------------------------------- #
def make_styles(scale):
    def ps(name, size, font=SANS, color=BODY, leading=None, space_before=0,
           space_after=0, align=TA_LEFT):
        return ParagraphStyle(
            name, fontName=font, fontSize=size * scale,
            leading=(leading if leading else size * 1.22) * scale,
            textColor=color, spaceBefore=space_before * scale,
            spaceAfter=space_after * scale, alignment=align,
        )

    return {
        "title": ps("title", SZ_TITLE, SANS_B, NAVY, space_after=1),
        "subtitle": ps("subtitle", SZ_SUB, SANS, MUTED, space_after=6),
        "section": ps("section", SZ_SECTION, SANS_B, NAVY,
                      space_before=7, space_after=3),
        "body": ps("body", SZ_BODY, SANS, BODY, leading=SZ_BODY * 1.3),
        "note": ps("note", SZ_SUB, SANS, MUTED, leading=SZ_SUB * 1.25,
                   space_before=2, space_after=2),
        "refs": ps("refs", SZ_SUB, SANS, MUTED, leading=SZ_SUB * 1.3,
                   space_before=6),
        "banner": ps("banner", SZ_TABLE, SANS_B, white, leading=SZ_TABLE * 1.1),
        "th": ps("th", SZ_TABLE, SANS_B, white, leading=SZ_TABLE * 1.15),
        "td": ps("td", SZ_TABLE, SANS, BODY, leading=SZ_TABLE * 1.28),
    }


# --------------------------------------------------------------------------- #
# Builders
# --------------------------------------------------------------------------- #
def _cells(row, style):
    return [Paragraph(rt(c), style) for c in row]


def build_banner(data, st, scale):
    b = data.get("banner", {}) or {}
    sev_label = str(b.get("severity_label", "CERT-IN SEVERITY"))
    seg = [
        sev_label + ": " + str(b.get("severity", "NOT STATED")),
        str(b.get("risk", "")),
        "FIX: " + str(b.get("fix", "")),
    ]
    w = CONTENT_W / 3.0
    tbl = Table([[Paragraph(rt(s), st["banner"]) for s in seg]],
                colWidths=[w, w, w], rowHeights=[BANNER_H * scale])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), RED),
        ("BACKGROUND", (1, 0), (1, 0), ORANGE),
        ("BACKGROUND", (2, 0), (2, 0), GREEN),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6 * scale),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4 * scale),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return tbl


def build_table(section, st, scale, col_widths):
    """Generic header+body table with navy header, alternating rows, grid."""
    cols = section["columns"]
    rows = section["rows"]
    data_rows = [[Paragraph(rt(c), st["th"]) for c in cols]]
    for r in rows:
        data_rows.append(_cells(r, st["td"]))
    tbl = Table(data_rows, colWidths=col_widths, repeatRows=0, splitByRow=0)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4 * scale),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4 * scale),
        ("TOPPADDING", (0, 0), (-1, -1), 3 * scale),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3 * scale),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("LINEBELOW", (0, 0), (-1, 0), 0.5, BORDER),
    ]
    # Alternating body row fill (skip header row 0).
    for i in range(1, len(data_rows)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), ALT_ROW))
    tbl.setStyle(TableStyle(style))
    return tbl


def build_story(data, scale):
    st = make_styles(scale)
    story = []
    story.append(Paragraph(rt(data["title"]), st["title"]))
    if data.get("subtitle"):
        story.append(Paragraph(rt(data["subtitle"]), st["subtitle"]))
    story.append(Spacer(1, 4 * scale))
    story.append(build_banner(data, st, scale))

    # Gist
    g = data.get("gist")
    if g:
        story.append(Paragraph(rt(data.get("gist_heading", "Summary")), st["section"]))
        story.append(Paragraph(rt(g), st["body"]))

    # Affected and Fixed Versions
    v = data.get("versions")
    if v and v.get("rows"):
        story.append(Paragraph(rt(v.get("heading", "Affected and Fixed Versions")),
                               st["section"]))
        n = len(v["columns"])
        if n == 4:
            cw = [CONTENT_W * x for x in (0.138, 0.362, 0.138, 0.362)]
        elif n == 2:
            cw = [CONTENT_W * 0.30, CONTENT_W * 0.70]
        else:
            cw = [CONTENT_W / n] * n
        story.append(build_table(v, st, scale, cw))
        if v.get("note"):
            story.append(Paragraph(rt(v["note"]), st["note"]))

    # The CVEs
    c = data.get("cves")
    if c and c.get("rows"):
        story.append(Paragraph(rt(c.get("heading", "The CVEs")), st["section"]))
        # Width by actual column count so a repurposed table (IoC/attack-chain with
        # 2 or 4 columns) still gets a wide content column instead of a dropped
        # width that squeezes long tokens into a char-wrapping narrow cell.
        n = len(c["columns"])
        if n == 3:
            cw = [CONTENT_W * 0.182, CONTENT_W * 0.605, CONTENT_W * 0.213]
        elif n == 2:
            cw = [CONTENT_W * 0.22, CONTENT_W * 0.78]
        else:
            cw = [CONTENT_W / n] * n
        story.append(build_table(c, st, scale, cw))

    # What To Do
    a = data.get("actions")
    if a and a.get("rows"):
        story.append(Paragraph(rt(a.get("heading", "What To Do")), st["section"]))
        cw = [CONTENT_W * 0.135, CONTENT_W * 0.865]
        story.append(build_table(a, st, scale, cw))

    # References / Sources
    if data.get("references"):
        story.append(Paragraph("<b>References:</b> " + rt(data["references"]),
                               st["refs"]))
    if data.get("sources"):
        story.append(Paragraph("<b>Sources:</b> " + rt(data["sources"]), st["note"]))
    return story


# --------------------------------------------------------------------------- #
# Canvas chrome (top rule + footer), drawn outside the flowing frame
# --------------------------------------------------------------------------- #
def draw_chrome(c, data, scale):
    # Top red rule
    c.setLineWidth(RULE_WIDTH)
    c.setStrokeColor(RED)
    y = PAGE_H - RULE_Y_FROM_TOP
    c.line(MARGIN_L, y, PAGE_W - MARGIN_R, y)

    # Footer
    f = data.get("footer", {}) or {}
    doc_title = f.get("doc_title") or data.get("title", "")
    ref = f.get("ref", "")
    bits = [doc_title + (f" (ref. {ref})" if ref else "")]
    if f.get("tlp"):
        bits.append(str(f["tlp"]))
    if f.get("date"):
        bits.append(str(f["date"]))
    left = "  |  ".join(b for b in bits if b)
    size = SZ_FOOTER * scale
    c.setFont(SANS, size)
    c.setFillColor(MUTED)
    # Elide the left footer so it can never collide with "Page 1" / run off the
    # right edge (that would trip validate_pdf's no_overflow check even when the
    # body fits). Keep the page label fully visible.
    page_label = "Page 1"
    avail = (PAGE_W - MARGIN_R) - MARGIN_L - c.stringWidth(page_label, SANS, size) - 12.0
    if avail > 0 and c.stringWidth(left, SANS, size) > avail:
        while left and c.stringWidth(left + "\u2026", SANS, size) > avail:
            left = left[:-1]
        left = left.rstrip(" |") + "\u2026"
    c.drawString(MARGIN_L, FOOTER_Y, left)
    c.drawRightString(PAGE_W - MARGIN_R, FOOTER_Y, page_label)


# --------------------------------------------------------------------------- #
# Render with single-page auto-fit
# --------------------------------------------------------------------------- #
def render(data, min_scale):
    frame_h = (PAGE_H - FRAME_TOP_FROM_TOP) - FRAME_BOTTOM
    frame_y = FRAME_BOTTOM
    last_err = None
    scale = 1.0
    while scale >= min_scale - 1e-9:
        try:
            buf = BytesIO()
            c = canvas.Canvas(buf, pagesize=A4)
            draw_chrome(c, data, scale)
            story = build_story(data, scale)
            frame = Frame(MARGIN_L, frame_y, CONTENT_W, frame_h,
                          leftPadding=0, rightPadding=0,
                          topPadding=0, bottomPadding=0)
            remaining = list(story)
            frame.addFromList(remaining, c)
            if not remaining:
                c.save()
                return buf.getvalue(), round(scale, 3)
        except Exception as e:  # pragma: no cover - defensive
            last_err = e
        scale = round(scale - 0.01, 2)
    if last_err:
        raise last_err
    return None, None


# --------------------------------------------------------------------------- #
REQUIRED = ["title", "banner", "cves"]


def validate_input(data):
    errs = []
    if not isinstance(data, dict):
        return ["top-level JSON must be an object"]
    for k in REQUIRED:
        if k not in data or not data[k]:
            errs.append(f"missing required field: {k}")
    cves = data.get("cves") or {}
    if cves:
        if "columns" not in cves or "rows" not in cves:
            errs.append("cves must have 'columns' and 'rows'")
        elif not cves["rows"]:
            errs.append("cves.rows is empty - at least one vulnerability required")
        else:
            w = len(cves["columns"])
            for i, r in enumerate(cves["rows"]):
                if len(r) != w:
                    errs.append(f"cves.rows[{i}] has {len(r)} cells, expected {w}")
    return errs


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    in_path, out_path = argv[1], argv[2]
    min_scale = MIN_SCALE_FLOOR
    if "--min-scale" in argv:
        try:
            min_scale = max(MIN_SCALE_FLOOR, float(argv[argv.index("--min-scale") + 1]))
        except (ValueError, IndexError):
            print(json.dumps({"ok": False, "error": "bad --min-scale"}))
            return 2
    try:
        with open(in_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as e:
        print(json.dumps({"ok": False, "error": f"cannot read JSON: {e}"}))
        return 2
    errs = validate_input(data)
    if errs:
        print(json.dumps({"ok": False, "schema_errors": errs}, indent=2))
        return 2
    try:
        pdf, scale = render(data, min_scale)
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"render failure: {e}"}))
        return 4
    if pdf is None:
        print(json.dumps({
            "ok": False,
            "error": "content does not fit on one A4 page at the readability floor",
            "min_scale_tried": min_scale,
            "hint": "shorten the gist / consolidate remediation rows, then retry",
        }, indent=2))
        return 3
    try:
        with open(out_path, "wb") as fh:
            fh.write(pdf)
    except OSError as e:
        print(json.dumps({"ok": False, "error": f"cannot write output: {e}"}))
        return 4
    print(json.dumps({
        "ok": True, "output": out_path, "scale_used": scale,
        "bytes": len(pdf), "cve_count": len(data["cves"]["rows"]),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
