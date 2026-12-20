# Content Audit Checklist (Hard Gate: Phase 6)

This is a **separate procedural phase**, not "review your answer." Produce the structured
draft first, then run **two independent passes**, correct, and **re-audit**. The PDF is
generated only after the final result is **PASS**. A **FAIL** must never be delivered as a
verified advisory. Report only concise findings and factual status, do not expose hidden
reasoning.

## Pass 1: Factual and technical validation

Compare the draft against the CERT-In advisory, vendor advisory, CVE records, fixed-release
info and primary disclosures. Confirm each:

- [ ] Advisory identifier correct
- [ ] Title accurately reflects the source
- [ ] Publication date correct (and distinct from any last-updated date, Case 19)
- [ ] Severity attribution correct (CERT-In severity, not swapped for vendor/NVD, Case 9)
- [ ] Product and vendor names correct
- [ ] All CVEs extracted; none missing; none duplicated; none mis-transcribed
- [ ] Vulnerability descriptions match the evidence
- [ ] Attack triggers correctly described; prerequisites not exaggerated
- [ ] CVSS scores and versions correct (only where sourced)
- [ ] Affected versions accurate (ranges, inclusivity/exclusivity)
- [ ] Fixed versions accurate; unsupported/EOL branches identified
- [ ] Vendor/distro backports considered (no false "vulnerable" on backported packages)
- [ ] Mitigations supported by evidence; workarounds marked temporary vs permanent
- [ ] Detection guidance technically reasonable; IoCs only if available (as *potential*)
- [ ] Incident-response recommendations appropriate; no invented reporting deadline/regulation
- [ ] Exploitation claims appropriately qualified (precise status language)
- [ ] References point to genuine sources (accurate URLs/titles/dates)
- [ ] No fabricated technical details

### Explicit CVE set comparison (mandatory)

```
CVE_SET_SOURCE = { every CVE in the CERT-In advisory }
CVE_SET_OUTPUT = { every CVE in cves.rows }
assert CVE_SET_SOURCE == CVE_SET_OUTPUT
```

They must match unless the advisory explicitly marks a CVE informational or out of its
affected-product scope, document any such exception.

## Pass 2: Adversarial editorial audit

Switch roles to an independent vulnerability-management reviewer and challenge the draft:

- Which statements are unsupported?
- Which descriptions are technically imprecise?
- Which CVEs might have been missed?
- Are any version ranges wrong, or upstream/downstream versions confused?
- Are any attack vectors exaggerated, or assumptions disguised as facts?
- Are remediation instructions incomplete?
- Is any important technical detail lost in summarisation?
- Are source conflicts concealed? Are references insufficient for the claims?
- Is the executive summary misleading? Is severity presentation accurate?
- Is exploitation status appropriately qualified?
- Has any unsupported regulatory requirement been introduced?

### Reader-context completeness (tech and non-tech)

The gist must be actionable on its own for both audiences. Confirm:

- [ ] Impact is stated as a **plain-language consequence** (what the attacker gains and how),
      not just a one-word label
- [ ] Remediation is **self-serviceable**: the exact fixed build/version is given, **which**
      update applies it is clear (incl. a note when the obvious update is not the fix), and
      where it helps, **how to check the installed version**
- [ ] **PoC / in-the-wild / KEV status** is stated when known (not silently omitted)
- [ ] **Detection** is concrete where a source allows (query / ports / log fields), not just
      "monitor for anomalies"
- [ ] **CWE and CVSS vector** included when sourced; score conflicts flagged, not resolved by
      guess
- [ ] Any genuinely-applicable **reporting obligation** (e.g. CERT-In 6-hour / Section 70B,
      RBI) is included with correct attribution, and none is invented
- [ ] Where CERT-In defers to a vendor (roll-up), the deferred specifics were pulled from a
      primary source and labelled supplemental, not left as "apply the update"

### Plain-writing pass (no AI slop)

Per the "Plain, human writing" rules in `technical-editorial-guidelines.md`:

- [ ] No staging: no "not X but Y", dramatic closers, or "at its core / the real question"
- [ ] No em/en dashes in prose; no forced triads; sentence length varies
- [ ] No filler/inflation words (crucial, pivotal, robust, testament, "evolving landscape");
      `is`/`are`/`has` preferred over "serves as / represents / stands as"
- [ ] No borrowed authority without a named source; no chatbot residue; no knowledge-cutoff
      disclaimers or gap-filling guesses
- [ ] Bold used only on high-signal phrases; every sentence adds something new

Correct every defect found. If a material issue cannot be resolved, disclose it in the
output (gist/sources) rather than converting it into a definitive claim.

## Re-audit and audit record

After corrections, repeat the relevant Pass-1/Pass-2 checks. Keep an internal record:

```
Total CVEs identified      : N
Total CVEs validated       : N
Missing CVEs               : [...]      (must be empty, or documented exception)
Duplicate CVEs             : [...]      (must be empty)
Claims requiring correction: [...]
Unresolved issues          : [...]      (if non-empty -> disclose in output)
Source verification status : A/B/C counts
FINAL AUDIT RESULT         : PASS | FAIL
```

`FINAL AUDIT RESULT = FAIL` → do not generate a verified PDF; report what is missing or
unresolved and stop. Only `PASS` proceeds to phase 7 (generation), which is then checked
again independently by `validate_pdf.py` (phase 8) and visually (phase 9).
