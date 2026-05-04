"""
Job scanner — main entry point.

Loads companies.json, hits each ATS, filters by title + location,
dedups against state/seen_jobs.db, sends net-new matches via the
notifier (Slack/Discord webhook or stdout).

Usage:
    python3 scan.py            # full scan, send notification
    python3 scan.py --dry-run  # show matches, don't notify or mark seen
    python3 scan.py --reset    # wipe seen_jobs.db (use with care)
"""

import argparse
import json
import sys
from pathlib import Path

from sources import fetch_company
from matchers import job_matches
from notifiers import notify
import state

COMPANIES_JSON = Path(__file__).parent / "companies.json"

TIER_LABELS = {
    "tier1": "Tier 1",
    "tier2": "Tier 2",
    "tier3": "Tier 3",
    "tier4": "Tier 4",
}


def load_companies() -> list:
    with open(COMPANIES_JSON) as f:
        return json.load(f) or []


def format_message(matches: list, scanned: int, total_active: int) -> str:
    if not matches:
        return f":dart: *Job scan* — 0 net-new ({scanned} companies scanned, {total_active} total active roles)"

    by_tier = {}
    for j in matches:
        by_tier.setdefault(j.get("tier", "_other"), []).append(j)

    lines = [f":dart: *Job scan* — {len(matches)} net-new"]
    for tier in sorted(by_tier.keys()):
        label = TIER_LABELS.get(tier, tier)
        lines.append(f"\n*{label}*")
        for j in by_tier[tier]:
            loc = j.get("location") or "Remote"
            lines.append(f"• <{j['url']}|{j['title']}> — {j['company']} · {loc}")
    return "\n".join(lines)


def run(dry_run: bool = False) -> int:
    companies = load_companies()
    if not companies:
        print("[scanner] No companies loaded — edit companies.json.", file=sys.stderr)
        return 1

    matches = []
    scanned = 0
    total_active = 0
    failures = []

    for company in companies:
        if company.get("no_ats"):
            continue
        scanned += 1
        try:
            jobs = fetch_company(company)
        except Exception as e:
            failures.append((company.get("name"), str(e)))
            continue
        total_active += len(jobs)
        for j in jobs:
            if not job_matches(j):
                continue
            if state.is_new(j["company"], j["id"]):
                matches.append(j)
                if not dry_run:
                    state.mark_seen(j["company"], j["id"], j["title"], j["url"])

    matches.sort(key=lambda j: (j.get("tier", "z"), j["company"], j["title"]))

    msg = format_message(matches, scanned, total_active)
    print(msg)
    if failures:
        print(f"\n[scanner] {len(failures)} fetch failures:", file=sys.stderr)
        for name, err in failures:
            print(f"  - {name}: {err}", file=sys.stderr)

    if dry_run:
        print("\n[scanner] DRY RUN — nothing sent, nothing marked seen.")
        return 0

    notify(msg)
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Show matches, don't notify or mark seen")
    parser.add_argument("--reset", action="store_true", help="Wipe seen_jobs.db")
    args = parser.parse_args()

    if args.reset:
        if state.DB_PATH.exists():
            state.DB_PATH.unlink()
            print(f"[scanner] Deleted {state.DB_PATH}")
        return 0

    return run(dry_run=args.dry_run)


if __name__ == "__main__":
    sys.exit(main())
