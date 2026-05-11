"""HTTP reachability checks with caching.

Reasons this exists as a service:
- The original code called `website_exists()` up to 3x per row (inside
  fallback_guess, then for `valid`, then a third time to time the request).
  We collapse this to a single timed call cached per process.
- All requests have an explicit timeout and a sane User-Agent.
"""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from functools import lru_cache
from typing import Optional

import requests
from urllib3.exceptions import LocationParseError

from config import HTTP_TIMEOUT_SEC, SLOW_LOOKUP_THRESHOLD_SEC, USER_AGENT
from core.domain_utils import is_valid_domain

log = logging.getLogger(__name__)

_session: Optional[requests.Session] = None


def _get_session() -> requests.Session:
    """Lazy-build a shared Session so connection pools are reused."""
    global _session
    if _session is None:
        s = requests.Session()
        s.headers.update({"User-Agent": USER_AGENT})
        _session = s
    return _session


@dataclass(frozen=True, slots=True)
class HttpProbe:
    exists: bool
    elapsed_sec: float

    @property
    def slow(self) -> bool:
        return self.elapsed_sec > SLOW_LOOKUP_THRESHOLD_SEC


@lru_cache(maxsize=4096)
def probe_domain(domain: Optional[str]) -> HttpProbe:
    """Return (exists, elapsed) for a domain. Cached per-process.

    Tries HTTPS first, then HTTP. Treats any 2xx/3xx as "exists".
    """
    if not is_valid_domain(domain):
        return HttpProbe(exists=False, elapsed_sec=0.0)
    assert domain is not None  # for type-checker
    session = _get_session()
    start = time.monotonic()
    for scheme in ("https", "http"):
        url = f"{scheme}://{domain}"
        try:
            r = session.head(url, timeout=HTTP_TIMEOUT_SEC, allow_redirects=True)
            if r.status_code < 400:
                return HttpProbe(exists=True, elapsed_sec=time.monotonic() - start)
        except (requests.RequestException, LocationParseError) as e:
            log.debug("HEAD %s failed: %s", url, e)
            continue
    return HttpProbe(exists=False, elapsed_sec=time.monotonic() - start)


def website_exists(domain: Optional[str]) -> bool:
    """Boolean shortcut used by callers that don't need timing."""
    return probe_domain(domain).exists
