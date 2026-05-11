"""Configuration constants for the domain enrichment app.

All tunable knobs live here so they are easy to find and to change without
touching business logic.
"""
from __future__ import annotations

# --- Networking ---
HTTP_TIMEOUT_SEC: float = 5.0
DNS_TIMEOUT_SEC: float = 3.0
HTTP_RETRIES: int = 1
USER_AGENT: str = "domain-enrichment/1.0 (+https://github.com/eugenevelboi/domain-enrichment)"

# --- Concurrency ---
MAX_WORKERS: int = 10

# --- Limits ---
MAX_CSV_ROWS: int = 50_000  # protect the Streamlit container from huge uploads
MAX_DOMAIN_LEN: int = 253   # RFC 1035

# --- Slow-lookup threshold (sec) ---
SLOW_LOOKUP_THRESHOLD_SEC: float = 3.0

# --- Microsoft mail provider markers (lower-case substring match on MX host) ---
MICROSOFT_MX_MARKERS: tuple[str, ...] = (
    "outlook.com",
    "office365.com",
    "microsoft.com",
    "protection.outlook.com",
    "mail.protection",
)

# --- Required CSV columns ---
REQUIRED_COLUMNS: tuple[str, ...] = (
    "profile_url",
    "first_name",
    "last_name",
    "current_company",
    "organization_domain_1",
    "current_company_position",
)

# --- Country → TLD candidates (used for fallback guessing) ---
# OpenCorporates jurisdiction codes are appended where they exist; this fixes
# the original bug where "USA"/"UK" were passed straight to the API and never
# matched. None means "do not query OpenCorporates for this country".
COUNTRY_TLDS: dict[str, list[str]] = {
    "USA": [".com", ".io", ".ai"],
    "UK": [".co.uk", ".com", ".io", ".ai"],
    "Canada": [".ca", ".com", ".io", ".ai"],
    "Germany": [".de", ".com", ".io", ".ai"],
    "France": [".fr", ".com", ".io", ".ai"],
    "Netherlands": [".nl", ".com", ".io", ".ai"],
    "Belgium": [".be", ".com", ".io", ".ai"],
    "Sweden": [".se", ".com", ".io", ".ai"],
    "Austria": [".at", ".com", ".io", ".ai"],
    "Switzerland": [".ch", ".com", ".io", ".ai"],
    "Denmark": [".dk", ".com", ".io", ".ai"],
    "Finland": [".fi", ".com", ".io", ".ai"],
    "Norway": [".no", ".com", ".io", ".ai"],
    "Ireland": [".ie", ".com", ".io", ".ai"],
    "Luxembourg": [".lu", ".com", ".io", ".ai"],
    "Iceland": [".is", ".com", ".io", ".ai"],
    "Spain": [".es", ".com", ".io", ".ai"],
    "Singapore": [".sg", ".com", ".io", ".ai"],
    "United Arab Emirates": [".ae", ".com", ".io", ".ai"],
    "New Zealand": [".nz", ".com", ".io", ".ai"],
    "South Africa": [".za", ".com", ".io", ".ai"],
    "Japan": [".jp", ".com", ".io", ".ai"],
    "Israel": [".il", ".com", ".io", ".ai"],
    "South Korea": [".kr", ".com", ".io", ".ai"],
    "Hong Kong": [".hk", ".com", ".io", ".ai"],
    "Taiwan": [".tw", ".com", ".io", ".ai"],
}

# Maps human-readable country name to a valid OpenCorporates jurisdiction code.
# https://api.opencorporates.com/documentation/API-Reference#jurisdictions
COUNTRY_TO_OC_CODE: dict[str, str | None] = {
    "USA": "us",
    "UK": "gb",
    "Canada": "ca",
    "Germany": "de",
    "France": "fr",
    "Netherlands": "nl",
    "Belgium": "be",
    "Sweden": "se",
    "Austria": "at",
    "Switzerland": "ch",
    "Denmark": "dk",
    "Finland": "fi",
    "Norway": "no",
    "Ireland": "ie",
    "Luxembourg": "lu",
    "Iceland": "is",
    "Spain": "es",
    "Singapore": "sg",
    "United Arab Emirates": "ae",
    "New Zealand": "nz",
    "South Africa": "za",
    "Japan": "jp",
    "Israel": "il",
    "South Korea": "kr",
    "Hong Kong": "hk",
    "Taiwan": "tw",
}

# Optional: subdomains we are willing to strip when normalising. Order matters:
# longer/more specific prefixes first.
STRIP_SUBDOMAINS: tuple[str, ...] = ("www", "careers", "info", "jobs", "shop")
