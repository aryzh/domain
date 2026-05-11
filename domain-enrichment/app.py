"""Streamlit UI for domain enrichment.

This module is intentionally thin: it handles user input, kicks off batch
processing, and renders results. All real work lives in `core/` and
`services/`.
"""
from __future__ import annotations

import collections
import hashlib
import io
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Iterable

import pandas as pd
import streamlit as st

from config import COUNTRY_TLDS, MAX_CSV_ROWS, MAX_WORKERS, REQUIRED_COLUMNS
from core.enricher import enrich_row
from core.models import EnrichmentResult, Source

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

st.set_page_config(page_title="Domain Enrichment Tool", layout="centered")
st.title("🔍 Domain Enrichment & Validation Tool")


# ---------- helpers ----------

def _file_hash(buf: bytes) -> str:
    return hashlib.sha256(buf).hexdigest()


def _validate_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in REQUIRED_COLUMNS if c not in df.columns]


def _read_csv(uploaded) -> pd.DataFrame:
    """Read CSV with a row cap; returns a DataFrame restricted to known columns."""
    raw = uploaded.getvalue()
    df = pd.read_csv(io.BytesIO(raw), on_bad_lines="skip")
    if len(df) > MAX_CSV_ROWS:
        raise ValueError(
            f"CSV has {len(df):,} rows but the limit is {MAX_CSV_ROWS:,}. "
            "Split the file and try again."
        )
    return df


def _to_text(v: object) -> str | None:
    if v is None:
        return None
    if isinstance(v, float) and pd.isna(v):
        return None
    s = str(v).strip()
    return s or None


def _enrich_batch(
    df: pd.DataFrame, country: str, tlds: Iterable[str]
) -> tuple[pd.DataFrame, dict[Source, int]]:
    """Run the thread-pool over the DataFrame and return a copy with new columns."""
    out = df.copy()
    for col, default in (
        ("organization_domain_1", None),
        ("domain_valid", False),
        ("is_not_microsoft", True),
        ("microsoft_status", "unknown"),
        ("source", Source.NONE.value),
        ("slow_lookup", False),
        ("error_reason", None),
    ):
        if col not in out.columns:
            out[col] = default

    tlds_list = list(tlds)
    progress = st.progress(0.0)
    status_text = st.empty()
    counters: collections.Counter[Source] = collections.Counter()
    total = len(out)
    start_time = time.monotonic()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futures = [
            ex.submit(
                enrich_row,
                i,
                _to_text(row.get("organization_domain_1")),
                _to_text(row.get("current_company")),
                country,
                tlds_list,
            )
            for i, row in out.iterrows()
        ]
        for n, fut in enumerate(as_completed(futures), start=1):
            result: EnrichmentResult = fut.result()
            counters[result.source] += 1
            out.at[result.index, "organization_domain_1"] = result.domain
            out.at[result.index, "domain_valid"] = result.is_valid
            out.at[result.index, "is_not_microsoft"] = result.is_not_microsoft
            out.at[result.index, "microsoft_status"] = result.microsoft_status.value
            out.at[result.index, "source"] = result.source.value
            out.at[result.index, "slow_lookup"] = result.slow
            out.at[result.index, "error_reason"] = result.error

            progress.progress(n / total)
            elapsed = time.monotonic() - start_time
            eta = (elapsed / n) * (total - n) if n else 0
            status_text.text(
                f"Processing {n}/{total} | Elapsed: {int(elapsed)}s | ETA: {int(eta)}s"
            )

    progress.empty()
    status_text.empty()
    return out, dict(counters)


# ---------- UI ----------

with st.sidebar:
    st.header("Settings")
    country = st.selectbox(
        "🌍 Country for domain guessing", list(COUNTRY_TLDS.keys())
    )
    st.caption(
        f"Worker threads: {MAX_WORKERS} · Max rows: {MAX_CSV_ROWS:,}"
    )
    if st.button("🔄 Reset session"):
        for key in ("df_enriched", "counters", "file_hash", "uploaded_name"):
            st.session_state.pop(key, None)
        st.rerun()

uploaded_file = st.file_uploader("📤 Upload CSV", type=["csv"])

# Re-process if a different file is uploaded.
if uploaded_file is not None:
    new_hash = _file_hash(uploaded_file.getvalue())
    if st.session_state.get("file_hash") != new_hash:
        st.session_state.pop("df_enriched", None)
        st.session_state["file_hash"] = new_hash
        st.session_state["uploaded_name"] = uploaded_file.name

if uploaded_file is not None and "df_enriched" not in st.session_state:
    try:
        df = _read_csv(uploaded_file)
        missing = _validate_columns(df)
        if missing:
            st.error(
                "CSV is missing required columns: "
                + ", ".join(f"`{c}`" for c in missing)
            )
            st.stop()
        df = df[list(REQUIRED_COLUMNS)]
        tlds = COUNTRY_TLDS.get(country, [".com"])
        with st.spinner("Enriching…"):
            df_out, counters = _enrich_batch(df, country, tlds)
        st.session_state["df_enriched"] = df_out
        st.session_state["counters"] = counters
    except Exception as e:  # noqa: BLE001
        logging.exception("CSV processing failed")
        st.error(f"❌ Failed to read or process CSV: {e}")

# ---------- Results ----------

if "df_enriched" in st.session_state:
    df = st.session_state["df_enriched"]
    counters: dict[Source, int] = st.session_state.get("counters", {})
    uploaded_name = st.session_state.get("uploaded_name", "enriched")
    base = os.path.splitext(uploaded_name)[0] or "enriched"

    has_domain = df["organization_domain_1"].notna() & df["organization_domain_1"].astype(str).str.strip().ne("")
    df_valid = df[has_domain]
    df_failed = df[~has_domain]
    df_non_ms = df_valid[df_valid["is_not_microsoft"]]

    st.markdown("### 📊 Enrichment Summary")
    c1, c2, c3 = st.columns(3)
    c1.metric("✅ Enriched", len(df_valid))
    c2.metric("❌ Not enriched", len(df_failed))
    c3.metric("📭 Non-Microsoft", len(df_non_ms))

    st.write(
        "Sources: "
        f"🔎 Clearbit {counters.get(Source.CLEARBIT, 0)} · "
        f"🧾 OpenCorporates {counters.get(Source.OPENCORPORATES, 0)} · "
        f"🧠 Guessed {counters.get(Source.GUESSED, 0)} · "
        f"📁 Existing {counters.get(Source.EXISTING, 0)}"
    )

    n_errors = df["error_reason"].notna().sum()
    if n_errors:
        with st.expander(f"⚠️ {n_errors} row(s) had errors"):
            st.dataframe(df.loc[df["error_reason"].notna(), ["current_company", "error_reason"]])

    st.markdown("### 📥 Downloads")
    st.download_button(
        "📄 Full list",
        df_valid.to_csv(index=False),
        file_name=f"{base}_enriched_full.csv",
        mime="text/csv",
    )
    st.download_button(
        "💡 Non-Microsoft only",
        df_non_ms.to_csv(index=False),
        file_name=f"{base}_enriched_non_microsoft.csv",
        mime="text/csv",
    )
    st.download_button(
        "⚠️ Not enriched",
        df_failed.to_csv(index=False),
        file_name=f"{base}_enriched_not_enriched.csv",
        mime="text/csv",
    )
