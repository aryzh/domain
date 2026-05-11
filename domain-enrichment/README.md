# Domain Enrichment Tool

A Streamlit app that takes a CSV of contacts with messy/missing company domains and fills the gaps using a chain of free sources: existing value → Clearbit Autocomplete → OpenCorporates → slug-based guessing. Each resolved domain is validated with an HTTPS/HTTP probe, and its MX records are inspected to flag Microsoft-hosted mailboxes.

## Project layout

```
domain-enrichment/
├── app.py               # Streamlit UI
├── config.py            # Constants: timeouts, country→TLD maps, etc.
├── core/
│   ├── domain_utils.py  # Pure string helpers (no I/O)
│   ├── enricher.py      # enrich_row() orchestration
│   └── models.py        # EnrichmentResult, Source, MicrosoftStatus
├── services/
│   ├── clearbit.py      # Clearbit Autocomplete client
│   ├── opencorporates.py
│   ├── http_checks.py   # Cached HTTP probe
│   └── dns_checks.py    # MX-based Microsoft detection
├── tests/               # pytest suite (mocks the network)
├── requirements.txt
├── requirements-dev.txt
└── pytest.ini
```

## Run locally

```bash
pip install -r requirements-dev.txt
pytest                 # run unit tests
streamlit run app.py   # launch the app
```

## Required CSV columns

`profile_url`, `first_name`, `last_name`, `current_company`, `organization_domain_1`, `current_company_position`.

The app validates these up front and aborts with a clear error if anything is missing.

## What was changed vs. the original

- Split the single-file script into `core/` + `services/` + `app.py` so each piece can be tested in isolation.
- Counter race condition fixed by aggregating in the main thread instead of mutating a shared dict from worker threads.
- `website_exists` is now called once per domain (cached via `functools.lru_cache`) instead of three times per row.
- All HTTP calls have explicit timeouts and a real `User-Agent`; bare `except:` blocks were replaced with narrow handlers and `logging`.
- The Microsoft check is now tri-state (`microsoft` / `not_microsoft` / `unknown`) so DNS errors don't silently masquerade as Microsoft.
- OpenCorporates queries use real jurisdiction codes (`us`, `gb`, …) — the original `"USA".lower()` never matched.
- Country names and company names are passed via `params=` so arbitrary characters can't break URL encoding.
- Streamlit state is keyed on the uploaded file's SHA-256 hash, so dropping a new CSV re-runs enrichment without a page refresh; a "Reset session" button is also available.
- CSV size is capped (`MAX_CSV_ROWS` in `config.py`) so an oversized upload can't OOM the container.
- Each row now carries an `error_reason` column when something blew up, surfaced in an expander in the UI.
