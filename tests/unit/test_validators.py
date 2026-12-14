import pytest

from backend.common.validators import ValidationError, is_valid_short_id, validate_long_url, validate_ttl

OWN_HOST = "abc123.execute-api.us-east-1.amazonaws.com"


@pytest.mark.parametrize(
    "url",
    [
        "https://aws.amazon.com/dynamodb/",
        "http://example.com:8080/a?b=1&c=%20#d",
        "https://8.8.8.8/",
        "https://[2606:4700:4700::1111]/",
    ],
)
def test_valid_url_is_kept_unchanged(url):
    assert validate_long_url(url) == url


def test_url_is_trimmed():
    assert validate_long_url("  https://example.com/a \n") == "https://example.com/a"


def test_non_ascii_url_becomes_ascii():
    result = validate_long_url("https://vi.wikipedia.org/wiki/Điện toán")

    assert result == "https://vi.wikipedia.org/wiki/%C4%90i%E1%BB%87n%20to%C3%A1n"


def test_non_ascii_host_is_idna_encoded():
    result = validate_long_url("https://tênmiền.vn:8443/x")

    assert result.startswith("https://xn--")
    assert result.endswith(".vn:8443/x")
    assert result.isascii()


@pytest.mark.parametrize(
    "value, code",
    [
        (None, "MISSING_URL"),
        (123, "MISSING_URL"),
        ("   ", "EMPTY_URL"),
        ("https://example.com/\x00", "INVALID_CHARACTERS"),
        ("https://exa\r\nmple.com/", "INVALID_CHARACTERS"),
        ("https://example.com/\ud800", "INVALID_CHARACTERS"),
        ("https://example.com/" + "a" * 2048, "URL_TOO_LONG"),
        ("javascript:alert(1)", "UNSUPPORTED_SCHEME"),
        ("data:text/html,<script>alert(1)</script>", "UNSUPPORTED_SCHEME"),
        ("file:///etc/passwd", "UNSUPPORTED_SCHEME"),
        ("ftp://example.com/", "UNSUPPORTED_SCHEME"),
        ("example.com", "UNSUPPORTED_SCHEME"),
        ("https:///path", "INVALID_HOST"),
        ("https://intranet/", "INVALID_HOST"),
        ("https://example.com@evil.com/", "INVALID_HOST"),
        ("https://evil.com\\.good.com/", "INVALID_HOST"),
        ("https://example.com:99999/", "INVALID_HOST"),
        ("https://exa mple.com/", "INVALID_HOST"),
        ("https://%6c%6fcalhost.com/", "INVALID_HOST"),
        ("http://[::1/", "INVALID_HOST"),
    ],
)
def test_invalid_url_is_rejected_with_code(value, code):
    with pytest.raises(ValidationError) as excinfo:
        validate_long_url(value)

    assert excinfo.value.code == code


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost/",
        "http://LOCALHOST./",
        "http://app.localhost/",
        "http://printer.local/",
        "http://db.internal/",
        "http://127.0.0.1/",
        "http://10.0.0.5/",
        "http://192.168.1.1/",
        "http://172.16.0.1/",
        "http://100.64.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://0.0.0.0/",
        "http://224.0.0.1/",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://[fe80::1]/",
        "http://2130706433/",
        "http://127.1/",
        "http://0x7f.0.0.1/",
        "http://0177.0.0.1/",
        "http://ｌocalhost/",
    ],
)
def test_internal_addresses_are_blocked(url):
    with pytest.raises(ValidationError) as excinfo:
        validate_long_url(url)

    assert excinfo.value.code == "BLOCKED_HOST"


def test_own_api_domain_is_blocked():
    with pytest.raises(ValidationError) as excinfo:
        validate_long_url(f"https://{OWN_HOST.upper()}/Prod/aB3x9Kq", own_hosts=[OWN_HOST])

    assert excinfo.value.code == "BLOCKED_HOST"


@pytest.mark.parametrize("value, expected", [(None, 86400), (30, 30), (2592000, 2592000)])
def test_valid_ttl(value, expected):
    assert validate_ttl(value, default=86400) == expected


@pytest.mark.parametrize("value", [29, 2592001, 0, -1, "3600", 3600.5, True])
def test_invalid_ttl(value):
    with pytest.raises(ValidationError) as excinfo:
        validate_ttl(value, default=86400)

    assert excinfo.value.code == "INVALID_TTL"


@pytest.mark.parametrize(
    "short_id, valid",
    [("aB3x9Kq", True), ("a_-1", True), ("abc", False), ("a" * 17, False), ("bad$id", False), ("abcd\n", False)],
)
def test_short_id_format(short_id, valid):
    assert is_valid_short_id(short_id) is valid
