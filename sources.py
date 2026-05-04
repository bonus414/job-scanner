"""
ATS source adapters. Each returns a normalized list of jobs:

    {
        "id": str,           # ATS-native job ID
        "title": str,
        "location": str,     # human-readable
        "is_remote": bool,
        "url": str,          # canonical job URL
        "posted_at": str,    # ISO8601 if available, else ""
    }

Adding a new ATS provider: write a function that takes a slug, returns the
same dict shape, and add it to ADAPTERS.
"""

import json
import urllib.request
import urllib.error
from typing import Optional


def _fetch(url: str, timeout: int = 10) -> Optional[dict]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read())
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None
    return None


def _s(v) -> str:
    """Coerce None or non-string to empty string. ATS APIs return None for missing fields."""
    return v if isinstance(v, str) else ""


def greenhouse_jobs(slug: str) -> list:
    data = _fetch(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
    if not data or "jobs" not in data:
        return []
    out = []
    for j in data["jobs"]:
        loc = _s((j.get("location") or {}).get("name"))
        out.append({
            "id": str(j.get("id", "")),
            "title": _s(j.get("title")),
            "location": loc,
            "is_remote": "remote" in loc.lower(),
            "url": _s(j.get("absolute_url")),
            "posted_at": _s(j.get("updated_at")),
        })
    return out


def lever_jobs(slug: str) -> list:
    data = _fetch(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    if not isinstance(data, list):
        return []
    out = []
    for j in data:
        cats = j.get("categories") or {}
        loc = _s(cats.get("location"))
        workplace = _s(j.get("workplaceType")).lower()
        out.append({
            "id": str(j.get("id", "")),
            "title": _s(j.get("text")),
            "location": loc,
            "is_remote": workplace == "remote" or "remote" in loc.lower(),
            "url": _s(j.get("hostedUrl")),
            "posted_at": "",
        })
    return out


def ashby_jobs(slug: str) -> list:
    data = _fetch(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    if not data or "jobs" not in data:
        return []
    out = []
    for j in data["jobs"]:
        loc = _s(j.get("location"))
        workplace = _s(j.get("workplaceType")).lower()
        out.append({
            "id": str(j.get("id", "")),
            "title": _s(j.get("title")),
            "location": loc,
            "is_remote": bool(j.get("isRemote")) or workplace == "remote",
            "url": _s(j.get("jobUrl")),
            "posted_at": _s(j.get("publishedAt")),
        })
    return out


ADAPTERS = {
    "greenhouse": greenhouse_jobs,
    "lever": lever_jobs,
    "ashby": ashby_jobs,
}


def fetch_company(company: dict) -> list:
    """Fetch all jobs for a company entry from companies.json.

    Returns [] for no_ats companies or unknown ATS providers.
    """
    if company.get("no_ats"):
        return []
    ats = company.get("ats")
    slug = company.get("slug")
    if not ats or not slug:
        return []
    fn = ADAPTERS.get(ats)
    if not fn:
        return []
    jobs = fn(slug)
    for j in jobs:
        j["company"] = company.get("name", "")
        j["tier"] = company.get("tier", "")
    return jobs
