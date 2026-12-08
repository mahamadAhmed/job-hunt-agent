#!/usr/bin/env python3
"""
Germany Tech Job Scout v3 (Multi-ATS Corporate + Startup Aggregator & Job-Alert Email Parser).

Zero-ban automated job discovery and smart screening for English-friendly
Software Engineering, Full-Stack, Backend, and AI roles in Germany:
  - Official Startup/Scaleup ATS APIs: Ashby, Greenhouse, Lever, Recruitee, Arbeitnow
  - Official Corporate ATS Portals: SmartRecruiters, Personio XML, Teamtailor RSS, Workday
  - Optional job-alert emails (--alerts-file): LinkedIn Job Alerts, SAP/jobs2web (KUKA, etc.), Indeed
  - Optional python-jobspy (--use-jobspy)

Deduplicates against applications_tracker.md, filters German B2/C1/C2 and German-language
postings, screens seniority, and ranks by the candidate's own stack and cities, read from
.agents/scout_profile.json (created during onboarding from the candidate's CV).
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
import html
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


# ==============================================================================
# VERIFIED COMPANY REGISTRIES (ALL SOURCES)
# ==============================================================================

GREENHOUSE_SLUGS = [
    "celonis", "personio", "n26", "flix", "constellr", "helsing", "contentful",
    "deliveryhero", "hellofresh", "scalablecapital", "traderepublic", "forto",
    "sennder", "mambu", "getyourguide", "omio", "taxfix", "sumup", "wolt",
    "klarna", "adyen", "stripe", "datadog", "elastic", "gitlab", "cloudflare",
    "figma", "miro", "canva", "sentry", "grafana", "clickhouse", "mistral",
    "huggingface", "babbel", "freeletics", "komoot", "soundcloud", "ableton",
    "vinted", "auto1", "check24", "zalando", "pleo", "qonto", "moss", "payhawk",
    "deel", "remote", "leapsome", "factorial", "pipedrive", "zendesk", "intercom",
    "hubspot", "mongodb", "snowflake", "confluent", "snyk", "okta", "tailscale",
    "jetbrains", "autodesk", "adobe", "spotify", "innogames", "wooga", "airbyte",
    "dbt", "retool", "airtable", "notion", "pitch", "blinkist", "coachhub", "ada",
    "clue", "chrono24", "home24", "westwing", "idealo", "flink", "picnic",
    "raisin", "clark", "wefox", "feather", "ottonova", "kaiahealth", "avi-medical",
    "cargoone", "hive", "choco", "holidu", "hometogo", "limehome", "numa",
    "simpleclub", "gostudent", "preply", "lingoda", "isaraerospace", "marvelfusion",
    "databricks", "finn", "alasco", "usercentrics",
]

ASHBY_SLUGS = [
    "doctolib", "comena", "knowunity", "uncountable", "enpal", "thorit", "taktile",
    "n8n", "langfuse", "parloa", "elevenlabs", "synthesia", "linear", "notion",
    "supabase", "vercel", "posthog", "retool", "attio", "clay", "resend", "clerk",
    "cal", "dub", "neon", "qdrant", "weaviate", "langchain", "cohere", "perplexity",
    "blackforestlabs", "legora", "harvey", "glean", "cursor", "replit", "checkly",
    "dash0", "sentry", "plain", "kapa", "mintlify", "fern", "speakeasy", "prisma",
    "convex", "liveblocks", "raycast", "tailscale", "ory", "deepl", "arx-robotics",
    "quantum-systems", "hive", "choco", "cargoone", "forto", "sennder", "1komma5grad",
    "moss", "pleo", "qonto", "payhawk", "pennylane", "lago", "polar", "mollie",
    "babbel", "blinkist", "coachhub", "preply", "ada", "clue", "tacto", "alasco",
    "finn", "usercentrics", "plancraft", "comstruct", "dataguard", "zauber", "cosuno",
    "reonic", "beo-energy", "statista", "lovable", "sanovio", "tactiq", "lyceum",
]

LEVER_SLUGS = [
    "mistral", "cohere", "huggingface", "n26", "celonis", "personio", "getyourguide",
    "omio", "flix", "forto", "sennder", "taxfix", "enpal", "sumup", "klarna",
    "deepl", "babbel", "doctolib", "freeletics", "komoot", "vinted", "auto1",
    "pleo", "qonto", "moss", "leapsome", "factorial", "pipedrive", "spotify",
    "soundcloud", "ableton", "zalando", "deliveryhero", "hellofresh", "check24",
    "contentful", "mambu", "raisin", "clark", "wefox", "holidu", "hometogo",
]

RECRUITEE_SLUGS = [
    ("TYTAN Technologies", "tytantechnologiesgmbh"),
]

# Official corporate ATS feeds verified to return Germany openings cleanly
SMARTRECRUITERS_COMPANIES = [
    ("Bosch Group", "BoschGroup"),
    ("Continental", "Continental"),
    ("ALTEN Germany", "Alten"),
    ("Devoteam", "Devoteam"),
]

PERSONIO_SLUGS = [
    ("codecentric AG", "codecentric"),
    ("Everphone", "everphone"),
    ("Prewave", "prewave"),
    ("Clark", "clark"),
    ("Pleo", "pleo"),
    ("Vivid Money", "vivid"),
]

TEAMTAILOR_SLUGS = [
    ("Huawei Munich Research", "huawei"),
]

# Workday tenants must be queried gently (sequentially with brief delay to prevent HTTP 429)
WORKDAY_TENANTS = [
    {"name": "Philips", "host": "philips.wd3.myworkdayjobs.com", "tenant": "philips", "site": "jobs-and-careers", "query": "Germany Python AI Software"},
    {"name": "NVIDIA", "host": "nvidia.wd5.myworkdayjobs.com", "tenant": "nvidia", "site": "NVIDIAExternalCareerSite", "query": "Germany"},
    {"name": "Salesforce", "host": "salesforce.wd12.myworkdayjobs.com", "tenant": "salesforce", "site": "External_Career_Site", "query": "Germany"},
    {"name": "Adobe", "host": "adobe.wd5.myworkdayjobs.com", "tenant": "adobe", "site": "external_experienced", "query": "Germany"},
    {"name": "Red Hat", "host": "redhat.wd5.myworkdayjobs.com", "tenant": "redhat", "site": "jobs", "query": "Germany"},
    {"name": "Samsung", "host": "sec.wd3.myworkdayjobs.com", "tenant": "sec", "site": "Samsung_Careers", "query": "Germany"},
]


# ==============================================================================
# SCREENING & SCORING RULES
# ==============================================================================

STUDENT_ROLE_RE = re.compile(
    r"\b(working\s+student|werkstudent|werkstudentin|intern|internship|praktikum|praktikant|student\s+assistant|student\s+helper|student\s+researcher|junior|graduate|entry[\s-]level|trainee)\b",
    re.IGNORECASE,
)

SENIOR_BLOCKER_RE = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead|director|vp|head\s+of|chief|cto|architect|manager|phd|postdoc|research\s+scientist|professor)\b",
    re.IGNORECASE,
)

HIGH_YOE_RE = re.compile(
    r"\b([4-9]|1\d)\+?\s*(years?|yrs?)\s+(of\s+)?(professional\s+|relevant\s+|hands-on\s+|commercial\s+|software\s+)?experience\b",
    re.IGNORECASE,
)

NON_TECH_TITLE_RE = re.compile(
    r"\b(people\s+ops|human\s+resources|\bhr\b|office\s+coordination|office\s+manager|recruiter|recruiting|talent\s+acquisition|sales|account\s+executive|marketing|communications|pr\b|legal\s+counsel|program\s+management|management\s+consulting|value\s+engineering|finance|accounting|operations\s+intern|customer\s+success|business\s+development|procurement|mechatronik|schwei[sß]en|kaufmann|payroll|supply\s+chain|ausbildung|combustion|propulsion|fluid\s+systems|mechanical|thermal|aerodynamic|structural|embedded\s+systems|firmware|pdk\s+integration|silicon|asic|fpga|optical\s+sensing|field\s+robotics)\b",
    re.IGNORECASE,
)

TECH_TITLE_RE = re.compile(
    r"\b(software|engineer|engineering|developer|entwicklung|entwickler|full[\s-]?stack|backend|back[\s-]?end|frontend|front[\s-]?end|web|ai|ml|machine\s+learning|deep\s+learning|nlp|llm|agent|agentic|genai|rag|data|python|typescript|react|node|php|laravel|automation|platform|cloud|qa|test|forward\s+deployed|product\s+builder)\b",
    re.IGNORECASE,
)

GERMAN_BLOCKER_RE = re.compile(
    r"(flie[sß]end\w*\s+deutsch|sehr\s+gute\s+deutsch|verhandlungssicher\w*\s+deutsch|"
    r"fluent\s+(in\s+)?german|business\s+fluent\s+german|native[\s-]+(level\s+)?german|"
    r"german\s*(\(?[bc][12]\)?|fluent|native|required|mandatory|proficiency|c1|c2|b2)|"
    r"(b2|c1|c2)\s*(level\s*)?(in\s+)?german|deutschkenntnisse\s*(auf\s*)?(b2|c1|c2|sehr\s+gut|flie[sß]end)|"
    r"gute\s+deutschkenntnisse|deutsch\s+und\s+englisch\s+flie[sß]end|sichere\s+deutschkenntnisse|"
    r"german\s+and\s+english|both\s+german\s+and\s+english|fluent\s+in\s+both\s+english\s+and\s+german|"
    r"german[\s-]+speaking|deutschsprachig)",
    re.IGNORECASE,
)

GERMAN_BODY_RE = re.compile(
    r"\b(wir\s+suchen|deine\s+aufgaben|was\s+du\s+mitbringst|das\s+bringst\s+du|über\s+uns|unser\s+angebot|bewerbung|studium\s+der|immatrikuliert|unbefristet|vollzeit|teilzeit)\b",
    re.IGNORECASE,
)

GERMANY_LOCATIONS = (
    r"germany|deutschland|munich|m[üu]nchen|bavaria|bayern|berlin|hamburg|frankfurt|stuttgart|"
    r"cologne|k[öo]ln|d[üu]sseldorf|regensburg|nuremberg|n[üu]rnberg|augsburg|karlsruhe|heidelberg|"
    r"erlangen|b[öo]blingen|leipzig|dresden|hannover|hanover|bremen|essen|dortmund|bonn|mannheim|"
    r"aachen|potsdam|darmstadt|freiburg|ulm|w[üu]rzburg|m[üu]nster|kiel|mainz|wiesbaden|passau|"
    r"ingolstadt|jena|g[öo]ttingen|braunschweig|"
    r"remote\s*[\(\-,\s]*eu|europe\s*[\(\-,\s]*remote|remote\s*[\(\-,\s]*germany|emea\s*remote|europe\s*\(remote\)"
)
# Rebuilt by apply_profile() so the candidate's own cities always count as Germany.
LOCATION_MATCH_RE = re.compile(r"\b(" + GERMANY_LOCATIONS + r")\b", re.IGNORECASE)

NON_DE_LOC_RE = re.compile(
    r"\b(united\s+states|usa|san\s+francisco|new\s+york|london|uk|united\s+kingdom|paris|france|amsterdam|netherlands|dublin|ireland|zurich|switzerland|vienna|austria|warsaw|poland|prague|czech|iasi|romania|bucharest|madrid|barcelona|spain|milan|italy|stockholm|sweden|copenhagen|denmark|oslo|norway|helsinki|finland|lisbon|portugal|toronto|canada|bengaluru|bangalore|india|singapore|tokyo|sydney|australia|tel\s+aviv|israel|dubai|uae|brazil|mexico)\b",
    re.IGNORECASE,
)

# ==============================================================================
# CANDIDATE PROFILE (.agents/scout_profile.json, written during onboarding)
# ==============================================================================
# Scoring must follow the candidate's CV, not a hard-coded stack. Onboarding writes
# .agents/scout_profile.json from the CV; see .agents/scout_profile.example.json.
# Without a profile, the scout uses neutral defaults: generic tech terms, no stack
# penalties, no preferred city.

DEFAULT_PROFILE = {
    "stack_keywords": {
        "software engineer": 4, "backend": 4, "frontend": 4, "full-stack": 4, "fullstack": 4,
        "python": 3, "javascript": 3, "typescript": 3, "java": 3, "sql": 3,
        "rest api": 3, "docker": 3, "git": 2, "testing": 2,
    },
    "avoid_stack": [],
    "preferred_locations": [],
    "open_to_remote": True,
    "german_level": "A1",
    "role_types": ["werkstudent", "internship", "junior", "full-time"],
    "jobspy_location": "Germany",
    "jobspy_queries": ["Working Student Software Engineer", "Junior Software Engineer", "Software Engineering Intern"],
}

PROFILE = dict(DEFAULT_PROFILE)
STACK_PATTERNS: list = []
OTHER_STACK_PATTERNS: list = []
PREFERRED_LOC_RE = None
GERMAN_OK = False  # True when the candidate's German is B2 or higher


def _word_re(term: str):
    # \b fails next to symbols such as ".net", "c#" or "c++", so use look-arounds instead.
    return re.compile(r"(?<![\w.#+])" + re.escape(term) + r"(?![\w#+])", re.IGNORECASE)


def load_profile(path: str | None) -> tuple[dict, bool]:
    """Merge the candidate's scout profile over the defaults. Returns (profile, found)."""
    profile = dict(DEFAULT_PROFILE)
    if not path or not os.path.exists(path):
        return profile, False
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    for key in DEFAULT_PROFILE:
        if key in data and data[key] not in (None, ""):
            profile[key] = data[key]
    return profile, True


def apply_profile(profile: dict) -> None:
    global PROFILE, STACK_PATTERNS, OTHER_STACK_PATTERNS, PREFERRED_LOC_RE, GERMAN_OK, LOCATION_MATCH_RE
    PROFILE = profile
    STACK_PATTERNS = [(kw, _word_re(kw), int(w)) for kw, w in profile["stack_keywords"].items()]
    OTHER_STACK_PATTERNS = [_word_re(k) for k in profile["avoid_stack"]]
    cities = [re.escape(c.strip()) for c in profile["preferred_locations"] if c.strip()]
    if profile.get("open_to_remote"):
        cities += ["remote", "hybrid"]
    PREFERRED_LOC_RE = re.compile(r"\b(" + "|".join(cities) + r")\b", re.IGNORECASE) if cities else None
    extra = [re.escape(c.strip()) for c in profile["preferred_locations"] if c.strip()]
    LOCATION_MATCH_RE = re.compile(
        r"\b(" + GERMANY_LOCATIONS + ("|" + "|".join(extra) if extra else "") + r")\b", re.IGNORECASE
    )
    level = str(profile.get("german_level", "A1")).upper()
    GERMAN_OK = any(x in level for x in ("B2", "C1", "C2", "NATIVE", "MUTTERSPRACHE"))


# ==============================================================================
# HTTP / TEXT HELPERS
# ==============================================================================

def clean_html(raw: str) -> str:
    txt = html.unescape(raw or "")
    txt = re.sub(r"<[^>]+>", " ", txt)
    return re.sub(r"\s+", " ", txt).strip()


def http_get_text(url: str, timeout: int = 10, accept: str = "*/*") -> str | None:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) GermanyJobScout/2.0",
            "Accept": accept,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return None


def http_get_json(url: str, timeout: int = 10):
    raw = http_get_text(url, timeout=timeout, accept="application/json")
    if not raw:
        return None
    try:
        return json.loads(raw)
    except Exception:
        return None


def http_post_json(url: str, payload: dict, timeout: int = 10):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) GermanyJobScout/2.0",
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            return {"_rate_limited": True}
        return None
    except Exception:
        return None


def _split_row(line: str) -> list[str]:
    return [p.strip() for p in line.strip().strip("|").split("|")]


def load_tracker_companies(tracker_path: str | None) -> dict[str, str]:
    """Return lowercase company -> 'Applied' or 'Rejected' from applications_tracker.md.

    Reads every Markdown table in the file and finds the columns by their header names
    ("Company", and "Status" or "Outcome"), so it works whatever the column order is and
    whether or not cells are bold. Rows in a section whose heading mentions Closed or
    Rejected count as rejected.
    """
    known: dict[str, str] = {}
    if not tracker_path or not os.path.exists(tracker_path):
        return known
    company_idx = status_idx = None
    closed_section = False
    with open(tracker_path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            stripped = line.strip()
            if stripped.startswith("#"):
                closed_section = bool(re.search(r"closed|rejected", stripped, re.IGNORECASE))
                company_idx = status_idx = None
                continue
            if not stripped.startswith("|"):
                company_idx = status_idx = None
                continue
            cells = _split_row(stripped)
            clean = [re.sub(r"[*_`~]", "", c).strip().lower() for c in cells]
            header_company = next((i for i, c in enumerate(clean) if c in ("company", "company name", "firma", "unternehmen")), None)
            if header_company is not None:
                company_idx = header_company
                status_idx = next((i for i, c in enumerate(clean) if re.search(r"status|outcome|result", c)), None)
                continue
            if company_idx is None or set(stripped) <= set("|-: "):
                continue
            if company_idx >= len(cells):
                continue
            raw_company = re.sub(r"[*~`]", "", cells[company_idx]).strip().lower()
            raw_company = re.sub(r"\s*\([^)]*\)", "", raw_company).strip()
            if not raw_company:
                continue
            status = cells[status_idx] if status_idx is not None and status_idx < len(cells) else ""
            if closed_section or re.search(r"rejected|absage|🔴", status, re.IGNORECASE):
                known[raw_company] = "Rejected"
            elif raw_company not in known:
                known[raw_company] = "Applied"
    return known


def _norm_company(name: str) -> str:
    s = re.sub(r"\b(gmbh|ag|se|inc|ltd|llc|plc|limited|corp|corporation|ug|co|kg|germany|deutschland|labs|group)\b", "", name.lower())
    return re.sub(r"[^a-z0-9]", "", s)


def match_tracker_history(company: str, tracker_map: dict[str, str]) -> str:
    comp_norm = _norm_company(company)
    if len(comp_norm) < 3:
        return "New"
    for known_comp, status in tracker_map.items():
        k_norm = _norm_company(known_comp)
        if len(k_norm) < 3:
            continue
        if k_norm == comp_norm or (len(k_norm) >= 4 and (k_norm in comp_norm or comp_norm in k_norm)):
            return f"Previously {status}"
    return "New"


# ==============================================================================
# SOURCE FETCHERS
# ==============================================================================

def fetch_arbeitnow(pages: int = 5) -> list[dict]:
    jobs = []
    for page in range(1, pages + 1):
        data = http_get_json(f"https://www.arbeitnow.com/api/job-board-api?page={page}")
        if not data or "data" not in data:
            break
        for item in data["data"]:
            jobs.append({
                "company": item.get("company_name", "Unknown"),
                "title": item.get("title", ""),
                "location": item.get("location", "") + (" (Remote)" if item.get("remote") else ""),
                "url": item.get("url", ""),
                "description": clean_html(item.get("description", "")),
                "source": "Arbeitnow",
            })
    return jobs


def fetch_greenhouse(slug: str) -> list[dict]:
    data = http_get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true", timeout=7)
    if not data or "jobs" not in data:
        return []
    company = slug.replace("-", " ").title()
    return [
        {
            "company": company,
            "title": item.get("title", ""),
            "location": (item.get("location") or {}).get("name", ""),
            "url": item.get("absolute_url", ""),
            "description": clean_html(item.get("content", "")),
            "source": "Greenhouse",
        }
        for item in data["jobs"]
    ]


def fetch_ashby(slug: str) -> list[dict]:
    data = http_get_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}", timeout=7)
    if not data or "jobs" not in data:
        return []
    company = slug.replace("-", " ").title()
    out = []
    for item in data["jobs"]:
        loc = item.get("location", "") or ""
        if item.get("isRemote"):
            loc = f"{loc} (Remote)".strip()
        out.append({
            "company": company,
            "title": item.get("title", ""),
            "location": loc,
            "url": item.get("jobUrl", ""),
            "description": clean_html(item.get("descriptionPlain", "") or item.get("descriptionHtml", "")),
            "source": "Ashby",
        })
    return out


def fetch_lever(slug: str) -> list[dict]:
    data = http_get_json(f"https://api.lever.co/v0/postings/{slug}?mode=json", timeout=7)
    if not isinstance(data, list):
        return []
    company = slug.replace("-", " ").title()
    out = []
    for item in data:
        cats = item.get("categories") or {}
        loc = cats.get("location", "") or ""
        if item.get("workplaceType") == "remote":
            loc = f"{loc} (Remote)".strip()
        lists_txt = " ".join(x.get("content", "") for x in (item.get("lists") or []))
        out.append({
            "company": company,
            "title": item.get("text", ""),
            "location": loc,
            "url": item.get("hostedUrl", ""),
            "description": clean_html((item.get("description", "") or "") + " " + lists_txt),
            "source": "Lever",
        })
    return out


def fetch_recruitee(name: str, slug: str) -> list[dict]:
    data = http_get_json(f"https://{slug}.recruitee.com/api/offers", timeout=8)
    if not data or "offers" not in data:
        return []
    out = []
    for item in data["offers"]:
        loc = item.get("location", "") or item.get("city", "") or "Germany"
        if item.get("remote"):
            loc = f"{loc} (Remote)".strip()
        out.append({
            "company": name,
            "title": item.get("title", ""),
            "location": loc,
            "url": item.get("careers_url", ""),
            "description": clean_html((item.get("description", "") or "") + " " + (item.get("requirements", "") or "")),
            "source": "Recruitee",
        })
    return out


def fetch_personio(name: str, slug: str) -> list[dict]:
    raw = http_get_text(f"https://{slug}.jobs.personio.de/xml?language=en", timeout=9, accept="application/xml")
    if not raw or "<position>" not in raw:
        return []
    out = []
    try:
        root = ET.fromstring(raw)
        for pos in root.findall(".//position"):
            pid = (pos.findtext("id") or "").strip()
            title = (pos.findtext("name") or "").strip()
            office = (pos.findtext("office") or "").strip()
            subcomp = (pos.findtext("subcompany") or name).strip()
            descs = []
            for jd in pos.findall(".//jobDescription"):
                n_txt = jd.findtext("name") or ""
                v_txt = jd.findtext("value") or ""
                descs.append(f"{n_txt} {clean_html(v_txt)}")
            out.append({
                "company": subcomp or name,
                "title": title,
                "location": office or "Germany",
                "url": f"https://{slug}.jobs.personio.de/job/{pid}" if pid else f"https://{slug}.jobs.personio.de/",
                "description": " ".join(descs),
                "source": "Personio",
            })
    except Exception:
        pass
    return out


def fetch_teamtailor(name: str, slug: str) -> list[dict]:
    raw = http_get_text(f"https://{slug}.teamtailor.com/jobs.rss", timeout=9, accept="application/rss+xml")
    if not raw or "<item>" not in raw:
        return []
    out = []
    try:
        root = ET.fromstring(raw)
        ns = {"tt": "https://teamtailor.com/locations"}
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            desc = clean_html(item.findtext("description") or "")
            locs = []
            for loc_el in item.findall("tt:location", ns):
                city = loc_el.findtext("tt:city", default="", namespaces=ns)
                country = loc_el.findtext("tt:country", default="", namespaces=ns)
                if city or country:
                    locs.append(", ".join(x for x in (city, country) if x))
            out.append({
                "company": name,
                "title": title,
                "location": " / ".join(locs) if locs else "Germany",
                "url": link,
                "description": desc,
                "source": "Teamtailor",
            })
    except Exception:
        pass
    return out


def fetch_smartrecruiters(name: str, company_id: str) -> list[dict]:
    data = http_get_json(
        f"https://api.smartrecruiters.com/v1/companies/{company_id}/postings?limit=60&country=de",
        timeout=9,
    )
    if not data or "content" not in data:
        return []
    candidates = []
    for item in data["content"]:
        title = item.get("name", "")
        if not TECH_TITLE_RE.search(title) or SENIOR_BLOCKER_RE.search(title) or NON_TECH_TITLE_RE.search(title):
            continue
        loc_obj = item.get("location") or {}
        loc = ", ".join(x for x in (loc_obj.get("city", ""), loc_obj.get("country", "").upper()) if x)
        if loc_obj.get("remote"):
            loc = f"{loc} (Remote)".strip()
        candidates.append((item.get("id", ""), title, loc, item.get("company", {}).get("name") or name))

    # Fetch full job descriptions only for shortlisted tech titles (max 12 per company)
    out = []
    for pid, title, loc, comp_name in candidates[:12]:
        det = http_get_json(f"https://api.smartrecruiters.com/v1/companies/{company_id}/postings/{pid}", timeout=7)
        if not det:
            continue
        secs = (det.get("jobAd") or {}).get("sections") or {}
        desc = " ".join(clean_html((secs.get(k) or {}).get("text", "")) for k in ("jobDescription", "qualifications", "additionalInformation"))
        url = det.get("applyUrl") or det.get("postingUrl") or f"https://jobs.smartrecruiters.com/{company_id}/{pid}"
        out.append({
            "company": comp_name,
            "title": title,
            "location": loc or "Germany",
            "url": url,
            "description": desc,
            "source": "SmartRecruiters",
        })
    return out


def fetch_workday_polite(tenants: list[dict]) -> list[dict]:
    """Query official Workday corporate career portals sequentially with polite spacing to avoid HTTP 429."""
    out = []
    for t in tenants:
        base = f"https://{t['host']}/wday/cxs/{t['tenant']}/{t['site']}"
        res = http_post_json(f"{base}/jobs", {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": t["query"]}, timeout=9)
        if not res or res.get("_rate_limited") or not res.get("jobPostings"):
            time.sleep(0.7)
            continue
        matched = []
        for jp in res["jobPostings"]:
            title = jp.get("title", "")
            loc = jp.get("locationsText", "") or "Germany"
            if TECH_TITLE_RE.search(title) and not SENIOR_BLOCKER_RE.search(title) and not NON_TECH_TITLE_RE.search(title):
                matched.append((title, loc, jp.get("externalPath", "")))
        for title, loc, ep in matched[:6]:
            time.sleep(0.5)
            det = http_get_json(f"{base}{ep}", timeout=8)
            info = (det or {}).get("jobPostingInfo") or {}
            out.append({
                "company": t["name"],
                "title": info.get("title") or title,
                "location": info.get("location") or loc,
                "url": info.get("externalUrl") or f"https://{t['host']}/en-US/{t['site']}{ep}",
                "description": clean_html(info.get("jobDescription", "")),
                "source": "Workday",
            })
        time.sleep(0.8)
    return out


# ==============================================================================
# JOB-ALERT EMAIL PARSER (LinkedIn, KUKA/jobs2web, Indeed, Corporate)
# ==============================================================================
# The agent reads job-alert emails with its own mail connector (Gmail plugin, MCP, ...)
# and saves their bodies, one after another, to a text file. This parser takes that file.
# Suggested Gmail search: from:jobalerts-noreply@linkedin.com OR from:alert@indeed.com
#   OR subject:("job alert" OR "new jobs" OR Stellenangebot) newer_than:14d

def parse_alert_file(path: str) -> list[dict]:
    """Extract job links from a text file of saved job-alert email bodies."""
    if not os.path.exists(path):
        print(f"[Warn] Alerts file not found: {path}", file=sys.stderr)
        return []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        raw_text = f.read()
    extracted = []
    seen_urls = set()

    # Pattern 1: LinkedIn Job Alert plain-text blocks
    # Format: <Title>\n<Company>\n<Location>\n...\nView job: https://www.linkedin.com/comm/jobs/view/<ID>?...
    li_pattern = re.compile(
        r"(?:^|\n)[ \t]*([^\n]{6,140}?)[ \t]*\n[ \t]*([^\n]{2,80}?)[ \t]*\n[ \t]*([^\n]{2,100}?)[ \t]*\n(?:[^\n]*\n){0,4}?[ \t]*View job:[ \t]*(https://www\.linkedin\.com/(?:comm/)?jobs/view/(\d+)[^\s]*)",
        re.MULTILINE,
    )
    for m in li_pattern.finditer(raw_text):
        title, company, loc, _raw_url, job_id = [s.strip() for s in m.groups()]
        if "----" in title or "alert" in title.lower():
            continue
        clean_url = f"https://www.linkedin.com/jobs/view/{job_id}/"
        if clean_url not in seen_urls:
            seen_urls.add(clean_url)
            extracted.append({
                "company": company,
                "title": title,
                "location": loc,
                "url": clean_url,
                "description": f"{title} {company} {loc}",
                "source": "Alert/LinkedIn",
            })

    # Pattern 2: Corporate HTML alerts (e.g. SAP jobs2web / KUKA)
    anchor_re = re.compile(r'<a[^>]*class=["\']agentjoblink["\'][^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', re.I | re.S)
    for m in anchor_re.finditer(raw_text):
        url = html.unescape(m.group(1)).split("?")[0]
        label = clean_html(m.group(2))
        parts = label.rsplit(" - ", 1)
        title = parts[0].strip()
        loc = parts[1].strip() if len(parts) > 1 else "Germany"
        comp_m = re.search(r"https?://(?:jobs|careers)\.([a-z0-9-]+)\.", url, re.I)
        company = comp_m.group(1).upper() if comp_m else "Corporate Alert"
        if url not in seen_urls:
            seen_urls.add(url)
            extracted.append({
                "company": company,
                "title": title,
                "location": loc,
                "url": url,
                "description": label,
                "source": "Alert/Corporate",
            })

    return extracted


def fetch_jobspy_optional() -> list[dict]:
    try:
        from jobspy import scrape_jobs
    except ImportError:
        print("[Info] python-jobspy not installed; skipping JobSpy. (pip install python-jobspy)", file=sys.stderr)
        return []
    jobs = []
    for query in PROFILE["jobspy_queries"]:
        try:
            df = scrape_jobs(
                site_name=["indeed", "linkedin"],
                search_term=query,
                location=PROFILE["jobspy_location"] or "Germany",
                results_wanted=15,
                hours_old=72,
                country_indeed="Germany",
            )
            for _, row in df.iterrows():
                jobs.append({
                    "company": str(row.get("company", "Unknown")),
                    "title": str(row.get("title", "")),
                    "location": str(row.get("location", "")),
                    "url": str(row.get("job_url", "")),
                    "description": str(row.get("description", "")),
                    "source": f"JobSpy/{row.get('site', '')}",
                })
        except Exception as exc:
            print(f"[Warn] JobSpy query '{query}' failed: {exc}", file=sys.stderr)
    return jobs


# ==============================================================================
# SCORING & FILTERING ENGINE
# ==============================================================================

def score_job(job: dict, tracker_map: dict[str, str], intern_only: bool, min_score: int = 8) -> dict | None:
    title = job["title"]
    loc = job["location"]
    desc = job["description"]
    is_alert = job["source"].startswith("Alert/")

    if not loc or not LOCATION_MATCH_RE.search(f"{loc} {title}"):
        return None
    if NON_DE_LOC_RE.search(loc) and not LOCATION_MATCH_RE.search(loc):
        return None

    is_student = bool(STUDENT_ROLE_RE.search(title))
    if intern_only and not is_student:
        return None
    if SENIOR_BLOCKER_RE.search(title) or NON_TECH_TITLE_RE.search(title):
        return None
    if not TECH_TITLE_RE.search(title):
        return None

    combined = f"{title}\n{desc}"
    low = combined.lower()

    german_blocker = bool(GERMAN_BLOCKER_RE.search(combined)) or len(GERMAN_BODY_RE.findall(combined)) >= 2
    # Detect obviously German-language titles (common in alert emails without full body)
    if not GERMAN_OK and re.search(r"\b(für|und|im\s+bereich|entwickler|künstliche|befristet|m/w/d)\b", title, re.IGNORECASE) and not re.search(r"\b(software|python|ai|data|engineer|developer)\b", title, re.IGNORECASE):
        return None
    if HIGH_YOE_RE.search(combined):
        return None

    score = 0
    matched_skills = []
    role_types = {r.lower() for r in PROFILE["role_types"]}
    wants_student = bool(role_types & {"werkstudent", "working student", "internship", "intern"})
    if is_student and wants_student:
        score += 14
    elif is_student and "junior" in role_types:
        score += 6
    if PREFERRED_LOC_RE and PREFERRED_LOC_RE.search(loc + " " + title):
        score += 10
    if re.search(r"\b(intern|internship|praktikum)\b", title, re.IGNORECASE) and role_types & {"internship", "intern"}:
        score += 5

    for kw, pattern, weight in STACK_PATTERNS:
        if pattern.search(low):
            score += weight
            matched_skills.append(kw)

    # Penalty for stacks the candidate listed under avoid_stack in their profile
    for pat in OTHER_STACK_PATTERNS:
        if pat.search(low):
            score -= 4

    if not is_alert and score < min_score:
        return None

    history = match_tracker_history(job["company"], tracker_map)
    flags = []
    if german_blocker and not GERMAN_OK:
        flags.append("German B2/C1/C2 Blocker")
        score -= 25
    elif not GERMAN_OK and re.search(r"\b(für|im\s+bereich|künstliche\s+intelligenz)\b", title, re.IGNORECASE):
        flags.append("Likely German-language JD (verify)")
        score -= 8
    if history != "New":
        flags.append(history)

    return {
        **job,
        "score": score,
        "is_student": is_student,
        "matched_skills": matched_skills[:8],
        "flags": flags,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Scout English-friendly tech jobs across startups, corporate portals, and job-alert emails.")
    parser.add_argument("--profile", default=".agents/scout_profile.json", help="Candidate scout profile written during onboarding (stack, cities, German level)")
    parser.add_argument("--tracker", default="applications_tracker.md", help="Path to applications_tracker.md")
    parser.add_argument("--out", default="daily_job_shortlist.md", help="Output Markdown shortlist path")
    parser.add_argument("--companies-file", help="Optional custom JSON file [{name, ats, slug}, ...]")
    parser.add_argument("--include-intern-only", action="store_true", help="Keep Working Student / Intern / Junior roles only")
    parser.add_argument("--alerts-file", help="Text file of saved job-alert email bodies (LinkedIn, Indeed, jobs2web) to parse")
    parser.add_argument("--arbeitnow-pages", type=int, default=6, help="Number of Arbeitnow API pages to fetch")
    parser.add_argument("--no-workday", action="store_true", help="Skip Workday corporate portals")
    parser.add_argument("--hide-applied", action="store_true", help="Exclude companies already present in applications_tracker.md")
    parser.add_argument("--hide-german-blockers", action="store_true", help="Exclude postings flagged for German B2/C1/C2")
    parser.add_argument("--use-jobspy", action="store_true", help="Include public LinkedIn/Indeed search via python-jobspy")
    parser.add_argument("--limit", type=int, default=35, help="Max main shortlist rows")
    args = parser.parse_args()

    profile, found = load_profile(args.profile)
    apply_profile(profile)
    if not found:
        print(f"[Warn] No scout profile at {args.profile}: using neutral defaults. "
              "Finish onboarding (AGENTS.md) to rank jobs by your own skills and cities.", file=sys.stderr)

    tracker_map = load_tracker_companies(args.tracker)
    raw_jobs = []
    source_counts = {}

    def record(items: list[dict]):
        for it in items:
            raw_jobs.append(it)
            src = it.get("source", "Other")
            source_counts[src] = source_counts.get(src, 0) + 1

    # 1. Parallel fast APIs (Arbeitnow, Greenhouse, Ashby, Lever, Personio, Teamtailor, Recruitee, SmartRecruiters)
    with ThreadPoolExecutor(max_workers=24) as ex:
        futs = [ex.submit(fetch_arbeitnow, args.arbeitnow_pages)]
        if args.companies_file and os.path.exists(args.companies_file):
            with open(args.companies_file, "r", encoding="utf-8") as f:
                custom = json.load(f)
            for c in custom:
                ats = c.get("ats", "").lower()
                if ats == "greenhouse": futs.append(ex.submit(fetch_greenhouse, c["slug"]))
                elif ats == "ashby": futs.append(ex.submit(fetch_ashby, c["slug"]))
                elif ats == "lever": futs.append(ex.submit(fetch_lever, c["slug"]))
                elif ats == "personio": futs.append(ex.submit(fetch_personio, c["name"], c["slug"]))
                elif ats == "teamtailor": futs.append(ex.submit(fetch_teamtailor, c["name"], c["slug"]))
                elif ats == "recruitee": futs.append(ex.submit(fetch_recruitee, c["name"], c["slug"]))
                elif ats == "smartrecruiters": futs.append(ex.submit(fetch_smartrecruiters, c["name"], c["slug"]))
        else:
            for s in GREENHOUSE_SLUGS: futs.append(ex.submit(fetch_greenhouse, s))
            for s in ASHBY_SLUGS: futs.append(ex.submit(fetch_ashby, s))
            for s in LEVER_SLUGS: futs.append(ex.submit(fetch_lever, s))
            for n, s in RECRUITEE_SLUGS: futs.append(ex.submit(fetch_recruitee, n, s))
            for n, s in PERSONIO_SLUGS: futs.append(ex.submit(fetch_personio, n, s))
            for n, s in TEAMTAILOR_SLUGS: futs.append(ex.submit(fetch_teamtailor, n, s))
            for n, cid in SMARTRECRUITERS_COMPANIES: futs.append(ex.submit(fetch_smartrecruiters, n, cid))

        for fut in as_completed(futs):
            try:
                record(fut.result())
            except Exception:
                pass

    # 2. Polite sequential Workday corporate portals
    if not args.no_workday:
        record(fetch_workday_polite(WORKDAY_TENANTS))

    # 3. Job-alert emails saved by the agent (LinkedIn, KUKA/jobs2web, Indeed)
    alert_jobs = []
    if args.alerts_file:
        for aj in parse_alert_file(args.alerts_file):
            scored_a = score_job(aj, tracker_map, args.include_intern_only, min_score=0)
            if not scored_a:
                continue
            if args.hide_applied and any("Previously" in fl for fl in scored_a["flags"]):
                continue
            alert_jobs.append(scored_a)
        alert_jobs.sort(key=lambda x: x["score"], reverse=True)

    # 4. Optional python-jobspy
    if args.use_jobspy:
        record(fetch_jobspy_optional())

    # Deduplicate & score web ATS listings
    seen_urls = set()
    scored = []
    for j in raw_jobs:
        url = j.get("url", "")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        res = score_job(j, tracker_map, args.include_intern_only)
        if not res:
            continue
        if args.hide_applied and any("Previously" in fl for fl in res["flags"]):
            continue
        if args.hide_german_blockers and any("Blocker" in fl for fl in res["flags"]):
            continue
        scored.append(res)

    scored.sort(key=lambda x: x["score"], reverse=True)
    top = scored[: args.limit]

    src_summary = ", ".join(f"{k}: {v}" for k, v in sorted(source_counts.items()))
    lines = [
        f"# Germany Tech Job Shortlist ({datetime.now().strftime('%Y-%m-%d %H:%M')})",
        "",
        f"Scanned **{len(raw_jobs)}** official ATS listings ({src_summary}) -> **{len(scored)}** filtered matches (showing top **{len(top)}**).",
        "",
        "## Official Company & Startup Portals",
        "",
        "| Score | Company | Role | Location | Portal | Matched Skills | Warnings / History | Link |",
        "| :-: | :--- | :--- | :--- | :-: | :--- | :--- | :-: |",
    ]
    for item in top:
        skills_str = ", ".join(item["matched_skills"]) if item["matched_skills"] else "tech-match"
        flags_str = "; ".join(item["flags"]) if item["flags"] else "Clean"
        title_safe = item["title"].replace("|", "/")
        loc_safe = item["location"].replace("|", "/")
        lines.append(
            f"| **{item['score']}** | **{item['company']}** | {title_safe} | {loc_safe} | {item['source']} | `{skills_str}` | {flags_str} | [Apply]({item['url']}) |"
        )

    if args.alerts_file:
        lines.extend([
            "",
            f"## Job-Alert Email Matches ({len(alert_jobs)} extracted)",
            "",
            "| Score | Company | Role | Location | Source | Warnings / History | Link |",
            "| :-: | :--- | :--- | :--- | :-: | :--- | :-: |",
        ])
        for item in alert_jobs:
            flags_str = "; ".join(item["flags"]) if item["flags"] else "Clean"
            title_safe = item["title"].replace("|", "/")
            loc_safe = item["location"].replace("|", "/")
            lines.append(
                f"| **{item['score']}** | **{item['company']}** | {title_safe} | {loc_safe} | {item['source']} | {flags_str} | [View / Apply]({item['url']}) |"
            )

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"Scanned {len(raw_jobs)} ATS jobs + {len(alert_jobs)} alert-email matches -> wrote shortlist to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
