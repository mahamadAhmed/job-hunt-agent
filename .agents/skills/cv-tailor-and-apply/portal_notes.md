# Portal Notes (what works, where to hand over)

Practical notes for filling application portals with a browser agent. Add to this file when you learn something new.

## General
- Read the whole page as text first (page text / accessibility tree), then fill. Screenshots can be blocked on some portals; text reading usually still works.
- After every page, re-read it to check what was saved and whether errors appeared.
- Many portals save progress. If the tab or session is lost, reopen the same URL and continue.
- Required fields marked `*` that the profile cannot answer truthfully: stop and ask the user.

## Workday (`*.myworkdayjobs.com`)
- Account per company; the user signs in or creates it (password + email confirmation).
- Text fields: find the input by its `id`/`data-automation-id`, focus it, then type. Setting `.value` by script is often not saved.
- Dropdowns: click the button, then click the `[role=option]` with the right text.
- Multi-select "How did you hear about us": type into the search box, press Enter, click the result.
- Next page: the button with `data-automation-id="pageFooterNextButton"`.
- "My Experience" can auto-fill from the CV; check each entry for wrong dates or titles.
- Voluntary disclosures and self-identification: the user answers.

## SmartRecruiters (`jobs.smartrecruiters.com`)
- The CV upload sits inside a shadow DOM that browser tools often cannot reach: ask the user to upload `cv.pdf`.
- Fill the rest after the upload; the parser may overwrite fields, so check them.

## SAP SuccessFactors (`career*.successfactors.*`, `jobs.sap.com`-style)
- Pages can be hard to read for agents (iframes, dynamic loading). If text reading fails, give the user the prepared answers from `application_answers.md` and let them fill it.

## Personio, Ashby, Greenhouse, Lever, join.com, Recruitee, Teamtailor
- Usually one page, no account. Upload, fill, check the consent box is left for the user, stop before Submit.
- Ashby / Greenhouse sometimes add a free-text "Why us?" box: use the short message from `application_answers.md`.

## LinkedIn Easy Apply / Indeed Apply
- Uses the user's logged-in profile. Check that the right CV is selected (upload the tailored one).
- Screening questions (years of experience with X): answer only with verified numbers.

## Arbeitsagentur
- Many postings link to the company's own portal or give an email address. For email applications, write the email as a draft for the user; never send it.
