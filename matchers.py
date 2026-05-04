"""
Title and location filters.

DEFAULTS ARE PM-FLAVORED. Edit the patterns below for engineering, design,
data, or any other role family. Every list is a plain regex; tweak freely.

Decisions baked in:
- Title must match an INCLUDE pattern.
- Title must NOT match an EXCLUDE pattern.
- Location must indicate remote, AND must not be a non-US-eligible variant
  (kill EU-only, "Remote, UK", etc.). Edit LOCATION_EXCLUDES if you want
  the opposite (e.g. "kill US-only roles").
"""

import re

# What counts as a role you want to see.
INCLUDE_PATTERNS = [
    r"\bhead of product\b",
    r"\bdirector,?\s+(of\s+)?product\b",
    r"\bvp,?\s+(of\s+)?product\b",
    r"\bstaff product manager\b",
    r"\bstaff product\b",
    r"\bsenior product manager\b",
    r"\bsr\.?\s+product manager\b",
    r"\bprincipal product manager\b",
    r"\blead product manager\b",
    r"\bproduct manager,?\s+(platform|developer|self[- ]?serve|growth|agentic|knowledge|retrieval|ai|search|rag)",
    r"\bproduct lead\b",
    r"\bgroup product manager\b",
]

# What to drop even if the title includes a match above.
EXCLUDE_PATTERNS = [
    r"\b(software|systems?|infrastructure|ml|machine learning|data|backend|frontend|full[- ]?stack)\s+engineer",
    r"\bengineering manager\b",
    r"\bsenior manager,?\s+engineering\b",
    r"\bdirector,?\s+engineering\b",
    r"\bmarketing\b",
    r"\bsales\b",
    r"\bdesigner\b",
    r"\bdesign lead\b",
    r"\bassociate product manager\b",
    r"\bapm\b",
    r"\bproduct designer\b",
    r"\btechnical program manager\b",
    r"\bsolutions? (engineer|architect)\b",
    r"\bdeveloper advocate\b",
    r"\bdeveloper relations\b",
    r"\bcustomer success\b",
    r"\bcustomer support\b",
    r"\baccount (manager|executive)\b",
    r"\brecruiter\b",
    r"\bfinance\b",
    r"\boperations manager\b",
]

# Locations that are explicitly NOT US-eligible.
# If you want US-eligible only, this default is fine.
# If you want EU-only, swap these patterns to exclude US/Americas instead.
LOCATION_EXCLUDES = [
    r"\b(remote,?\s+)?(europe|emea|apac|asia|uk only|united kingdom only|germany only|india only)",
    r"\b(remote)?\s*-\s*(europe|emea|apac|uk|germany|india|japan|australia)",
    r"\beurope only\b",
    r"\bemea only\b",
    r"\bapac only\b",
]


def title_ok(title: str) -> bool:
    if not title:
        return False
    t = title.lower()
    if any(re.search(p, t) for p in EXCLUDE_PATTERNS):
        return False
    if not any(re.search(p, t) for p in INCLUDE_PATTERNS):
        return False
    return True


def location_ok(location: str, is_remote: bool) -> bool:
    """Must be remote AND not exclude US."""
    loc = (location or "").lower()
    if not is_remote and "remote" not in loc:
        return False
    if any(re.search(p, loc) for p in LOCATION_EXCLUDES):
        return False
    return True


def job_matches(job: dict) -> bool:
    return title_ok(job.get("title", "")) and location_ok(job.get("location", ""), job.get("is_remote", False))
