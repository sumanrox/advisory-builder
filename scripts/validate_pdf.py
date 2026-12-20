#!/usr/bin/env python3
"""
validate_pdf.py - Independent structural validator for a generated Advisory Gist.

Creating a PDF file is NOT evidence of a correct document. This validator opens
the rendered PDF and checks the hard layout/content invariants, then emits a
JSON verdict. It is the gate referenced by SKILL.md: a FAIL must never be
delivered as a verified advisory.

Usage:
    python3 validate_pdf.py OUTPUT.pdf [--expect EXPECT.json]

EXPECT.json (optional) lets the caller assert content completeness, e.g.:
    {
      "cve_ids": ["CVE-2026-111760", "CVE-2026-113408"],
      "must_contain": ["CERT-In CIVN-2026-0552", "Advisory Gist"],
      "min_links": 3
    }
Every listed CVE id and string must be present in the extracted text, otherwise
the document FAILS (this catches a renderer that silently dropped a row).
"min_links" asserts at least that many clickable link annotations (references
are expected to carry embedded links). link_count is always reported.

Exit codes:
    0  PASS
    1  FAIL (one or more hard checks failed)
    2  usage / cannot open file
"""
import json
import sys

try:
    import pymupdf  # type: ignore
except ImportError:  # pragma: no cover
    import fitz as pymupdf  # type: ignore

A4_W, A4_H = 595.276, 841.89
TOL = 2.0  # pt tolerance on page size


def validate(pdf_path, expect):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        return ok

    try:
        doc = pymupdf.open(pdf_path)
    except Exception as e:
        return {"result": "FAIL", "error": f"cannot open PDF: {e}", "checks": []}

    npages = doc.page_count
    add("single_page", npages == 1, f"pages={npages}")

    page = doc[0] if npages >= 1 else None
    text = ""
    links = []
    if page is not None:
        r = page.rect
        add("a4_portrait",
            abs(r.width - A4_W) <= TOL and abs(r.height - A4_H) <= TOL,
            f"{round(r.width, 1)} x {round(r.height, 1)} pt")

        text = page.get_text("text")
        add("has_text", len(text.strip()) > 200,
            f"{len(text.strip())} chars extracted")
        add("not_blank", bool(text.strip()))

        # Layout overflow: no text bbox may cross the page boundary.
        overflow = []
        for b in page.get_text("dict")["blocks"]:
            bb = b.get("bbox")
            if not bb:
                continue
            x0, y0, x1, y1 = bb
            if x0 < -1 or y0 < -1 or x1 > r.width + 1 or y1 > r.height + 1:
                overflow.append([round(v, 1) for v in bb])
        add("no_overflow", not overflow,
            f"{len(overflow)} block(s) past page edge" if overflow else "clean")

        # Fonts must embed/resolve (standard 14 are fine; flag any 'Unnamed').
        fonts = [f[3] for f in page.get_fonts(full=True)]
        add("fonts_resolved", all(fn for fn in fonts),
            ", ".join(sorted(set(fonts))) or "none")

        # Clickable link annotations (references are expected to carry links).
        links = [l.get("uri") for l in page.get_links() if l.get("uri")]
        min_links = (expect or {}).get("min_links")
        if min_links is not None:
            add("min_links", len(links) >= min_links,
                f"{len(links)} link(s), need >= {min_links}")

    # Content completeness against expectation.
    missing_cves, missing_strings = [], []
    if expect:
        for cve in expect.get("cve_ids", []):
            if cve not in text:
                missing_cves.append(cve)
        for s in expect.get("must_contain", []):
            if s not in text:
                missing_strings.append(s)
        add("all_cves_present", not missing_cves,
            f"missing: {missing_cves}" if missing_cves else
            f"{len(expect.get('cve_ids', []))} present")
        add("required_strings_present", not missing_strings,
            f"missing: {missing_strings}" if missing_strings else "all present")

    doc.close()
    result = "PASS" if all(c["ok"] for c in checks) else "FAIL"
    return {
        "result": result, "pages": npages, "link_count": len(links),
        "missing_cves": missing_cves, "missing_strings": missing_strings,
        "checks": checks,
    }


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    pdf_path = argv[1]
    expect = None
    if "--expect" in argv:
        try:
            with open(argv[argv.index("--expect") + 1], "r", encoding="utf-8") as fh:
                expect = json.load(fh)
        except (OSError, json.JSONDecodeError, IndexError) as e:
            print(json.dumps({"result": "FAIL", "error": f"bad --expect: {e}"}))
            return 2
    report = validate(pdf_path, expect)
    print(json.dumps(report, indent=2))
    return 0 if report.get("result") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
