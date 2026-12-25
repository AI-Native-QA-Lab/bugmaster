"""Canonicalize HTTP targets without resolving, fetching, or authorizing them."""

from urllib.parse import unquote, urlsplit, urlunsplit


def _has_dot_segment(path):
    for segment in path.split("/"):
        if unquote(segment) in (".", ".."):
            return True
    return False


def canonical_http_url(value):
    """Return ``(origin, url_without_query_or_fragment)`` for an HTTP URL."""
    if (
        not isinstance(value, str)
        or not value.strip()
        or any(char.isspace() for char in value)
    ):
        raise ValueError("target-url-invalid")
    try:
        parsed = urlsplit(value.strip())
        hostname = parsed.hostname
        port = parsed.port
    except ValueError as error:
        raise ValueError("target-url-invalid") from error
    scheme = parsed.scheme.lower()
    if (
        scheme not in {"http", "https"}
        or not hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError("target-url-invalid")
    hostname = hostname.lower().rstrip(".")
    if not hostname:
        raise ValueError("target-url-invalid")
    if ":" in hostname:
        hostname = "[{}]".format(hostname)
    default_port = {"http": 80, "https": 443}[scheme]
    netloc = (
        hostname
        if port is None or port == default_port
        else "{}:{}".format(hostname, port)
    )
    path = parsed.path or "/"
    if _has_dot_segment(path) or "\\" in path:
        raise ValueError("target-url-invalid")
    origin = urlunsplit((scheme, netloc, "", "", ""))
    target = urlunsplit((scheme, netloc, path, "", ""))
    return origin, target
