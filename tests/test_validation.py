"""
Tests for the independent PDF validator.

The validator is the delivery gate: it must reject multi-page output, wrong page
size, blank pages and dropped CVEs. These tests build deliberately bad PDFs and
confirm each is caught.
"""
import os
import sys

from reportlab.lib.pagesizes import A4, letter
from reportlab.pdfgen import canvas

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
FIXTURES = os.path.join(HERE, "fixtures")
sys.path.insert(0, SCRIPTS)

import generate_pdf as gen  # noqa: E402
import validate_pdf as val  # noqa: E402


def _good_pdf(tmp_path):
    import json
    with open(os.path.join(FIXTURES, "git_civn_2026_0552.json")) as fh:
        data = json.load(fh)
    pdf, _ = gen.render(data, gen.MIN_SCALE_FLOOR)
    p = tmp_path / "good.pdf"
    p.write_bytes(pdf)
    return str(p)


def test_good_pdf_passes(tmp_path):
    report = val.validate(_good_pdf(tmp_path), None)
    assert report["result"] == "PASS"


def test_two_pages_fail(tmp_path):
    p = tmp_path / "two.pdf"
    c = canvas.Canvas(str(p), pagesize=A4)
    c.drawString(72, 700, "page one with enough text " * 10)
    c.showPage()
    c.drawString(72, 700, "page two")
    c.showPage()
    c.save()
    report = val.validate(str(p), None)
    assert report["result"] == "FAIL"
    assert any(ch["check"] == "single_page" and not ch["ok"]
               for ch in report["checks"])


def test_wrong_page_size_fails(tmp_path):
    p = tmp_path / "letter.pdf"
    c = canvas.Canvas(str(p), pagesize=letter)
    c.drawString(72, 700, "letter sized page with plenty of filler text " * 8)
    c.save()
    report = val.validate(str(p), None)
    assert any(ch["check"] == "a4_portrait" and not ch["ok"]
               for ch in report["checks"])


def test_blank_page_fails(tmp_path):
    p = tmp_path / "blank.pdf"
    c = canvas.Canvas(str(p), pagesize=A4)
    c.showPage()  # one genuinely blank A4 page
    c.save()
    report = val.validate(str(p), None)
    assert report["result"] == "FAIL"
    assert any(ch["check"] in ("has_text", "not_blank") and not ch["ok"]
               for ch in report["checks"])


def test_missing_cve_detected(tmp_path):
    report = val.validate(_good_pdf(tmp_path),
                          {"cve_ids": ["CVE-2026-111760", "CVE-0000-00000"]})
    assert report["result"] == "FAIL"
    assert "CVE-0000-00000" in report["missing_cves"]


def test_corrupt_file_fails(tmp_path):
    p = tmp_path / "corrupt.pdf"
    p.write_bytes(b"%PDF-1.4 not really a pdf")
    report = val.validate(str(p), None)
    assert report["result"] == "FAIL"
