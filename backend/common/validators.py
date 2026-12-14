"""Input validation and sanitization (docs/architecture/api-contract.md, section 2)."""

import ipaddress
import re
import string
from urllib.parse import quote, urlsplit

SHORT_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{4,16}$")

MAX_URL_LENGTH = 2048
MIN_TTL_SECONDS = 30
MAX_TTL_SECONDS = 2592000  # 30 days

ALLOWED_SCHEMES = {"http", "https"}
BLOCKED_SUFFIXES = (".localhost", ".local", ".internal")

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
_HOST_LABEL = re.compile(r"^(?!-)[a-z0-9_-]{1,63}(?<!-)$")
# A browser reads a host whose last label is a number (127.1, 0x7f.0.0.1) as an IPv4 address.
_NUMERIC_LABEL = re.compile(r"^(\d+|0x[0-9a-f]*)$")


class ValidationError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def is_valid_short_id(short_id: str) -> bool:
    return bool(SHORT_ID_PATTERN.fullmatch(short_id or ""))


def validate_ttl(value, default: int) -> int:
    if value is None:
        return default
    # bool is a subclass of int, so it has to be rejected explicitly.
    if isinstance(value, bool) or not isinstance(value, int) or not MIN_TTL_SECONDS <= value <= MAX_TTL_SECONDS:
        raise ValidationError(
            "INVALID_TTL",
            f"ttl_seconds phải là số nguyên từ {MIN_TTL_SECONDS} đến {MAX_TTL_SECONDS}.",
        )
    return value


def validate_long_url(value, own_hosts=()) -> str:
    """Return the sanitized, ASCII-only URL or raise ValidationError.

    own_hosts: host names of this service, blocked to prevent self-shortening loops.
    """
    if not isinstance(value, str):
        raise ValidationError("MISSING_URL", "Thiếu trường long_url (chuỗi).")

    url = value.strip()
    if not url:
        raise ValidationError("EMPTY_URL", "URL không được để trống.")
    if _CONTROL_CHARS.search(url) or not _is_encodable(url):
        raise ValidationError("INVALID_CHARACTERS", "URL chứa ký tự điều khiển hoặc ký tự không hợp lệ.")
    _check_length(url)

    try:
        parts = urlsplit(url)
        hostname = parts.hostname
        parts.port  # raises ValueError when the port is not a number in 0-65535
    except ValueError:
        raise ValidationError("INVALID_HOST", "Địa chỉ máy chủ hoặc cổng không hợp lệ.") from None

    if parts.scheme not in ALLOWED_SCHEMES:
        raise ValidationError("UNSUPPORTED_SCHEME", "URL chỉ hỗ trợ giao thức http hoặc https.")
    # "user@host" is a common way to disguise the real destination.
    if not hostname or "@" in parts.netloc or "\\" in parts.netloc:
        raise ValidationError("INVALID_HOST", "Tên miền trong URL không hợp lệ.")

    ascii_host = _to_ascii_host(hostname)
    _check_host(ascii_host, own_hosts)

    # Location headers must be ASCII: IDNA-encode the host and percent-encode the rest.
    netloc = parts.netloc
    if not netloc.isascii():
        netloc = ascii_host if parts.port is None else f"{ascii_host}:{parts.port}"
    rest = url[url.index("//") + 2 + len(parts.netloc):]
    normalized = f"{parts.scheme}://{netloc}{quote(rest, safe=string.punctuation)}"
    _check_length(normalized)
    return normalized


def _check_length(url: str) -> None:
    if len(url) > MAX_URL_LENGTH:
        raise ValidationError("URL_TOO_LONG", f"Độ dài URL không được vượt quá {MAX_URL_LENGTH} ký tự.")


def _is_encodable(url: str) -> bool:
    try:
        url.encode("utf-8")
    except UnicodeEncodeError:  # lone surrogate, e.g. "\ud800" in the JSON body
        return False
    return True


def _to_ascii_host(hostname: str) -> str:
    if ":" in hostname:  # IPv6 literal
        return f"[{hostname}]"
    try:
        # IDNA also folds look-alikes such as full-width letters before the block list runs.
        return hostname.encode("idna").decode("ascii").lower().rstrip(".")
    except UnicodeError:
        raise ValidationError("INVALID_HOST", "Tên miền trong URL không hợp lệ.") from None


def _check_host(host: str, own_hosts) -> None:
    blocked = ValidationError("BLOCKED_HOST", "Không được rút gọn địa chỉ nội bộ hoặc chính dịch vụ này.")

    if host == "localhost" or host.endswith(BLOCKED_SUFFIXES):
        raise blocked
    if host in {h.lower() for h in own_hosts if h}:
        raise blocked

    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        ip = None

    if ip is not None:
        ip = getattr(ip, "ipv4_mapped", None) or ip  # ::ffff:127.0.0.1
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise blocked
        return

    labels = host.split(".")
    if _NUMERIC_LABEL.fullmatch(labels[-1]):  # non-standard IPv4 spelling
        raise blocked
    if len(labels) < 2 or len(host) > 253 or not all(_HOST_LABEL.fullmatch(label) for label in labels):
        raise ValidationError("INVALID_HOST", "Tên miền trong URL không hợp lệ.")
