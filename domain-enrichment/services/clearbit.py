"""Clearbit Autocomplete client.

Note: after HubSpot acquired Clearbit the public autocomplete endpoint became
unreliable. We keep it as a low-cost first guess but never crash the pipeline
if it fails.
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Optional
from urllib.parse import quote_plus

import requests

from config import HTTP_TIMEOUT_SEC, USER_AGENT
from core.domain_utils import clean_domain

log = logging.getLogger(__name__)

_CLEARBIT_URL = "https://autocomplete.clearbit.com/v1/companies/suggest"


@lru_cache(maxsize=4096)
def guess_domain(company: Optional[str]) -> Optional[str]:
    if not company or not isinstance(company, str):
        return None
    try:
        r = requests.get(
            _CLEARBIT_URL,
            params={"query": company},
            headers={"User-Agent": USER_AGENT},
            timeout=HTTP_TIMEOUT_SEC,
        )
        if r.status_code != 200:
            return None
        results = r.json()
        if not results:
            return None
        return clean_domain(results[0].get("domain"))
    except (requests.RequestException, ValueError) as e:
        log.debug("Clearbit lookup failed for %r: %s", company, e)
        return None
