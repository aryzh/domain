"""Data models used across modules."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Source(str, Enum):
    """Where the resolved domain came from."""

    EXISTING = "existing"
    CLEARBIT = "clearbit"
    OPENCORPORATES = "opencorporates"
    GUESSED = "guessed"
    NONE = "none"


class MicrosoftStatus(str, Enum):
    """Tri-state for the MX-based Microsoft check.

    The original code returned `False` for both "is Microsoft" and "DNS error",
    which silently lost information. We now distinguish them.
    """

    NOT_MICROSOFT = "not_microsoft"
    MICROSOFT = "microsoft"
    UNKNOWN = "unknown"


@dataclass(slots=True)
class EnrichmentResult:
    """Result of enriching a single row.

    Carries everything the UI needs to render a status table and the
    downstream CSVs. All fields except `index` may be unset/None on failure.
    """

    index: int
    domain: Optional[str] = None
    is_valid: bool = False
    microsoft_status: MicrosoftStatus = MicrosoftStatus.UNKNOWN
    source: Source = Source.NONE
    slow: bool = False
    error: Optional[str] = None

    @property
    def is_not_microsoft(self) -> bool:
        """Backwards-compatible boolean for export.

        Treats UNKNOWN as not_microsoft to be conservative (i.e., keep the
        record in the non-MS export rather than drop it silently).
        """
        return self.microsoft_status != MicrosoftStatus.MICROSOFT
