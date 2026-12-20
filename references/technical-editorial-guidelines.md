# Technical and Editorial Guidelines

Phase 5 writing rules. Match the reference's dense, specific, editorial style. No marketing
language, no OWASP boilerplate, no Introduction/Background/Conclusion scaffolding, no
generic filler ("an attacker can exploit this to compromise the system"). Write only what
the evidence supports; state missing information as missing.

## Full context for every reader (tech and non-tech)

The gist must stand alone for both a hands-on engineer and a manager with no prior context.
That means, in dense form, never as filler:
- **Plain-language consequence**, not just a label: say what the attacker actually gains and
  how (e.g. "leaks the user's NTLMv2 hash, which can be cracked offline or relayed to
  impersonate the user"), not merely "information disclosure".
- **Self-serviceable remediation**: a reader must be able to act without chasing the primary
  source for the basics, the *exact* fixed build/version, **which** update applies it, and
  **how to check what they are running**.
- **Actionable detection**: concrete, copy-pasteable where a reliable source provides it (a
  SIEM/EDR query, specific ports, a GPO/registry name), not just "monitor for anomalies".
- **Why it matters now**: exploitation/PoC status and any remediation deadline that genuinely
  applies, so the reader can prioritise.
When the CERT-In advisory defers detail to a vendor (e.g. a Patch Tuesday roll-up), pull
these specifics from primary sources and label them supplemental (category B), do not leave
the reader with only "apply the update".

## Plain, human writing (no AI slop)

Write like an analyst briefing a colleague, not a model filling a template. These rules
(condensed from the `humanizer` skill) apply to every piece of prose the gist emits: the
gist paragraph, table cells, notes, references and sources. The gist must pass them on its
own; if the `humanizer` skill is available, run it over the drafted prose as a final check.

- **State the fact, do not stage it.** Cut "not X but Y", dramatic one-line closers, and
  deep-sounding run-ups ("at its core", "the real question is", "let's dive in"). Do not
  rebut objections no one raised.
- **No forced triads or parallel-for-rhythm.** Group in threes only when there are genuinely
  three distinct things; otherwise vary the structure and sentence length.
- **No em or en dashes (— –) in prose.** Use a comma, colon, period or parentheses. Hyphens
  inside versions, CVE ids, commands, paths, URLs and CVSS vectors are fine (they sit in
  `mono`).
- **Cut inflation and filler.** Drop crucial, pivotal, robust, seamless, testament,
  underscores, "evolving threat landscape", and "significant/notable" without a number.
  Prefer `is`/`are`/`has` over "serves as", "represents", "stands as".
- **No borrowed authority** ("experts say", "widely regarded") unless a named source is
  cited. No chatbot residue, no "as of my knowledge", no guessing to fill a gap: if a fact is
  not in the sources, say so or leave it out.
- **Bold only the few highest-signal phrases**, never every cell or label.
- **Every sentence must add something new.** Delete any that only restate the heading, the
  banner or the previous line.

The bar: a security reader should not be able to tell the gist was machine-drafted.

## Title and subtitle

- **Title**: concise, product-focused, ending `: Advisory`, naming the worst class.
  Pattern: `Git: Six Vulnerabilities incl. RCE: Advisory`. Reflect the real advisory.
- **Subtitle**: one dense line:
  `CERT-In <ID> (<Severity>), <pub date> | <product + key release>, <vendor fix date> | <N> CVEs`.
- **Always state the NVD publication date** of the CVE(s). It is the freshness signal the
  recency gate is built on, so the reader can see the advisory is timely. Put it in the
  subtitle for a single or few CVEs (`… | NVD published <YYYY-MM-DD>`), or in the `sources`
  line for a large multi-CVE set. Use the authoritative NVD `published` date (cross-check the
  CNA `datePublished`); if the CVE is not yet in NVD, say so plainly (e.g. `not yet in NVD
  (vendor-published <date>)`) rather than omitting it.

## Banner (three fixed-colour segments)

- Segment 1 (red): `CERT-IN SEVERITY: <severity as stated>`, if CERT-In states none, say
  `NOT STATED`; do not substitute a vendor/NVD rating here.
- Segment 2 (orange): the **principal technical risk or attack vector**, short and
  evidenced (e.g. `RCE VIA RECURSIVE CLONE; FORGE RISK`). Never assert RCE/critical/remote
  without support.
- Segment 3 (green): `FIX: <fixed version(s) or remediation reference>`. If none exists,
  state that accurately (e.g. `None available - mitigate`).

## Summary (dense technical executive summary)

This is the `gist`/`gist_heading` field in the JSON; the rendered heading is **Summary**
(the default). One tight paragraph that conveys: (1) what was disclosed; (2) the most consequential
vulnerability; (3) its underlying weakness; (4) how it is triggered; (5) security impact;
(6) affected products/versions/platforms; (7) downstream/infrastructure exposure;
(8) exploitation/PoC status when verifiable. Bold the few highest-signal phrases; set
commands/versions/paths in `mono`. No repetition, no restating the table in prose.
State the impact as a **plain-language consequence** (what the attacker gains and how), and
if the obvious-looking fix is insufficient, say so explicitly (e.g. "Windows Update alone
does not fix it, the Office update is required").

## Affected and Fixed Versions

Compact matrix (two side-by-side Branch/Fixed-in pairs when it helps). Include: affected
branches/ranges; fixed release per branch; unsupported/EOL branches; upgrade requirements;
vendor/distro backports. Rules:
- Do **not** assume every version before the newest is vulnerable; respect range
  inclusivity/exclusivity.
- Distinguish upstream from distribution package versions; a lower distro version number
  may already be patched via backport (Case 11), do not flag it as vulnerable.
- No fixed release → say so plainly (Case 10). EOL branch → name it and the documented
  upgrade path (Case 12).
- If the advisory has no version matrix, derive one only from verifiable primary sources
  and label supplemental research distinctly in `note`/`sources`.
- **Be concrete and self-serviceable.** Give the *exact* fixed build/version from the vendor
  (CNA / release notes) rather than a vague "latest update", e.g. `Office LTSC 2021
  16.0.14334.21048 or later`. State **which** update delivers the fix when it is not obvious
  (e.g. Office / M365 Apps update, not Windows Update). Where it helps a non-expert, add
  **how to check the installed version** in the `note` (e.g. Outlook `File > Office Account >
  About`, or a `reg query` / `--version` command). For Patch Tuesday / roll-up advisories
  that CERT-In does not enumerate, pull the affected product families and their fixed builds
  from MSRC / the CNA and mark them supplemental.

## The CVEs (primary section: CVE | Flaw (trigger) | Impact)

One row per CVE. **CVE completeness is mandatory**: every CVE in the advisory appears; do
not drop low-severity ones to shorten the table. CVEs with a shared root cause may be
grouped compactly, but each id and its impact stay independently identifiable.

Each **Flaw (trigger)** names the actual weakness and the triggering operation/component,
with prerequisites when established. Use precise terminology where it fits the real bug:
integer overflow, out-of-bounds read/write, use-after-free, memory corruption, path
traversal, command injection, insecure deserialization, auth bypass, improper access
control, arbitrary file read/write, SSRF, RCE, etc. Name the **weakness class (CWE)** when a
source gives it (e.g. `CWE-356`). Include CVSS only when sourced (name the scorer if it
matters); add the **CVSS vector** when it carries signal (shows AV / UI / exploit-maturity),
and if authoritative sources disagree on the score, flag it as a conflict rather than picking
one (e.g. "CVSS 6.5 per the CNA; some trackers wrongly show 9.5"). State **exploitation and
PoC status explicitly and precisely** in the row when known, "exploited in the wild",
"public PoC reported", "on CISA KEV (due <date>)", never omit a known PoC or in-the-wild
status (Case 14/15). **Impact** is the concrete security consequence in plain language (what
the attacker gains and how it is used), not just a one-word label.

No CVE assigned → use the vulnerability title or disclosed component as the identifier;
never fabricate a CVE id (Case 7). Missing CVSS → omit it; never calculate/fabricate
(Case 8).

## What To Do (When | Actions)

Only relevant categories, ordered by urgency: `Now`, `Administrators`, `Developers`,
`Infrastructure / CI/CD`, `Detect`, `If compromised`, `Plan`. Make actions technically
actionable: immediate patch/upgrade with the **specific update and build** (and a note when
the obvious update is not the one that fixes it); version-specific upgrade instructions;
officially documented workarounds (clearly marked temporary vs permanent); configuration/
exposure reduction with **specifics** (named ports, GPO/registry settings, groups);
incident-response steps. For **detection**, give concrete, copy-pasteable guidance when a
reliable source provides it, a SIEM/EDR query (e.g. a Defender KQL line), exact ports, or
log fields, not just "monitor for anomalies"; IoCs only if available and clearly as
*potential*. Do not present speculative indicators as confirmed IoCs.

**Reporting obligations:** do *include* a real, applicable obligation with correct
attribution and timeframe, e.g. CERT-In's standing 6-hour incident-reporting requirement
(Section 70B / the 2022 Directions) for entities in India, or sector rules such as RBI's
6-hour reporting for regulated entities, when it genuinely applies. Never *invent* a
deadline, and do not attach a timeframe to a specific advisory as if the advisory stated it
unless it did; attribute it to the standing rule.

## References and Sources

- **References**: the original CERT-In advisory plus relevant primary sources (vendor
  advisory, release notes, cve.org, NVD, OSV, GHSA, project announcement, distro advisory).
  Keep URLs/titles/dates accurate; fabricate nothing. **Embed each as a clickable link** using
  `[title](https://url)`, for example `[StepSecurity analysis](https://www.stepsecurity.io/...)`.
  Use only real URLs you have (from the advisory or verified research); never link to a guessed
  or constructed URL. If you have a source's title but not a verified URL, cite it as plain
  text rather than inventing a link.
- **Sources**: distinguish what came directly from CERT-In from supplementary research, and
  note verification caveats (e.g. "verify fixed versions in your distribution's advisory").

## Footer

`Advisory: <short> (ref. CERT-In <ID>)  |  <TLP if established>  |  <prep date>` with
`Page 1` at right. Never invent a TLP (Case: omit if the source does not establish one).

## One-page fitting strategy (if `generate_pdf.py` returns exit 3)

Apply in order, then regenerate:
1. Remove repetition; tighten the gist; cut non-essential narrative; consolidate repeated
   remediation lines; shorten source descriptions.
2. Let the renderer scale down (it goes to the 6.5 pt readability floor automatically).
3. Group same-root-cause CVEs compactly **without losing any id or material impact**.

Never silently remove CVEs, fixed releases or material impact to force a fit. If a very
large advisory cannot be both accurate and legible on one A4 page, report that the
constraints cannot both be satisfied (Case 17) rather than shipping an unreadable or
incomplete page.

## Table columns and mid-word wrapping

`validate_pdf.py` does **not** detect a long unspaced token char-wrapping inside a narrow
cell (`CVE-2026-\n149556`, a hash split across lines, a sliced path). Rendered text reads
the same whether a line broke at a space or mid-token, so only the crop-render visual check
(Phase 9) catches it. Prevent it at authoring time:

- **Know which columns are narrow.** In the `cves` 3-column table the widths are
  `CVE` 18% / middle 60% / last 21% of the content width; the first and last are narrow. The
  `actions` table is `When` 13% / `Actions` 87%; the `versions` table's branch columns are
  narrow. Put any long unspaced token in the **wide** column, never the narrow one.
- **Keep long tokens out of narrow cells.** A full SHA-256, a long slash-path, a long
  defanged URL/domain, or a stacked CVE list belongs in the wide Flaw/Detail/Actions column,
  the full-width `gist`, or a `note` - not the CVE-id or Impact column.
- **Let tokens break where it is safe.** Natural spaces and the `/` in a grouped CVE list are
  break points; if a token has none and must sit in a narrowish cell, prefer referring to it
  ("full hash list in the vendor advisory") over inlining it.
- **For a repurposed no-CVE table,** use 2 columns (a narrow label + a wide value) so the
  indicator/value column is wide; the renderer sizes 2- and 4-column `cves` tables for this.
- **Always crop-render and look** at the banner and every table band before delivering; a
  clean `validate_pdf` PASS is necessary, not sufficient, for wrapping.
