---
name: ats-cv-auditor
description: Deterministic ATS-compatibility, PDF text-layer, layout, and QA auditor for CVs and cover letters. Use before finalizing or submitting any CV/resume or cover letter to verify a 90+/100 Grade A ATS score, 1-page A4 compliance, working links, zero layout tables, clean text extraction, and zero banned phrases.
---

# ATS CV & Application QA Auditor

Use this skill to verify that every generated CV and cover letter passes both **automated Applicant Tracking System (ATS) parsers** and **human technical recruiter checks** with a structural score of **90+ / 100 (Grade A)**.

## When to Use
- After creating or editing any CV HTML/PDF template or tailored job application.
- Whenever the user asks to check ATS score, test keyword coverage against a job description, or audit PDF readability.

## Automated Audit Script

Run the bundled auditor script against a CV HTML/PDF (and optional cover letter + target keywords):

```powershell
python .agents/skills/ats-cv-auditor/scripts/audit_cv.py `
  --cv-html "cv_template/cv_template.html" `
  --cv-pdf "cv_template/cv_template.pdf" `
  --min-score 90 `
  --keywords "TypeScript,React,Python,PostgreSQL,Docker"
```

With a cover letter and target company check:

```powershell
python .agents/skills/ats-cv-auditor/scripts/audit_cv.py `
  --cv-html "<folder>/cv.html" `
  --cv-pdf "<folder>/cv.pdf" `
  --cl-pdf "<folder>/cover_letter.pdf" `
  --company "<CompanyName>" `
  --min-score 90 `
  --keywords "<comma,separated,jd,keywords>"
```

## What This Auditor Verifies

### 1. Structural ATS Score (via `.agents/skills/career-ops/verify-ats.mjs`, target >= 90 / Grade A)
- **Standard semantic headings (`<h1>` + `<h2>`):** `Work Experience`, `Education`, `Projects`, `Technical Skills` (never bare `<div>` badges alone).
- **Single-column layout, zero `<table>` elements:** Layout tables and multi-column CSS (`column-count`) scramble ATS reading order. Use semantic flex/div rows instead of `<table>`.
- **ATS-safe embeddable fonts:** Prefer `Segoe UI`, `Helvetica Neue`, `Arial`, `Roboto`, `Lato`, `Open Sans`, `Calibri`, or `Georgia` (flagged fonts like `Inter` lose 5-10 pts).
- **Reachable contact details in body:** Email (`mailto:`) and phone number cleanly extractable in body text.
- **Zero hidden text / zero text baked into images / UTF-8 declared.**

### 2. Compiled PDF Layer Verification (via `PyMuPDF`)
- **Strict 1-page A4 limit** on both the CV PDF and `cover_letter.pdf`.
- **Text-layer extractability & reading order:** Ensures PDF text extracts cleanly (> 400 chars) with section headers and skills intact.
- **Clickable hyperlinks:** Verifies email, portfolio, GitHub, LinkedIn, and live project URLs resolve as PDF link annotations.
- **Document hygiene rules:**
  - CV has **0 images** (no handwritten signature, no photo) and **never** leaks the target company name.
  - Cover Letter retains the **handwritten signature image** (`>= 1` image), avoids em/en dashes, stays concise (~170-260 body words), and contains **zero banned AI clichés**.

## Useful options
- `--banned-name "<legal name>"`: fail if a name that must not appear (e.g. a legal name different from the CV name) is in either PDF.
- `--min-links 3`: minimum clickable links in the CV PDF (default 3: email, GitHub, LinkedIn). Raise to 4 if the user has a portfolio.
- `--role "<job title>"`: adds the role title to the keyword check.

## Common fixes
- **2 pages:** cut the oldest or least relevant bullet, shorten the summary, or reduce font size a little (not below ~9.5 pt).
- **Missing signature in the cover letter:** the `<img>` uses a relative path; use the absolute `file:///` path of `cv_template/signature.png`.
- **Few links:** make email, GitHub, LinkedIn and live demos real `<a href>` links.

## Pass Criteria
Do **not** present an application as ready until `audit_cv.py` exits with code `0` (`ATS Score >= 90/100 (Grade A)` and `0` critical/QA errors).
