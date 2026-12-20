# advisory-builder (`certin-advisory-gist` skill)

A Claude Code / agent **skill** that turns a security-advisory source into one
technically accurate, professionally formatted, single-page A4 **Advisory Gist** PDF.

Accepts CERT-In (CIVN/CIAD) advisories, vendor/project advisories, GitHub Security
Advisory (GHSA) URLs, bare CVE ids, and security-news articles (The Hacker News,
BleepingComputer, …) — one source or several grouped — including multi-CVE, grouped, and
no-CVE threat/research advisories. Every material claim is verified against a **primary
source** (CNA/CVE JSON, GHSA/OSV, vendor) before anything is drawn.

## Layout

```
SKILL.md                     Entry point: the full workflow and rules (read this first)
references/                  Research/validation, editorial guidelines, content audit, edge cases, visual spec
scripts/generate_pdf.py      Deterministic ReportLab renderer (JSON → one-page A4 PDF)
scripts/validate_pdf.py      Independent structural validator (delivery gate)
scripts/requirements.txt     reportlab, pymupdf
tests/                       pytest suite + fixtures
samples/                     Real delivered gists (the polished target) + one worked input→output
assets/reference-master.pdf  Design template
```

## Use

```
pip install -r scripts/requirements.txt
python3 scripts/generate_pdf.py advisory.json out.pdf
python3 scripts/validate_pdf.py out.pdf --expect expect.json
python3 -m pytest tests/ -q
```

See `SKILL.md` for the pipeline (validate → extract → primary-source verify → draft →
two-pass content audit → generate → validate → visual check) and `samples/README.md` for
what a finished gist should look like.
