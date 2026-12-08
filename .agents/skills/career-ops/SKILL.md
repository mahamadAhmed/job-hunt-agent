---
name: career-ops
description: Deterministic ATS structural & keyword scorer (verify-ats.mjs) for HTML CVs. Checks selectable text, semantic headings, contact reachability, single-column table-free layout, ATS-safe fonts, UTF-8 charset, and keyword coverage.
---

# career-ops ATS Scorer (`verify-ats.mjs`)

Local, zero-dependency Node.js structural ATS verifier bundled inside `.agents/skills/career-ops/`.

## Usage

Run directly from the workspace root:

```powershell
node .agents/skills/career-ops/verify-ats.mjs cv_template/cv_template.html --min-score 90 --json
```

With JD keyword coverage check:

```powershell
node .agents/skills/career-ops/verify-ats.mjs jobs_apply/<Company>/<Role>/cv.html --min-score 90 --keywords "TypeScript,React,Python,PostgreSQL,Docker" --json
```

## Self-Test

```powershell
node .agents/skills/career-ops/verify-ats.mjs --self-test
```

## Integration Rule
Typically invoked automatically by `.agents/skills/ats-cv-auditor/scripts/audit_cv.py`, which combines this HTML structural check with PyMuPDF PDF inspection.
