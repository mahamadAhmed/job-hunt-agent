# Job Hunt Agent

An AI co-pilot for finding and applying to jobs in Germany. You chat with an AI agent in this folder, and it:

1. **Finds jobs** that fit your skills, cities and German level, and sorts them into *apply first / maybe / skip*.
2. **Writes a tailored 1-page CV and cover letter** for each job, checks they pass ATS scanners, and saves them as PDF.
3. **Fills in the application form** in your own browser, then **stops before Submit** so you check and send it yourself.
4. **Reads your email replies**, updates your tracker, and tells you what needs you (tests, interviews, documents, deadlines).
5. **Prepares you** for coding tests and interviews, and drafts follow-up messages.

Everything personal (profile, CVs, tracker, documents) stays on your computer and is never committed to Git.

---

## What you need

- An AI coding agent: **[Claude Code](https://claude.com/claude-code)** (recommended), Antigravity, Cursor or Codex.
- **Google Chrome** (or Microsoft Edge).
- For email features: connect your **Gmail** to the agent (Claude: Settings → Connectors → Gmail). If you apply with a university email, turn on forwarding (*Weiterleitung*) from your university mailbox to that Gmail.
- For form filling: the agent's browser extension (Claude: **Claude in Chrome**), logged into your normal Chrome.
- Optional, for wider job searches: an **[Apify](https://apify.com)** account connected to the agent (Claude: Settings → Connectors → Apify). The free plan includes a small monthly credit that renews each month; job search works without it.

You do **not** need to install Python or Node.js yourself; the agent checks and installs them on the first run.

---

## Start (10 minutes, once)

1. **Get the folder:**
   ```bash
   git clone https://github.com/mahamadAhmed/job-hunt-agent.git
   cd job-hunt-agent
   ```
   (or download the ZIP from GitHub and unzip it).
2. **Open the folder in your AI agent** (for Claude Code: run `claude` inside the folder).
3. **Paste the prompt from [`START_PROMPT.md`](START_PROMPT.md).**

The agent will then:
- run `setup/check_setup.py` and install what is missing,
- **ask for your current CV first**, read it, and ask only for what is missing (emails, visa, German level, target roles, cities, start date, salary),
- read your project code (GitHub links or folders) so your CV only says true things,
- create your private profile, your job-search settings (skills + cities) and your base CV (checked to score 90+/100),
- tell you which documents to prepare (residence permit + *Zusatzblatt*, enrollment certificate, transcripts, references).

---

## Daily use: just ask

| You say | What happens |
|---|---|
| **"Check my email"** | Reads replies, updates the tracker, archives noise, lists what you must do and by when. |
| **"Find jobs"** | Searches company job boards and the Arbeitsagentur, filters out Senior roles and German-only jobs, and writes `pipeline.md` with **Tier A** (apply first), **B** (maybe) and **C** (skipped, with the reason). |
| **"Apply to all Tier A"** or **"Apply to <link>"** | For each job: fit check → tailored CV + cover letter → PDF → quality check → fills the form → **stops before Submit**. |
| **"I got a coding test"** / **"Mock interview"** | Reads the invite (language, time limit, deadline), makes a plan, practices with you. |
| **"Who should I follow up with?"** | Finds applications waiting too long and drafts short emails / LinkedIn notes for you to send. |

A good routine: **check email → find jobs → apply to Tier A → follow up.**

### After you click Submit
Your application goes into `applications_tracker.md` **when the company's confirmation email arrives** (say "check my email"). That way the tracker only contains applications that really went through.

---

## What the agent will never do

- Click the final **Submit / Apply / Bewerbung absenden**. You always send it.
- Type your passwords, solve CAPTCHAs, or tick privacy/consent boxes. You do these.
- Answer legal questions (work permit, sponsorship, disability) unless you told it the exact answer.
- Send, reply to, or delete emails. It only drafts and archives.
- Invent skills, numbers, or experience.

---

## What's in the folder

```text
job-hunt-agent/
├── START_PROMPT.md                 ← paste this on the first run
├── AGENTS.md                       instructions for the AI (onboarding, rules, which skill to use)
├── CLAUDE.md                       points Claude Code to AGENTS.md
├── setup/check_setup.py            checks/installs requirements, links skills for Claude Code
├── applications_tracker.template.md   copied to applications_tracker.md (private) on first run
├── cv_template/                    ATS-safe CV + cover letter templates (1 page A4)
├── cv_non_tech/                    German Lebenslauf template for Minijobs / Aushilfe
├── .agents/
│   ├── AGENTS.md.example           your profile template (becomes .agents/AGENTS.md, private)
│   ├── scout_profile.example.json  your job-search settings template (skills, cities, German level)
│   └── skills/
│       ├── germany-job-scout/      find + filter + rank jobs, write pipeline.md
│       ├── cv-tailor-and-apply/    tailor documents, export PDF, fill forms (+ portal_notes.md)
│       ├── ats-cv-auditor/         PDF + ATS quality gate (1 page, links, no clichés)
│       ├── career-ops/             ATS structure + keyword scorer (verify-ats.mjs)
│       ├── inbox-triage/           read replies, update tracker, archive noise
│       ├── interview-prep/         coding tests, AI interviews, STAR stories, mock interviews
│       ├── follow-up-outreach/     follow-up emails and LinkedIn notes (drafts only)
│       └── rederive/               practice explaining your own project's design
└── .claude/skills/                 short links so Claude Code finds the skills (auto-generated)
```

**Created for you and kept private (gitignored):** `.agents/AGENTS.md`, `.agents/scout_profile.json`, `cv_template/my_cv.html`, `cv_template/signature.png`, `applications_tracker.md`, `pipeline.md`, `jobs_apply/` (one folder per application with the job description, CV, cover letter and your form answers), `documents/`, all PDFs.

---

## Tips

- **Change what jobs you see:** ask the agent to edit `.agents/scout_profile.json` (your skills and their weights, cities, German level, stacks to avoid).
- **Already have a CV design you like?** Share it during onboarding; the agent keeps the look but makes it ATS-safe.
- **Need a Minijob too?** Say "build my non-tech CV"; you get a German Lebenslauf.
- **Something not working?** Ask the agent to run `python setup/check_setup.py` and fix what it reports.
- **Get updates:** run `git pull` in the folder. Your private files (profile, CVs, tracker, documents) are gitignored, so they are not touched.

<details>
<summary>Manual commands (optional)</summary>

```bash
python setup/check_setup.py
python .agents/skills/germany-job-scout/scripts/scout_jobs.py --hide-applied --limit 40
node .agents/skills/career-ops/verify-ats.mjs cv_template/my_cv.html --min-score 90 --json
python .agents/skills/ats-cv-auditor/scripts/audit_cv.py --cv-html <cv.html> --cv-pdf <cv.pdf> --cl-pdf <cover_letter.pdf> --company "<Company>"
```
</details>

---

## Credits

- `rederive` by Eric Zou: https://github.com/EricJujianZou/rederive (MIT, included unchanged, see `.agents/skills/rederive/LICENSE`).
- `verify-ats.mjs` and its `lib/` helpers come from [career-ops](https://github.com/santifer/career-ops) by Santiago Fernández de Valderrama (MIT, see `.agents/skills/career-ops/LICENSE`).
