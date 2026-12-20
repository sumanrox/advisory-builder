"""
Regression tests for the multi-source adaptations and the hard-won fixes:
footer overflow elision, severity_label override, no-CVE threat advisories,
the full-CVE-id rule, and the must_contain markdown footgun.

Same seam and style as test_pdf_generation.py / test_validation.py: drive the
generator and validator in-process and inspect the produced PDF.
"""
import os
import sys

import pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import generate_pdf as gen  # noqa: E402
import validate_pdf as val  # noqa: E402


def _min(**over):
    """Smallest valid payload; override any top-level key via kwargs."""
    data = {
        "title": "Example Vendor Product Flaw: Advisory Gist",
        "banner": {"severity": "HIGH (CVSS 8.0)", "risk": "EXAMPLE RISK", "fix": "Upgrade"},
        "gist": "A short specific gist both a technical and non-technical reader can act on.",
        "cves": {"columns": ["CVE", "Flaw (trigger)", "Impact"],
                 "rows": [["CVE-2026-00001", "Example flaw (CWE-0).", "Example impact"]]},
        "footer": {"ref": "CVE-2026-00001", "date": "today"},
    }
    data.update(over)
    return data


def _render_text(data, tmp_path, name="t"):
    pdf, scale = gen.render(data, gen.MIN_SCALE_FLOOR)
    assert pdf is not None, "expected to fit one page"
    out = tmp_path / f"{name}.pdf"
    out.write_bytes(pdf)
    text = pymupdf.open(str(out))[0].get_text("text")
    return str(out), text, scale


# --- footer overflow elision (the fix) ------------------------------------- #

def test_footer_elides_when_overlong(tmp_path):
    """An over-long footer must not run off the right edge (no_overflow FAIL).

    Pre-fix: drawString had no width guard, so the left footer block crossed the
    page edge. Post-fix: it is ellipsised and 'Page 1' stays visible.
    """
    data = _min(footer={
        "doc_title": "Advisory: a deliberately very long document title that alone "
                     "consumes most of the footer width for this regression test",
        "ref": "VMSA-2026-0012 / CVE-2026-149556 / CVE-2026-149557 / CVE-2026-149558 "
               "/ CVE-2026-149568 / CVE-2026-149559 / CVE-2026-149565 extra padding",
        "date": "today",
    })
    out, text, _ = _render_text(data, tmp_path, "overlong")
    report = val.validate(out, None)
    assert any(c["check"] == "no_overflow" and c["ok"] for c in report["checks"]), report
    assert "\u2026" in text          # ellipsised
    assert "Page 1" in text          # page label preserved


def test_short_footer_not_elided(tmp_path):
    """Elision fires only when needed; a normal footer is left intact."""
    _, text, _ = _render_text(_min(), tmp_path, "short")
    assert "\u2026" not in text
    assert "CVE-2026-00001" in text  # full ref present


# --- severity_label override (non-CERT-In sources) ------------------------- #

def test_default_severity_label_is_certin(tmp_path):
    _, text, _ = _render_text(_min(), tmp_path, "defsev")
    assert "CERT-IN SEVERITY" in text


def test_custom_severity_label_renders(tmp_path):
    data = _min()
    data["banner"]["severity_label"] = "SEVERITY (Cisco / CVSS 3.1)"
    _, text, _ = _render_text(data, tmp_path, "custsev")
    assert "SEVERITY (Cisco / CVSS 3.1)" in text
    assert "CERT-IN SEVERITY" not in text


# --- no-CVE threat advisory (repurposed table + cve_ids:[]) ---------------- #

def test_no_cve_threat_advisory(tmp_path):
    data = _min(cves={
        "heading": "Indicators of Compromise",
        "columns": ["Type", "Indicator"],
        "rows": [["Domain", "evil[.]com"], ["Network", "WebRTC on UDP port 40000"]],
    })
    out, text, _ = _render_text(data, tmp_path, "ioc")
    assert "Indicators of Compromise" in text and "evil[.]com" in text
    report = val.validate(out, {"cve_ids": [], "must_contain": ["evil[.]com"]})
    assert report["result"] == "PASS", report


def test_repurposed_table_widths_by_column_count(tmp_path):
    """2- and 4-column repurposed cves tables must render on one clean page.

    Guards the colWidths-by-column-count sizing: a 2-col table must get a wide
    value column (not the dropped 3rd width that squeezed long tokens), and a
    4-col table must get a full width set (no crash / overflow). The absence of
    mid-word wrap itself is a visual check; this guards the sizing that prevents it.
    """
    long_hash = "3f8a9c2e1b7d4f6a0c5e2d9b8a7f1c3e4d6b2a0f9e8c7d5b4a3f2e1d0c9b8a7f"
    two = _min(cves={"columns": ["Type", "Indicator"],
                     "rows": [["SHA-256", long_hash]]})
    out, text, _ = _render_text(two, tmp_path, "w2")
    assert long_hash in text
    assert val.validate(out, {"cve_ids": []})["result"] == "PASS"

    four = _min(cves={"columns": ["CVE", "Product", "Flaw", "Impact"],
                      "rows": [["CVE-2026-00001", "Prod", "Flaw (CWE-0).", "Impact"]]})
    out4, _, _ = _render_text(four, tmp_path, "w4")
    assert val.validate(out4, {"cve_ids": ["CVE-2026-00001"]})["result"] == "PASS"


# --- full-CVE-id rule ------------------------------------------------------ #

def test_abbreviated_grouped_id_is_flagged(tmp_path):
    """A stacked/abbreviated id in a cell must fail all_cves_present."""
    data = _min(cves={
        "columns": ["CVE", "Flaw", "Impact"],
        "rows": [["CVE-2026-149556 / 149557", "Grouped flaw (CWE-0).", "Impact"]],
    })
    out, _, _ = _render_text(data, tmp_path, "abbrev")
    report = val.validate(out, {"cve_ids": ["CVE-2026-149556", "CVE-2026-149557"]})
    assert report["result"] == "FAIL"
    assert "CVE-2026-149557" in report["missing_cves"]   # only "149557" rendered


# --- must_contain markdown footgun ----------------------------------------- #

def test_markdown_in_must_contain_fails(tmp_path):
    """must_contain compares against rendered text: markdown there is a false FAIL."""
    out, _, _ = _render_text(_min(gist="The score is **9.4** in bold."), tmp_path, "md")
    assert val.validate(out, {"must_contain": ["**9.4"]})["result"] == "FAIL"
    assert val.validate(out, {"must_contain": ["9.4"]})["result"] == "PASS"


# --- min_links negative case (original only covers the pass case) ---------- #

def test_min_links_shortfall_fails(tmp_path):
    out, _, _ = _render_text(_min(references="[one](https://example.com/a)."), tmp_path, "ml")
    assert val.validate(out, {"min_links": 5})["result"] == "FAIL"
