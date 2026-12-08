#!/usr/bin/env python3
"""
Deterministic ATS & Application QA Auditor.
Combines career-ops/verify-ats.mjs (0-100 structural score + keyword coverage)
with PyMuPDF PDF inspection for 1-page compliance, text extractability, links,
signature checks, name/company hygiene, and cover-letter anti-cliche checks.
"""

import argparse
import json
import os
import subprocess
import sys

from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    print("ERROR: PyMuPDF (fitz) is required. Install with: pip install pymupdf", file=sys.stderr)
    sys.exit(2)

VERIFY_ATS_JS = str(Path(__file__).resolve().parents[2] / "career-ops" / "verify-ats.mjs")

BANNED_PHRASES = [
    "i am writing to express",
    "i am thrilled to apply",
    "i am passionate about",
    "perfectly aligns",
    "directly matches",
    "aligns closely",
    "matches my hands-on background",
    "your day-to-day focus on",
    "i am confident that",
    "perfect fit",
    "fast learner",
    "cutting-edge",
    "state-of-the-art",
    "leverage",
    "spearheaded",
    "seamless",
    "robust",
    "dynamic",
    "synergy",
    "enterprise-grade",
    "mission-critical",
    "production-ready",
    "furthermore",
    "moreover",
    "additionally",
]


def run_ats_html_check(cv_html: str, min_score: int, keywords: str | None, role: str | None) -> tuple[bool, dict]:
    if not os.path.exists(VERIFY_ATS_JS):
        return False, {"error": f"verify-ats.mjs not found at {VERIFY_ATS_JS}"}

    cmd = ["node", VERIFY_ATS_JS, cv_html, "--min-score", str(min_score), "--json"]
    if keywords:
        cmd.extend(["--keywords", keywords])
    if role:
        cmd.extend(["--role", role])

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return False, {"error": "Node.js is not installed or not on PATH (needed for verify-ats.mjs). Install Node 18+."}
    raw = proc.stdout.strip()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return False, {"error": "Failed to parse verify-ats.mjs JSON output", "stdout": raw, "stderr": proc.stderr}

    return proc.returncode == 0, data


def audit_cv_pdf(cv_pdf: str, company: str | None, banned_name: str | None = None, min_links: int = 3) -> list[str]:
    errors = []
    if not os.path.exists(cv_pdf):
        return [f"CV PDF not found: {cv_pdf}"]

    doc = fitz.open(cv_pdf)
    if len(doc) == 0:
        return ["CV PDF has no pages"]
    if len(doc) != 1:
        errors.append(f"CV PDF must be strictly 1 page (found {len(doc)} pages)")

    page = doc[0]
    text = page.get_text("text")
    if len(text.strip()) < 400:
        errors.append(f"CV PDF text layer too short ({len(text.strip())} chars) — possible rasterization issue")

    if banned_name and banned_name.lower() in text.lower():
        errors.append(f"CV PDF contains restricted name '{banned_name}'")

    if company and company.lower() in text.lower():
        errors.append(f"CV PDF leaks target company name '{company}'")

    imgs = page.get_images()
    if len(imgs) > 0:
        errors.append(f"CV PDF contains {len(imgs)} image(s); CV must not include signature or photo")

    links = page.get_links()
    if len(links) < min_links:
        errors.append(f"CV PDF has only {len(links)} clickable link(s); expected at least {min_links} (email, GitHub, LinkedIn, portfolio)")

    print(f"[CV PDF] Pages: {len(doc)} | Chars: {len(text.strip())} | Links: {len(links)} | Images: {len(imgs)}")
    return errors


def audit_cl_pdf(cl_pdf: str, banned_name: str | None = None) -> list[str]:
    errors = []
    if not os.path.exists(cl_pdf):
        return [f"Cover Letter PDF not found: {cl_pdf}"]

    doc = fitz.open(cl_pdf)
    if len(doc) == 0:
        return ["Cover Letter PDF has no pages"]
    if len(doc) != 1:
        errors.append(f"Cover Letter PDF must be strictly 1 page (found {len(doc)} pages)")

    page = doc[0]
    text = page.get_text("text")
    # A broken <img> prints as Chrome's tiny "missing image" icon (about 16x16 px), so only
    # count images larger than an icon as a real signature.
    imgs = [img for img in page.get_images(full=True) if img[2] > 32 or img[3] > 32]
    if len(imgs) < 1:
        errors.append("Cover Letter PDF is missing the signature image (use an absolute file:/// path to the signature PNG in cover_letter.html)")

    if banned_name and banned_name.lower() in text.lower():
        errors.append(f"Cover Letter PDF contains restricted name '{banned_name}'")

    low = text.lower()
    found_banned = [p for p in BANNED_PHRASES if p in low]
    if found_banned:
        errors.append(f"Cover Letter contains banned AI clichés: {', '.join(found_banned)}")

    if "—" in text or "–" in text:
        errors.append("Cover Letter contains em-dash or en-dash characters")

    word_count = len(text.split())
    print(f"[CL PDF] Pages: {len(doc)} | Total Words: {word_count} | Signature Images: {len(imgs)} | Links: {len(page.get_links())}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit CV ATS score and compiled PDF quality.")
    parser.add_argument("--cv-html", required=True, help="Path to CV HTML file")
    parser.add_argument("--cv-pdf", help="Path to compiled CV PDF file")
    parser.add_argument("--cl-pdf", help="Path to compiled Cover Letter PDF file")
    parser.add_argument("--company", help="Target company name (verified absent from CV)")
    parser.add_argument("--banned-name", help="Optional restricted name (e.g. separate legal name) to verify absent from PDFs")
    parser.add_argument("--keywords", help="Comma-separated JD keywords for coverage check")
    parser.add_argument("--role", help="Target role title for keyword check")
    parser.add_argument("--min-score", type=int, default=90, help="Minimum ATS score (default: 90)")
    parser.add_argument("--min-links", type=int, default=3, help="Minimum clickable links in the CV PDF (default: 3)")
    args = parser.parse_args()

    all_errors = []

    ats_ok, ats_data = run_ats_html_check(args.cv_html, args.min_score, args.keywords, args.role)
    if "error" in ats_data:
        all_errors.append(ats_data["error"])
    else:
        score = ats_data.get("score", 0)
        grade = ats_data.get("grade", "?")
        issues = ats_data.get("issues", [])
        kw = ats_data.get("keywordCoverage")
        print(f"[ATS HTML] Score: {score}/100 ({grade}) | Threshold: {args.min_score}")
        for iss in issues:
            print(f"  - [{iss.get('severity', 'info')}] {iss.get('message', '')}")
        if kw:
            print(f"[ATS Keywords] Matched {kw.get('found', 0)}/{kw.get('total', 0)} ({kw.get('percent', 0)}%)")
            if kw.get("missing"):
                print(f"  Missing keywords: {', '.join(kw['missing'])}")
        if not ats_ok:
            all_errors.append(f"ATS check failed (score {score}/100 < {args.min_score} or critical issue present)")

    if args.cv_pdf:
        all_errors.extend(audit_cv_pdf(args.cv_pdf, args.company, args.banned_name, args.min_links))

    if args.cl_pdf:
        all_errors.extend(audit_cl_pdf(args.cl_pdf, args.banned_name))

    if all_errors:
        print("\nAUDIT FAILED:")
        for e in all_errors:
            print(f"  [X] {e}")
        return 1

    print("\nAUDIT PASSED: All ATS and document quality checks succeeded!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
