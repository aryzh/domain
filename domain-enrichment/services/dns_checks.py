"""DNS-based checks (MX lookup for mail-provider detection)."""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Optional

import dns.exception
import dns.resolver

from config import DNS_TIMEOUT_SEC, MICROSOFT_MX_MARKERS
from core.domain_utils import is_valid_domain
from core.models import MicrosoftStatus

log = logging.getLogger(__name__)

_resolver: Optional[dns.resolver.Resolver] = None


def _get_resolver() -> dns.resolver.Resolver:
    """Configured resolver with explicit timeout."""
    global _resolver
    if _resolver is None:
        r = dns.resolver.Resolver()
        r.timeout = DNS_TIMEOUT_SEC
        r.lifetime = DNS_TIMEOUT_SEC
        _resolver = r
    return _resolver


@lru_cache(maxsize=4096)
def microsoft_status(domain: Optional[str]) -> MicrosoftStatus:
    """Determine whether a domain uses Microsoft for mail.

    Tri-state result, see core.models.MicrosoftStatus. The original code
    returned False both for "Microsoft" and "DNS error" — we keep them apart.
    """
    if not is_valid_domain(domain):
        return MicrosoftStatus.UNKNOWN
    assert domain is not None  # for type-checker
    try:
        answers = _get_resolver().resolve(domain, "MX")
    except (
        dns.resolver.NoAnswer,
        dns.resolver.NXDOMAIN,
        dns.resolver.NoNameservers,
        dns.exception.Timeout,
    ) as e:
        log.debug("MX lookup failed for %s: %s", domain, e)
        return MicrosoftStatus.UNKNOWN
    except Exception as e:  # noqa: BLE001 — last-resort guard around dnspython
        log.warning("Unexpected DNS error for %s: %s", domain, e)
        return MicrosoftStatus.UNKNOWN

    for rdata in answers:
        mx = str(rdata.exchange).lower()
        if any(marker in mx for marker in MICROSOFT_MX_MARKERS):
            return MicrosoftStatus.MICROSOFT
    return MicrosoftStatus.NOT_MICROSOFT
