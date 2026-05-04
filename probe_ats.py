"""
Probe Greenhouse / Lever / Ashby for company slugs.

Pass a list of company names + candidate slugs; outputs JSON entries you can
paste into companies.json.

Usage:
    python3 probe_ats.py
    (Edit the CANDIDATES dict at the top to match the companies you care about.)
"""

import json
import urllib.request
import urllib.error
from typing import Optional

# Edit this. Each entry is (display_name, [candidate_slugs_to_try]).
CANDIDATES = {
    "tier1": [
        ("Example Co", ["example", "examplehq"]),
    ],
    "tier2": [
        ("Another Example", ["another"]),
    ],
}


def fetch(url: str, timeout: int = 8) -> Optional[dict]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status == 200:
                return json.loads(resp.read())
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None
    return None


def probe_greenhouse(slug: str) -> Optional[int]:
    data = fetch(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs")
    return len(data["jobs"]) if (data and "jobs" in data) else None


def probe_lever(slug: str) -> Optional[int]:
    data = fetch(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    return len(data) if isinstance(data, list) else None


def probe_ashby(slug: str) -> Optional[int]:
    data = fetch(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    return len(data["jobs"]) if (data and "jobs" in data) else None


def probe_all(name: str, slugs: list):
    for slug in slugs:
        for ats, fn in [("greenhouse", probe_greenhouse), ("lever", probe_lever), ("ashby", probe_ashby)]:
            n = fn(slug)
            if n is not None:
                return (ats, slug, n)
    return None


def main():
    print("# Probing ATS providers...\n")
    entries = []
    for tier, companies in CANDIDATES.items():
        print(f"\n## {tier}")
        for name, slugs in companies:
            hit = probe_all(name, slugs)
            entry = {"name": name, "tier": tier}
            if hit:
                ats, slug, n = hit
                print(f"  ✓ {name:35s} → {ats}:{slug} ({n} jobs)")
                entry["ats"] = ats
                entry["slug"] = slug
            else:
                print(f"  ✗ {name:35s} (no public ATS — slugs tried: {slugs})")
                entry["no_ats"] = True
            entries.append(entry)

    print("\n\n# === paste into companies.json ===\n")
    print(json.dumps(entries, indent=2))


if __name__ == "__main__":
    main()
