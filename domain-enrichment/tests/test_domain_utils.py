import math

import pytest

from core.domain_utils import clean_domain, is_valid_domain, slugify_company


class TestCleanDomain:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("https://Example.com/about?x=1", "example.com"),
            ("http://www.example.com", "example.com"),
            ("careers.acme.io", "acme.io"),
            ("EXAMPLE.COM", "example.com"),
            ("  example.com  ", "example.com"),
            ("info.foo.bar", "foo.bar"),
        ],
    )
    def test_normalises(self, raw, expected):
        assert clean_domain(raw) == expected

    @pytest.mark.parametrize("raw", [None, "", "   ", 42, math.nan])
    def test_returns_none_for_empty(self, raw):
        assert clean_domain(raw) is None


class TestIsValidDomain:
    @pytest.mark.parametrize(
        "domain",
        [
            "example.com",
            "sub.example.co.uk",
            "a-b.example.io",
        ],
    )
    def test_valid(self, domain):
        assert is_valid_domain(domain)

    @pytest.mark.parametrize(
        "domain",
        [
            "",
            None,
            "no-tld",
            "double..dot.com",
            "-leading.com",
            "trailing-.com",
            "x" * 300 + ".com",
        ],
    )
    def test_invalid(self, domain):
        assert not is_valid_domain(domain)


def test_slugify_company():
    assert slugify_company("Acme & Co.") == ("acmeco", "acme-co")
    assert slugify_company("ACME") == ("acme", "acme")
    no_sep, dashed = slugify_company("  Foo  Bar!  ")
    assert no_sep == "foobar"
    assert dashed == "foo-bar"
