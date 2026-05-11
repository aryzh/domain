from unittest.mock import patch

from core.enricher import enrich_row
from core.models import MicrosoftStatus, Source
from services.http_checks import HttpProbe


def _probe(exists: bool, elapsed: float = 0.1) -> HttpProbe:
    return HttpProbe(exists=exists, elapsed_sec=elapsed)


@patch("core.enricher.probe_domain")
@patch("core.enricher.dns_checks.microsoft_status")
def test_existing_domain_used_as_is(mock_ms, mock_probe):
    mock_probe.return_value = _probe(True)
    mock_ms.return_value = MicrosoftStatus.NOT_MICROSOFT

    result = enrich_row(0, "https://acme.com", "Acme", "USA", [".com"])

    assert result.domain == "acme.com"
    assert result.source == Source.EXISTING
    assert result.is_valid is True
    assert result.is_not_microsoft is True
    assert result.error is None


@patch("core.enricher.clearbit.guess_domain", return_value="acme.com")
@patch("core.enricher.probe_domain")
@patch("core.enricher.dns_checks.microsoft_status")
def test_falls_back_to_clearbit(mock_ms, mock_probe, _mock_cb):
    mock_probe.return_value = _probe(True)
    mock_ms.return_value = MicrosoftStatus.MICROSOFT

    result = enrich_row(1, None, "Acme", "USA", [".com"])

    assert result.source == Source.CLEARBIT
    assert result.domain == "acme.com"
    assert result.microsoft_status == MicrosoftStatus.MICROSOFT
    assert result.is_not_microsoft is False  # MICROSOFT is the only false case


@patch("core.enricher.clearbit.guess_domain", return_value=None)
@patch("core.enricher.opencorporates.guess_domain", return_value=None)
def test_returns_none_when_all_sources_fail(_mock_oc, _mock_cb):
    # No company name → no guessing attempted → source NONE.
    result = enrich_row(2, None, None, "USA", [".com"])
    assert result.domain is None
    assert result.source == Source.NONE
    assert result.is_valid is False


@patch("core.enricher.probe_domain")
@patch("core.enricher.dns_checks.microsoft_status", return_value=MicrosoftStatus.UNKNOWN)
@patch("core.enricher.clearbit.guess_domain", return_value=None)
@patch("core.enricher.opencorporates.guess_domain", return_value=None)
def test_fallback_guess_uses_tlds(_oc, _cb, _ms, mock_probe):
    # First candidate fails, second succeeds.
    mock_probe.side_effect = [_probe(False), _probe(True, elapsed=4.0), _probe(True, elapsed=4.0)]
    result = enrich_row(3, None, "Acme", "USA", [".com", ".io"])
    # Either acme.com (second call succeeds) or fallback continues; ensure source is GUESSED
    assert result.source == Source.GUESSED
    assert result.domain is not None


@patch("core.enricher.probe_domain", side_effect=RuntimeError("boom"))
def test_unexpected_error_captured(_mock_probe):
    result = enrich_row(4, "acme.com", "Acme", "USA", [".com"])
    assert result.error is not None
    assert result.source == Source.NONE
