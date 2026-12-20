<div align="center">

# 📄 advisory-builder

### Turn any security advisory into a polished, verified, one-page A4 **Advisory Gist**

*CERT-In · vendor advisories · GHSA · bare CVEs · security-news articles → one clean PDF*

![tests](https://img.shields.io/badge/tests-31%20passing-brightgreen)
![python](https://img.shields.io/badge/python-3.x-blue)
![output](https://img.shields.io/badge/output-single%20page%20A4%20PDF-informational)
![sources](https://img.shields.io/badge/sources-CERT--In%20%7C%20vendor%20%7C%20GHSA%20%7C%20CVE%20%7C%20news-orange)
![license](https://img.shields.io/badge/license-MIT-green)

</div>

---

> [!IMPORTANT]
> **If you are an AI agent, start with [`AGENTS.md`](AGENTS.md), then read [`SKILL.md`](SKILL.md).**
> Those two files are your operating instructions. This README is the human overview.

---

## What it does

`advisory-builder` (the `certin-advisory-gist` skill) takes a security-advisory **source**
and produces **one** technically accurate, professionally formatted, single-page A4
**Advisory Gist** PDF — readable by both a security engineer and a non-technical manager.

Every material claim is **verified against a primary source** (the CVE/CNA JSON, the GHSA
record, OSV, or the vendor bulletin) *before* anything is rendered. A news article is only
ever a lead — never a source of truth.

| Accepts | Example |
|---------|---------|
| 🏛️ CERT-In advisory | `cert-in.org.in` CIVN/CIAD |
| 🏢 Vendor / project advisory | Cisco, VMware, SAP, Oracle, IBM, PHP, Node.js … |
| 🐙 GitHub Security Advisory | `github.com/advisories/GHSA-xxxx` |
| 🔖 A bare CVE id | `CVE-2026-XXXXX` |
| 📰 Security-news article (lead only) | The Hacker News, BleepingComputer |
| 🧩 Several at once | grouped into one gist, or built separately |

Supports **multi-CVE**, **grouped**, and **no-CVE threat/research** advisories (the table is
repurposed as an IoC / attack-chain / mechanism table).

## The pipeline

```mermaid
flowchart LR
    A[Source URL / CVE] --> B[Classify & dedup]
    B --> C[Extract]
    C --> D[Primary-source verify<br/>CNA JSON · GHSA · OSV · vendor]
    D --> E[Draft JSON]
    E --> F{Two-pass<br/>content audit}
    F -->|PASS| G[generate_pdf.py]
    F -->|FAIL| E
    G --> H[validate_pdf.py<br/>structural gate]
    H --> I[Crop-render<br/>visual check]
    I --> J[📄 Deliver]
```

## Repository layout

```
AGENTS.md                    👈 Agent entrypoint: what to do with this repo
SKILL.md                     👈 Full workflow, phases, and non-negotiable rules
references/                  Research/validation · editorial guidelines · content audit · edge cases · visual spec
scripts/
  ├── generate_pdf.py        Deterministic ReportLab renderer (JSON → one-page A4 PDF)
  ├── validate_pdf.py        Independent structural validator (the delivery gate)
  └── requirements.txt       reportlab, pymupdf
tests/                       pytest suite (31) + fixtures
samples/                     Real delivered gists per input type + one worked input→output
assets/reference-master.pdf  Design template
```

## Quickstart

```bash
pip install -r scripts/requirements.txt

# Build a gist from a JSON payload
python3 scripts/generate_pdf.py advisory.json out.pdf

# Gate it (must print PASS)
python3 scripts/validate_pdf.py out.pdf --expect expect.json

# Run the suite
python3 -m pytest tests/ -q
```

## Input shape (JSON)

**Required:** `title`, `banner`, `cves`  ·  **Optional:** `subtitle`, `gist`, `versions`,
`actions`, `references`, `sources`, `footer`

```jsonc
{
  "title": "Vendor Product: Worst Flaw (CVE-…): Advisory",
  "banner": {
    "severity_label": "SEVERITY (Cisco / CVSS 3.1)",  // default "CERT-IN SEVERITY"
    "severity": "CRITICAL (CVSS 9.8)",                 // red
    "risk": "PRE-AUTH RCE VIA …",                      // orange
    "fix": "Upgrade to 1.2.3"                          // green
  },
  "gist": "One tight paragraph: what the attacker gains, how, impact, affected, exploitation status.",
  "cves": { "columns": ["CVE","Flaw (trigger)","Impact"], "rows": [["CVE-2026-…","…","…"]] }
}
```

Inline markup in any text/cell: `**bold**`, `` `mono` ``, `[label](https://url)`.
For a **no-CVE threat advisory**, repurpose `cves` as a 2-column IoC table and set
`cve_ids: []` in `expect.json`.

## What a finished gist looks like

Open [`samples/`](samples/) — real delivered gists, one per input type, plus one shipped
**with its input JSON** so you can see the payload → PDF mapping. Match that bar.
`assets/reference-master.pdf` is the design template.

## The non-negotiables

- ✅ **Verify every material fact** against a primary source. Never invent a CVE, score, version, date, or exploitation status.
- 🚫 **No contradictions, no cliffhangers.** Flag genuine source conflicts; don't guess.
- 🧑‍🤝‍🧑 **Write for both a technical and a non-technical reader.** The page must stand alone.
- 🧼 **No AI slop.** Plain human prose; a security reader shouldn't be able to tell it was machine-drafted.
- 📐 **No mid-word/column wrapping.** `validate_pdf` can't see it — the crop-render visual check catches it.
- ♻️ **Dedup** across prior builds and within a batch before building.

> Full detail lives in [`SKILL.md`](SKILL.md) and [`references/`](references/).

## License

[MIT](LICENSE) © 2026 Suman Roy.
