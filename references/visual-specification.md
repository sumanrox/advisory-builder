# Visual Specification

The immutable visual master is `assets/reference-master.pdf`. Reproduce its editorial
design, do **not** redesign it, add themes, graphics, icons or oversized headings.
`scripts/generate_pdf.py` already encodes everything below; this file documents the
measurements (for audit/maintenance) and the **input JSON schema** you must produce.

## How these values were measured

Extracted programmatically from the reference, not estimated:

```
pdfinfo reference-master.pdf                 # page size, page count
pdftotext -layout reference-master.pdf -     # reading order + column layout
pdftoppm -r 150 -png reference-master.pdf x  # render for visual inspection
python -c "import pymupdf; ..."              # per-span font/size/colour; drawing fills
```

## Page geometry (A4 portrait, 595.276 × 841.89 pt)

| Element | Value |
|---|---|
| Left / right margin | 45.4 pt each → content width **504.6 pt** |
| Top red rule | 2.0 pt line at y = 31.2 pt from top, full content width, colour RED |
| Body frame top | ~40 pt from top (below rule) |
| Footer baseline | ~34 pt from bottom; body frame bottom ~52 pt |

## Colours (exact, from drawing fills / text colour)

| Token | Hex | Use |
|---|---|---|
| NAVY | `#14213d` | title, section headings, table header fill, bold branch cells |
| RED | `#b3261e` | top rule, banner segment 1 (severity) |
| ORANGE | `#c2410c` | banner segment 2 (principal risk / attack vector) |
| GREEN | `#1e7a46` | banner segment 3 (fix) |
| BODY | `#222222` | body + table text |
| MUTED | `#5f6368` | subtitle, notes, references, sources, footer |
| ALT_ROW | `#f1f3f6` | alternating (even) table body rows |
| BORDER | `#d0d5dd` | 0.5 pt table grid lines |
| WHITE | `#ffffff` | banner + table-header text |

## Typography (Helvetica / Helvetica-Bold; Courier for monospace)

| Element | Size (pt) | Font / colour |
|---|---|---|
| Main title | 15.0 | Helvetica-Bold, NAVY |
| Section headings | 10.5 | Helvetica-Bold, NAVY |
| Summary body | 8.0 | Helvetica, BODY (bold/mono inline) |
| Subtitle | 7.4 | Helvetica, MUTED |
| Table header | 7.3 | Helvetica-Bold, WHITE on NAVY (row height ~15) |
| Table body | 7.3 | Helvetica, BODY (bold/mono inline) |
| References / sources / footer | 7.4–7.5 | Helvetica, MUTED (labels bold) |
| Technical strings | - | Courier (monospace) |

Banner: three equal thirds (168.2 pt each), height ~19 pt, white bold 7.3 text, left pad
~6 pt. Table cell padding ~4 pt L/R, ~3 pt T/B. Column proportions used by the renderer:
versions (4-col) `0.138 / 0.362 / 0.138 / 0.362`; CVEs (3-col) `0.182 / 0.605 / 0.213`;
actions (2-col) `0.135 / 0.865`.

## One-page / readability floor

The renderer auto-fits by scaling fonts and padding uniformly from 1.0 down to **0.85**
(keeps the 7.3 pt table text at ≈6.5 pt, the spec floor). If content still overflows it
**fails (exit 3)**: it never truncates, drops CVEs or spills to a second page.

## Input JSON schema (what phase 5 produces)

Minimal required: `title`, `banner`, `cves`. Everything else is optional but normally
present. Order of rendered sections is fixed (title → subtitle → banner → gist → versions →
cves → actions → references → sources → footer).

```jsonc
{
  "title": "Product: N Vulnerabilities incl. <worst>: Advisory",   // required
  "subtitle": "CERT-In <ID> (<Severity>), <pub date> | <product/release> | <N> CVEs",

  "banner": {                     // required; colours are fixed, adapt the text
    "severity": "CRITICAL",       // rendered as "CERT-IN SEVERITY: CRITICAL"
    "risk": "RCE VIA RECURSIVE CLONE; FORGE RISK",   // principal risk / attack vector
    "fix": "2.56.1 / 2.55.1 ... 2.50.2"              // rendered as "FIX: ..."
  },

  "gist_heading": "Summary",      // optional (default "Summary")
  "gist": "Dense technical executive summary ...",   // supports **bold** and `mono`

  "versions": {                   // optional; omit if truly none and say so in gist
    "heading": "Affected and Fixed Versions",
    "columns": ["Branch", "Fixed in", "Branch", "Fixed in"],   // 2 or 4 columns
    "rows": [ ["**2.56.x**", "**2.56.1**", "2.52.x", "2.52.1"], ... ],
    "note": "Backports / bundled copies / EOL caveats ..."     // optional muted line
  },

  "cves": {                       // required
    "heading": "The Six CVEs",
    "columns": ["CVE", "Flaw (trigger)", "Impact"],            // always these 3
    "rows": [
      ["CVE-2026-111760", "Root cause + trigger, specific ...", "**Remote code execution**"]
      // one row per CVE in the advisory; no CVE id -> use component/title (Case 7)
    ]
  },

  "actions": {                    // optional but recommended
    "heading": "What To Do",
    "columns": ["When", "Actions"],
    "rows": [ ["Now", "Patch / upgrade ..."], ["Developers", "..."], ... ]
    // use only relevant categories: Now / Administrators / Developers /
    // Infrastructure|CI/CD / Detect / If compromised / Plan
  },

  "references": "CERT-In <ID>; vendor advisory; release notes; cve.org; NVD; OSV; ...",
  "sources": "What came from CERT-In vs. supplementary research; verification caveats.",

  "footer": {
    "doc_title": "Advisory: <short product + worst>",   // defaults to title
    "ref": "CERT-In <ID>",
    "tlp": "TLP:CLEAR",          // OPTIONAL — include only if the source states it
    "date": "<preparation date>"
  }
}
```

### Markup
`**bold**` → bold; `` `mono` `` → Courier; `[label](https://url)` → a clickable link
(rendered in blue, no underline; only `http`/`https` schemes are allowed). Links work in any
text or cell, and are expected in `references` (and useful in `sources`). All other text is
XML-escaped, so `&`, `<`, `>`, shell commands, paths, URLs and Unicode render literally and
safely, including a `&` inside a link URL.

### Content rules enforced by judgement (not the renderer)
- Every advisory CVE appears in `cves.rows`; no silent omission of low-severity CVEs.
- Banner never claims RCE/critical/remote without evidence.
- `tlp` present only when the source establishes it; footer page is always `Page 1`.
- Fixed colours; dense, specific technical writing; no marketing or generic filler.
