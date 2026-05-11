"""Pure domain string helpers — no I/O, easy to unit-test."""
from __future__ import annotations

import re
from typing import Optional

import pandas as pd

from config import MAX_DOMAIN_LEN, STRIP_SUBDOMAINS

# Compile patterns once.
_SCHEME_RE = re.compile(r"^https?://", re.IGNORECASE)
_SUBDOMAIN_RE = re.compile(
    r"^(?:" + "|".join(re.escape(s) for s in STRIP_SUBDOMAINS) + r")\.",
    re.IGNORECASE,
)
# RFC-ish domain match: labels of [a-z0-9] separated by `.` and `-`, no leading
# or trailing hyphen, TLD at least 2 ASCII letters.
_DOMAIN_RE = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$",
    re.IGNORECASE,
)
_NON_ALNUM_RE = re.compile(r"[^a-z0-9]")
_NON_ALNUM_RUN_RE = re.compile(r"[^a-z0-9]+")


def clean_domain(value: object) -> Optional[str]:
    """Normalise a domain-ish string.

    - Strips scheme, common subdomains and any path/query.
    - Returns None for NaN, non-string, or empty input.
    """
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if not isinstance(value, str):
        return None
    domain = value.strip().lower()
    if not domain:
        return None
    domain = _SCHEME_RE.sub("", domain)
    domain = _SUBDOMAIN_RE.sub("", domain)
    domain = domain.split("/", 1)[0].split("?", 1)[0]
    return domain or None


def is_valid_domain(domain: Optional[str]) -> bool:
    """Cheap structural validation. No network calls."""
    if not domain or not isinstance(domain, str):
        return False
    if len(domain) > MAX_DOMAIN_LEN or ".." in domain:
        return False
    return _DOMAIN_RE.match(domain) is not None


def slugify_company(company: str) -> tuple[str, str]:
    """Return (no-separator, dashed) slug variants for fallback guessing."""
    lower = company.lower()
    return _NON_ALNUM_RE.sub("", lower), _NON_ALNUM_RUN_RE.sub("-", lower).strip("-")
