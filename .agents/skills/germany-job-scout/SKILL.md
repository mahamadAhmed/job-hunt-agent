---
name: germany-job-scout
description: Find English-friendly tech jobs in Germany (Werkstudent, internship, junior, full-time) from official ATS APIs (Greenhouse, Ashby, Lever, Personio, Teamtailor, Recruitee, SmartRecruiters, Workday, Arbeitnow, Bundesagentur für Arbeit) and job-alert emails, ranked by the candidate's own skills and cities, filtered for seniority and German-level blockers, deduplicated against applications_tracker.md, and sorted into pipeline.md as Tier A / B / C. Use when the user says "find jobs", "search for Werkstudent roles" or "what should I apply to next?".
---

# Germany Job Scout

## 0. Before searching
- `.agents/AGENTS.md` must say `PROFILE_STATUS: CONFIGURED` and `.agents/scout_profile.json` must exist. If not, run onboarding (root `AGENTS.md`) first: the ranking comes from the user's CV.
- To change what is ranked high (skills, cities, German level, role types), edit `.agents/scout_profile.json` (format: `.agents/scout_profile.example.json`).

## 1. Collect
**a) ATS APIs (script):**
```bash
python .agents/skills/germany-job-scout/scripts/scout_jobs.py --hide-applied --limit 40
```
Flags:
- `--include-intern-only`: only Werkstudent / intern / junior titles.
- `--hide-german-blockers`: drop postings that need B2+ German (ignored automatically if the profile says B2+).
- `--alerts-file <path>`: also parse job-alert emails (see b).
- `--companies-file <json>`: scan your own list `[{"name": "...", "ats": "greenhouse|ashby|lever|personio|teamtailor|recruitee|smartrecruiters", "slug": "..."}]` instead of the built-in list.
- `--use-jobspy`: public LinkedIn/Indeed search (needs `pip install python-jobspy`; uses `jobspy_location` and `jobspy_queries` from the profile).
- `--no-workday`: skip the slower Workday portals.
Output: `daily_job_shortlist.md`.

**b) Job-alert emails (optional):** with the mail connector, search e.g.
`from:jobalerts-noreply@linkedin.com OR from:alert@indeed.com OR subject:("job alert" OR "new jobs" OR Stellenangebot) newer_than:14d`,
save the plain-text bodies one after another to `job_alerts.txt`, then add `--alerts-file job_alerts.txt`.

**c) Other sources the agent can query directly:**
- Bundesagentur für Arbeit: `GET https://rest.arbeitsagentur.de/jobboerse/jobsuche-service/pc/v6/jobs?was=<query>&wo=<city>&angebotsart=1&veroeffentlichtseit=21` with header `X-API-Key: jobboerse-jobsuche` (`angebotsart=1` jobs, `4` internships; Werkstudent: put it in `was`).
- LinkedIn public guest pages (no login): `https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords=<q>&location=Germany&f_TPR=r604800&start=0`, then `.../jobs-guest/jobs/api/jobPosting/<id>` for the full text. Go slowly; stop if blocked.
- An Indeed connector, if one is installed.
- An Apify connector, if one is installed (optional): job-board scraper Actors (LinkedIn, Indeed, StepStone) for wider searches. Runs use the user's Apify credit, so tell the user which Actor and roughly how many results before running it, and keep runs small. The free plan's credit renews every month.

## 2. Filter (read the full description, not just the title)
Drop a posting if any is true, and keep the reason:
- Senior / Lead / Staff / Principal / Head / Manager, or more years of experience than the profile can honestly meet.
- Needs German above the user's level (`fließend`, `verhandlungssicher`, `sehr gute Deutschkenntnisse`, C1/C2, often B2).
- Needs a work permit the user does not have (e.g. Swiss jobs), security clearance, or a degree they lack.
- Already in `applications_tracker.md` (same company + same role). A different role at the same company is allowed but must be flagged.
- Posted more than ~3 weeks ago, or already closed.

## 3. Sort into `pipeline.md`
Write or update `pipeline.md` (gitignored) with three tables:
- **Tier A: apply first.** Strong stack match, English OK, realistic level. Columns: `# | Company | Role | Type | Location | Why it fits / Risk | Link | Status`.
- **Tier B: after A.** Good role with one clear gap. Columns: same, with `Gap` instead of `Why it fits`.
- **Tier C: skipped.** `Company | Role | Reason`.
Status values: `⬜ New` → `🟡 Docs ready` → `🟢 Applied DD.MM` (only after the confirmation email; see `inbox-triage`) or `⏭️ Skipped (reason)`.
If the same team posts two similar roles, pick one and skip the other.

## 4. Report
Show Tier A first (max ~10) with one line each on why, then the Tier B count and the top skip reasons. Ask which ones to prepare, or prepare all of Tier A if the user already said so.
