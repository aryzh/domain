"""OpenCorporates client.

Fixes versus the original implementation:
- Country name is mapped to a real OpenCorporates jurisdiction code (config),
  instead of passing `"USA".lower()` which never matched anything.
- Explicit timeout.
- URL parameters are properly encoded via the `params` arg.
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Optional

import requests

from config import COUNTRY_TO_OC_CODE, HTTP_TIMEOUT_SEC, USER_AGENT
from core.domain_utils import clean_domain

log = logging.getLogger(__name__)

_OC_URL = "https://api.opencorporates.com/v0.4/companies/search"


@lru_cache(maxsize=4096)
def guess_domain(company: Optional[str], country: Optional[str]) -> Optional[str]:
    if not company or not isinstance(company, str):
        return None
    code = COUNTRY_TO_OC_CODE.get(country or "")
    if not code:
        return None  # we can't query without a valid jurisdiction code
    try:
        r = requests.get(
            _OC_URL,
            params={"q": company, "jurisdiction_code": code},
            headers={"User-Agent": USER_AGENT},
            timeout=HTTP_TIMEOUT_SEC,
        )
        if r.status_code != 200:
            return None
        companies = r.json().get("results", {}).get("companies", [])
        for entry in companies:
            url = entry.get("company", {}).get("homepage_url")
            if url:
                cleaned = clean_domain(url)
                if cleaned:
                    return cleaned
        return None
    except (requests.RequestException, ValueError) as e:
        log.debug("OpenCorporates lookup failed for %r/%s: %s", company, country, e)
        return None
