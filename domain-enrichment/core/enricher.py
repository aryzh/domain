"""Per-row enrichment orchestrator.

Design goals
------------
- Pure function `enrich_row(...)` taking primitive inputs (string/int) so it
  can be unit-tested without mocking pandas. The caller maps DataFrame rows
  into these primitives.
- Single `probe_domain` call decides existence + slow flag; no triple lookup.
- All counters are returned in the result, the orchestrator aggregates them
  in the main thread — no shared-state race conditions.
"""
from __future__ import annotations

from typing import Iterable, Optional

from core.domain_utils import clean_domain, is_valid_domain, slugify_company
from core.models import EnrichmentResult, MicrosoftStatus, Source
from services import clearbit, dns_checks, opencorporates
from services.http_checks import probe_domain


def _fallback_guess(company: Optional[str], tlds: Iterable[str]) -> Optional[str]:
    """Try common slug.tld combinations and return the first that resolves."""
    if not company or not isinstance(company, str):
        return None
    no_sep, dashed = slugify_company(company)
    seen: set[str] = set()
    for slug in (no_sep, dashed):
        if not slug:
            continue
        for tld in tlds:
            candidate = f"{slug}{tld}"
            if candidate in seen:
                continue
            seen.add(candidate)
            if probe_domain(candidate).exists:
                return candidate
    return None


def _resolve_domain(
    existing: Optional[str],
    company: Optional[str],
    country: Optional[str],
    tlds: Iterable[str],
) -> tuple[Optional[str], Source]:
    """Try sources in order of confidence and return (domain, source)."""
    cleaned = clean_domain(existing)
    if cleaned and is_valid_domain(cleaned):
        return cleaned, Source.EXISTING

    if company:
        cb = clearbit.guess_domain(company)
        if cb and is_valid_domain(cb):
            return cb, Source.CLEARBIT

        oc = opencorporates.guess_domain(company, country)
        if oc and is_valid_domain(oc):
            return oc, Source.OPENCORPORATES

        guessed = _fallback_guess(company, tlds)
        if guessed:
            return guessed, Source.GUESSED

    return None, Source.NONE


def enrich_row(
    index: int,
    existing_domain: Optional[str],
    company: Optional[str],
    country: Optional[str],
    tlds: Iterable[str],
) -> EnrichmentResult:
    """Resolve and validate a single row's domain.

    Returns an EnrichmentResult; never raises for ordinary lookup failures.
    """
    try:
        tlds_list = list(tlds)
        domain, source = _resolve_domain(existing_domain, company, country, tlds_list)
        if not domain:
            return EnrichmentResult(index=index, source=Source.NONE)

        probe = probe_domain(domain)
        ms_status = (
            dns_checks.microsoft_status(domain) if probe.exists else MicrosoftStatus.UNKNOWN
        )
        return EnrichmentResult(
            index=index,
            domain=domain,
            is_valid=probe.exists,
            microsoft_status=ms_status,
            source=source,
            slow=probe.slow,
        )
    except Exception as e:  # noqa: BLE001 — never let one row kill the batch
        return EnrichmentResult(
            index=index,
            source=Source.NONE,
            error=f"{type(e).__name__}: {e}",
        )
