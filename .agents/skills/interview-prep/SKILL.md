---
name: interview-prep
description: Prepare for a coding assessment, AI/recorded interview, recruiter call, technical or behavioral interview for one application, using the saved job description and the candidate's verified profile. Builds a prep plan to the deadline, STAR stories from real projects, honest answers for gaps, practice problems in the allowed language, and questions to ask. Use when the user says "prepare me for the interview", "I got a coding test", "mock interview" or an invite arrives.
---

# Interview & Assessment Prep

## 1. Gather facts first (never guess them)
1. The invite email: format, duration, allowed language(s), deadline, tools, rules (proctoring, single tab, no pause).
2. `jobs_apply/<Company>/<Role>/job_description.txt`, `cv.pdf`, `cover_letter.pdf`, `application_answers.md`. The JD is the source for likely questions, even if the posting is gone online.
3. `.agents/AGENTS.md` for verified experience, projects and numbers.
If the language or deadline is unclear, say so and ask the user to check the invite. Do not assume.

## 2. Plan to the deadline
Give a day-by-day plan from today to the deadline that fits the user's time. Put the hardest part first.

## 3. By format
**Coding assessment (HackerRank, Codility, CodeSignal):**
- Practice only in the **allowed language**. If it is not the user's main language, start with a syntax refresher (collections, strings, sorting, maps, I/O) before problems.
- Typical topics: arrays/strings, hash maps, two pointers, sliding window, stacks/queues, BFS/DFS, binary search, heaps, simple DP, SQL if the role uses it.
- Give problems one at a time; let the user solve; review complexity and edge cases. Do not hand over full solutions before an attempt.
- Remind: read all questions first, solve the easiest fully, test edge cases, do not leave the tab.

**AI voice / recorded interview:** 60–90 second answers, think out loud, structure (situation → action → result). Rehearse out loud with a timer.

**Recruiter call:** motivation for this company, availability and hours (Werkstudent: max 20h/week in semester), start date, salary range, work permit status, German level. Answers must match `application_answers.md`.

**Technical / hiring manager:** walk through 2–3 projects from `AGENTS.md` deeply (architecture, trade-offs, what broke, what you would change). The `rederive` skill helps the user rebuild the design reasoning of their own repo.

**Behavioral:** 5–6 STAR stories from real experience: conflict, failure, ownership, learning fast, teamwork, deadline pressure.

## 4. Honest gaps
For each JD requirement the user lacks, write a true answer: what is close, how they would learn it, and a concrete step already taken. Never invent experience.

## 5. Questions to ask
3–5 specific questions from the JD and team (onboarding, stack, what success looks like after 3 months, how the team works with students).

## 6. Save
Save the plan and stories to `jobs_apply/<Company>/<Role>/interview_prep.md`. Add the date of the round to the tracker Notes.

## Mock mode
On "mock interview": ask one question at a time, wait for the answer, give short feedback (what was strong, what to tighten), then the next question. End with the 3 things to improve.
