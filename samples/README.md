# Sample Advisory Gists (reference output)

These are **real, fact-checked, delivered** one-page A4 Advisory Gists produced by this
skill. They are the target for "what the polished end product looks like": layout,
density, banner usage, table structure, dual-reader prose, and the no-AI-slop tone.
Open the PDFs and match that bar; `../assets/reference-master.pdf` is the design template.

Each file name is `format_descriptor.pdf`. One worked example ships with its input JSON
so you can see the payload → PDF mapping.

| Sample | Input type it demonstrates | What to study in it |
|--------|----------------------------|---------------------|
| `certin-single_CIVN-2026-0591_Django.pdf` | CERT-In CIVN advisory (canonical) | banner `CERT-IN SEVERITY`, version matrix, actions |
| `ghsa-source_GHSA-pmmp-3qhp-5q86_SAP-HANA.pdf` | GitHub Security Advisory URL | GHSA → banner mapping, enterprise GHSA with no package range |
| `single-cve_Linux-Kernel_CVE-2026-98432.pdf` | A bare CVE / vendor record | CNA-JSON-driven CVSS, research framing (reachability honesty) |
| `multi-cve-grouped_VMware_VMSA-2026-0012.pdf` | Vendor advisory, several CVEs | per-CVE table, each full id present, per-score honesty |
| `many-cve-grouped_Wireshark_Dec2026_17-flaws.pdf` | CERT-In roll-up, 17 CVEs | impact-grouped table (all 17 full ids in the wide column), source over-claim corrected (mostly DoS, not RCE), NVD publish date shown in subtitle (here "not yet in NVD") |
| `exploited-kev_Cisco_ASA-FTD_CVE-2026-131524.pdf` | Vendor advisory, exploited/KEV | CVSS 10.0, KEV/in-the-wild wording, urgent actions |
| `news-sourced_PHP_Dec2026_5-critical-flaws.pdf` | Security-news article (THN) as a lead | article re-verified against primary (count/severity corrected) |
| `no-cve-threat_WebRTC-CDN-Skimmer.pdf` | No-CVE threat/campaign | `cves` table repurposed as IoC table (`cve_ids: []`), `THREAT LEVEL` banner |
| `no-cve-research_Skill-Rotsquatting_AI-agents.pdf` | No-CVE research/lab finding | lab-vs-ITW stated plainly, mechanism table, no overclaim |

## Worked input → output

Two samples ship with their input JSON (`*.input.json`):
`many-cve-grouped_Wireshark_Dec2026_17-flaws` (a 17-CVE impact-grouped table with the NVD
date in the subtitle) and the no-CVE threat example below.

`no-cve-threat_WebRTC-CDN-Skimmer.input.json` is the exact payload that renders
`no-cve-threat_WebRTC-CDN-Skimmer.pdf`:

```
python3 scripts/generate_pdf.py \
  samples/no-cve-threat_WebRTC-CDN-Skimmer.input.json out.pdf
python3 scripts/validate_pdf.py out.pdf
```

Note how it repurposes the `cves` section as a 2-column IoC table (narrow label + wide
value), sets a `THREAT LEVEL` banner, and keeps long IoC tokens in the wide column so
nothing char-wraps.
