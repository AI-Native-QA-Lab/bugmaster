"""Read-only extraction of same-origin web entry points from supplied HTML."""

import hashlib
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from bugmaster_core.target_urls import canonical_http_url


class _EntryPointParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.entries = []
        self.base_href = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        tag_lower = tag.lower()
        if tag_lower == "base":
            href = attributes.get("href")
            if self.base_href is None and isinstance(href, str) and href.strip() and "\\" not in href:
                self.base_href = href.strip()
            return
        if tag_lower == "a" and "href" in attributes:
            self.entries.append(("GET", attributes["href"], "dom-anchor", False))
        elif tag_lower == "form":
            method = (attributes.get("method") or "GET").strip().upper()
            if method not in {"GET", "POST"}:
                method = "POST"
            self.entries.append(
                (method, attributes.get("action"), "dom-form", method != "GET")
            )


def discover_web_features(html, source_ref, page_url):
    """Extract links and forms from an HTML snapshot without using form values."""
    if not isinstance(html, str):
        raise ValueError("html-snapshot-invalid")
    if not isinstance(source_ref, str) or not source_ref.strip() or "#" in source_ref:
        raise ValueError("source-ref-invalid")
    source_ref = source_ref.strip()
    page_origin, canonical_page = canonical_http_url(page_url)
    parser = _EntryPointParser()
    parser.feed(html)
    parser.close()

    base_url = canonical_page
    if parser.base_href:
        try:
            base_url = canonical_http_url(urljoin(canonical_page, parser.base_href))[1]
        except ValueError:
            base_url = canonical_page

    features_by_key = {}
    blocked_origins = set()
    for method, reference, observation_kind, mutates in parser.entries:
        if reference is None or (
            isinstance(reference, str) and not reference.strip()
        ):
            if observation_kind != "dom-form":
                continue
            reference = canonical_page
        if isinstance(reference, str) and "\\" in reference:
            continue
        try:
            candidate = urljoin(base_url, reference.strip())
            candidate_origin, target_ref = canonical_http_url(candidate)
        except ValueError:
            continue
        if candidate_origin != page_origin:
            blocked_origins.add(candidate_origin)
            continue
        path = urlsplit(target_ref).path or "/"
        feature_key = (method, observation_kind, target_ref)
        if feature_key in features_by_key:
            continue
        stable_id = hashlib.sha256(
            "\n".join((source_ref, method, observation_kind, target_ref)).encode("utf-8")
        ).hexdigest()[:16]
        features_by_key[feature_key] = {
            "featureId": "web-{}".format(stable_id),
            "name": "{} {}".format(method, path),
            "surface": "web",
            "discoveryStatus": "discovered",
            "observationKind": observation_kind,
            "sourceRef": source_ref,
            "method": method,
            "path": path,
            "targetRef": target_ref,
            "mutates": mutates,
        }

    return {
        "schemaVersion": "1.0",
        "sourceRef": source_ref,
        "features": [features_by_key[key] for key in sorted(features_by_key)],
        "blockedTargets": [
            {"origin": origin, "reason": "external-origin-requires-authorization"}
            for origin in sorted(blocked_origins)
        ],
    }
