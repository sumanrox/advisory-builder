"""
Functional tests for the Advisory Gist PDF generator.

Run from the skill root:
    python -m pytest tests/ -q
These tests actually execute the renderer and inspect the produced PDF; a test
is only meaningful if it ran.
"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPTS = os.path.join(ROOT, "scripts")
FIXTURES = os.path.join(HERE, "fixtures")
sys.path.insert(0, SCRIPTS)

import generate_pdf as gen  # noqa: E402
import validate_pdf as val  # noqa: E402

ALL_FIXTURES = ["git_civn_2026_0552", "single_cve", "no_cvss_no_fix",
                "long_description"]


def load(name):
    with open(os.path.join(FIXTURES, name + ".json"), encoding="utf-8") as fh:
        return json.load(fh)


@pytest.mark.parametrize("name", ALL_FIXTURES)
def test_fixture_renders_one_page(tmp_path, name):
    data = load(name)
    pdf, scale = gen.render(data, gen.MIN_SCALE_FLOOR)
    assert pdf is not None, f"{name} failed to fit on one page"
    assert gen.MIN_SCALE_FLOOR <= scale <= 1.0
    out = tmp_path / f"{name}.pdf"
    out.write_bytes(pdf)
    report = val.validate(str(out), None)
    assert report["result"] == "PASS", report
    assert report["pages"] == 1


@pytest.mark.parametrize("name", ALL_FIXTURES)
def test_all_cves_survive_rendering(tmp_path, name):
    """CVE completeness: every CVE id in the input appears in the output text."""
    data = load(name)
    cve_ids = [row[0] for row in data["cves"]["rows"]
               if str(row[0]).upper().startswith("CVE-")]
    pdf, _ = gen.render(data, gen.MIN_SCALE_FLOOR)
    out = tmp_path / f"{name}.pdf"
    out.write_bytes(pdf)
    expect = {"cve_ids": cve_ids}
    report = val.validate(str(out), expect)
    assert not report["missing_cves"], f"dropped CVEs: {report['missing_cves']}"


def test_special_characters_preserved(tmp_path):
    data = load("long_description")
    pdf, _ = gen.render(data, gen.MIN_SCALE_FLOOR)
    out = tmp_path / "s.pdf"
    out.write_bytes(pdf)
    # Unicode and shell/path metacharacters must round-trip through the PDF.
    report = val.validate(str(out), {
        "must_contain": ["169.254.169.254", "../../", "naïve-café"],
    })
    assert not report["missing_strings"], report["missing_strings"]


def test_markup_escaped_not_injected(tmp_path):
    data = {
        "title": "Angle <brackets> & ampersands: Advisory Gist",
        "banner": {"severity": "LOW", "risk": "A < B & C > D", "fix": "n/a"},
        "cves": {"columns": ["CVE", "Flaw (trigger)", "Impact"],
                 "rows": [["CVE-2026-0000", "literal <tag> & `mono` text",
                           "**bold** impact"]]},
        "footer": {"ref": "TEST", "date": "today"},
    }
    pdf, _ = gen.render(data, gen.MIN_SCALE_FLOOR)
    out = tmp_path / "m.pdf"
    out.write_bytes(pdf)
    report = val.validate(str(out), {"must_contain": ["<tag>", "A < B & C > D"]})
    assert report["result"] in ("PASS", "FAIL")  # must at least render
    assert not report["missing_strings"], report


def test_reference_links_embedded(tmp_path):
    """[label](url) markup must produce real clickable PDF link annotations."""
    data = load("single_cve")
    pdf, _ = gen.render(data, gen.MIN_SCALE_FLOOR)
    out = tmp_path / "l.pdf"
    out.write_bytes(pdf)
    report = val.validate(str(out), {"min_links": 2})
    assert report["link_count"] >= 2, report
    assert all(c["ok"] for c in report["checks"]), report
    import pymupdf
    uris = [l.get("uri") for l in pymupdf.open(str(out))[0].get_links()]
    assert any("cve.org" in (u or "") for u in uris), uris


def test_link_url_with_ampersand_preserved(tmp_path):
    """A '&' inside a link URL must survive XML-escaping and round-trip."""
    url = "https://www.cert-in.org.in/x?pageid=A&VLCODE=CIAD-2026-0053"
    data = {
        "title": "T: Advisory Gist",
        "banner": {"severity": "LOW", "risk": "x", "fix": "x"},
        "cves": {"columns": ["CVE", "Flaw (trigger)", "Impact"],
                 "rows": [["CVE-2026-0000", "x", "x"]]},
        "references": f"[advisory]({url}).",
        "footer": {"ref": "T", "date": "today"},
    }
    pdf, _ = gen.render(data, gen.MIN_SCALE_FLOOR)
    out = tmp_path / "amp.pdf"
    out.write_bytes(pdf)
    import pymupdf
    uris = [l.get("uri") for l in pymupdf.open(str(out))[0].get_links()]
    assert url in uris, uris


def test_javascript_scheme_not_linked(tmp_path):
    """Only http/https become links; a javascript: URL must not be clickable."""
    data = {
        "title": "T: Advisory Gist",
        "banner": {"severity": "LOW", "risk": "x", "fix": "x"},
        "cves": {"columns": ["CVE", "Flaw (trigger)", "Impact"],
                 "rows": [["CVE-2026-0000", "x", "x"]]},
        "references": "[click](javascript:alert(1)).",
        "footer": {"ref": "T", "date": "today"},
    }
    pdf, _ = gen.render(data, gen.MIN_SCALE_FLOOR)
    out = tmp_path / "js.pdf"
    out.write_bytes(pdf)
    import pymupdf
    uris = [l.get("uri") or "" for l in pymupdf.open(str(out))[0].get_links()]
    assert not any("javascript" in u for u in uris), uris


def test_overflow_fails_instead_of_truncating():
    data = load("git_civn_2026_0552")
    data["gist"] = "Enormous paragraph. " * 500
    pdf, scale = gen.render(data, gen.MIN_SCALE_FLOOR)
    assert pdf is None and scale is None, "oversized content must fail, not truncate"


def test_schema_rejects_missing_required():
    errs = gen.validate_input({"title": "x", "banner": {"severity": "HIGH"}})
    assert any("cves" in e for e in errs)


def test_schema_rejects_ragged_rows():
    data = load("single_cve")
    data["cves"]["rows"].append(["CVE-2026-9999", "only two cells"])
    errs = gen.validate_input(data)
    assert any("cells" in e for e in errs)
