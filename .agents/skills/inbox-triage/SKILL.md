---
name: inbox-triage
description: Check the connected mailbox for replies to job applications, update applications_tracker.md (confirmations, assessments, interviews, document requests, rejections), archive mail that needs no action, and report what the user must do next with deadlines. Use when the user says "check my email", "triage my inbox", "any replies?" or "update the tracker".
---

# Inbox Triage

Read replies to applications, keep `applications_tracker.md` true, and tell the user only what needs them.

## 1. Read
1. Load `.agents/AGENTS.md` (both email addresses: personal and university).
2. With the mail connector (Gmail plugin / MCP), list inbox threads since the last triage (default: last 7 days). Include mail forwarded from the university address.
3. Open every thread that could be about a job: confirmations, ATS senders (Workday, Personio, SmartRecruiters, Greenhouse, Ashby, Lever, join.com, HackerRank, Codility), recruiters, rejections, interview invites.

## 2. Classify each thread
| Type | Signs | Tracker action |
|---|---|---|
| **Confirmation** | "Thank you for applying", "Eingangsbestätigung" | Add the row as `🟢 Applied` if it is not there yet (this is the proof it was sent). |
| **Assessment** | HackerRank, Codility, take-home, AI interview | `🔵 Assessment` + deadline in Notes. |
| **Interview** | Invite, scheduling link, call request | `🟣 Interview` + date/time in Notes. |
| **Documents requested** | "please submit", residence permit, transcript, Immatrikulation | `🔵 Docs requested` + what exactly. |
| **Account step** | "confirm your email/identity/profile" | No status change; list it as an action. |
| **Rejection** | "leider", "unfortunately", "not move forward" | Move the row to Closed as `🔴 Rejected`. |
| **Offer** | Contract, offer letter | `🏆 Offer`. |
| **Not important** | Newsletters, job-board marketing, social notifications, no-reply bounces already handled | Archive. |

Match a reply to the right row by company **and** role; one company can have several rows.

## 3. Read assessment and interview invites closely
Write these into the tracker Notes and the report, because missing one costs the round:
- **Format** (live / take-home / AI voice interview / proctored test), **duration**, and whether it can be paused.
- **Allowed programming language** for coding tests. It is often fixed by team (for example Java/C++ only for core engineering, Python for AI/ML). Warn the user if it is not their main language.
- **Deadline** (if it says "within 2 weeks of the invite", compute the date from the email date).
- Tools, browser, camera/mic rules, single-tab rules.
Then offer the `interview-prep` skill.

## 4. Archive, never delete
- Archive (remove from inbox) only mail classified as Confirmation already logged, Rejection already logged, or Not important.
- **Never delete or trash mail.** Never archive anything that still needs the user (account steps, deadlines, security alerts, housing, payments).
- Never reply to, forward or send any email without the user's explicit OK.

## 5. Report (short)
1. **Needs you** (numbered, most urgent first): what, where (link), and the deadline.
2. **Security / accounts**: new sign-in alerts, app access grants; tell the user to verify it was them.
3. **Progress**: assessments, interviews, document requests.
4. **Rejections** logged.
5. **Archived**: count and kinds.
6. Updated tracker totals (active / closed).
