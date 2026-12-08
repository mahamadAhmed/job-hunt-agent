---
name: cv-tailor-and-apply
description: End-to-end job application for one posting - fit check, tailored 1-page CV and cover letter, PDF export, ATS audit, saved job description and answers, then filling the online form in the user's browser and stopping before the final Submit. Use whenever the user gives a job URL or description, or asks to prepare, tailor or apply.
---

# CV Tailor & Application Co-Pilot

## Phase 1: Load rules and check fit
1. Read `.agents/AGENTS.md`: verified facts, names, emails, standard form answers. If it is not configured, run onboarding (root `AGENTS.md`) first.
2. Search `applications_tracker.md` for the company. Tell the user about any earlier application or rejection there.
3. Fit check (Strong / Moderate / Weak): the top 5 requirements, the verified evidence for each, the real gaps, and blockers (German level, location, visa, degree, hours). If it is Weak or blocked, say so and ask before going on.

## Phase 2: Documents (strict 1 page A4 each)
1. Folder: `jobs_apply/<Company_Name>/<Role_Name>/` (ASCII, underscores).
2. Save the **full** posting text to `job_description.txt` (postings get deleted; interview prep needs it later).
3. `cv.html` from `cv_template/my_cv.html`:
   - Truthful headline for this role; reorder projects and skills by relevance; use the JD's terms only where the user really has the thing.
   - No target-company name, no photo, no signature in the CV.
4. `cover_letter.html` from `cv_template/cover_letter_template.html`:
   - ~170–220 words, 3–4 short paragraphs, left-aligned, today's date.
   - One real challenge from the JD tied to 1–2 verified projects with links.
   - No clichés (`I am writing to express`, `passionate`, `leverage`, `robust`, `seamless`, `cutting-edge`), no em/en dashes.
   - Signature: set the `<img>` `src` to the **absolute** `file:///` path of `cv_template/signature.png` (or `signature_placeholder.png`). A relative path breaks once the file is in the job folder.
5. Print both to PDF with Chrome or Edge (path from `python setup/check_setup.py`):
   ```bash
   "<chrome-or-edge>" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf="<abs folder>/cv.pdf" "file:///<abs folder>/cv.html"
   ```
   Same for `cover_letter.pdf`.

## Phase 3: Quality gate (mandatory)
```bash
python .agents/skills/ats-cv-auditor/scripts/audit_cv.py --cv-html "<folder>/cv.html" --cv-pdf "<folder>/cv.pdf" --cl-pdf "<folder>/cover_letter.pdf" --company "<Company>" --min-score 90 --keywords "<top JD keywords the user really has>"
```
Add `--banned-name "<legal name>"` if the user's legal name must not appear on documents. Fix and re-run until it exits `0`.

## Phase 4: Answers file
Write `application_answers.md` in the folder: which email is used, the name used in form fields, and every custom answer (motivation, salary, start date, hours, notice period, visa wording). Take standard answers from `.agents/AGENTS.md` so every application says the same thing. Some portals have a "short message" box instead of a cover letter upload: write a 100–150 word version.

## Phase 5: Fill the form in the user's own browser
Use the browser the user is logged into. Read `portal_notes.md` (in this skill folder) for the portal type first.
- **Email:** follow the email rule in `.agents/AGENTS.md` (e.g. full-time = personal email, Werkstudent/intern = university email).
- **Name:** legal name in official form fields if the profile says so; preferred name on documents.
- Upload `cv.pdf` and `cover_letter.pdf` from the job folder.
- **The user does these themselves (stop and ask):**
  - passwords, sign-in, account creation confirmations, one-time codes;
  - CAPTCHAs;
  - privacy-policy, data-consent and talent-pool checkboxes;
  - legal questions about work authorization, visa sponsorship, criminal record, disability, or AI-assessment opt-ins, unless the user gave the exact answer for this case;
  - any file upload the browser tool cannot reach (e.g. inside a shadow DOM).
- Cookie banners: choose "reject" / "only necessary".
- **NEVER click the final Submit / Apply / Bewerbung absenden / Confirm.** Stop on the review page, list what was filled and what is left for the user, and hand over.

## Phase 6: Tracker
Do **not** log at hand-over. Log the row in `applications_tracker.md` as `🟢 Applied` only when the confirmation email arrives (see `inbox-triage`), or when the user explicitly confirms the portal showed a success page and no email will come. Then set the role to `🟢 Applied DD.MM` in `pipeline.md`.
