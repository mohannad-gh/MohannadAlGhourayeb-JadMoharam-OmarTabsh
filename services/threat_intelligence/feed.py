# Service 4 - Threat Intelligence: Sprint II enhancement "External Threat-Intelligence Feed"
# Omar Tabsh - 202400798
#
# Retrieves indicators from an external feed, normalizes them to this service's threat model,
# attributes them to their source, and rejects anything unsafe or malformed.
#
# Safety rules for external data:
#   - the feed URL comes only from server configuration (THREAT_FEED_URL), never from a request
#   - only http/https, no redirects, bounded connect/read timeouts, response size cap
#   - the body must be a JSON object with an "indicators" list; at most MAX_INDICATORS are read
#   - every value goes through the same ThreatValidator as manual input; text is stripped of
#     control characters and markup and truncated; unknown indicator types are rejected
#   - duplicates (inside the feed or already stored) are reported, never inserted twice

import json
import re
from urllib.parse import urlparse

import requests
import urllib3

from services.threat_intelligence.models import (
    DOMAIN, FILE_HASH, IP_ADDRESS, MALWARE_SIGNATURE, MAX_DESCRIPTION, MAX_SOURCE, SEVERITIES, ThreatValidator)

MAX_RESPONSE_BYTES = 1_000_000
MAX_INDICATORS = 500
DEFAULT_TIMEOUT_SECONDS = 3.0

# External type names -> this service's threat types
TYPE_MAP = {
    "ip": IP_ADDRESS, "ipv4": IP_ADDRESS, "ipv6": IP_ADDRESS, "ip-address": IP_ADDRESS,
    "domain": DOMAIN, "hostname": DOMAIN, "fqdn": DOMAIN,
    "md5": FILE_HASH, "sha1": FILE_HASH, "sha256": FILE_HASH, "sha512": FILE_HASH, "file-hash": FILE_HASH,
    "malware-signature": MALWARE_SIGNATURE, "signature": MALWARE_SIGNATURE, "yara": MALWARE_SIGNATURE,
}
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
_MARKUP = re.compile(r"<[^>]*>")
_FEED_NAME = re.compile(r"[^A-Za-z0-9 ._-]")


class FeedUnavailableError(Exception):
    """The feed could not be reached in time (503)."""


class FeedFormatError(Exception):
    """The feed answered, but not with a usable response (502)."""


def clean_text(value, limit):
    """Plain, single-line text: no control characters, no markup, bounded length."""
    text = _MARKUP.sub("", _CONTROL_CHARS.sub(" ", str(value)))
    return " ".join(text.split())[:limit]


def severity_for(entry):
    """Use an explicit severity if valid, otherwise derive it from a 0-100 confidence score."""
    raw = entry.get("severity")
    if isinstance(raw, str):
        for severity in SEVERITIES:
            if raw.strip().lower() == severity.lower():
                return severity
    confidence = entry.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not 0 <= confidence <= 100:
        raise ValueError("needs a valid severity or a confidence between 0 and 100")
    if confidence >= 90:
        return "Critical"
    if confidence >= 70:
        return "High"
    if confidence >= 40:
        return "Medium"
    return "Low"


def normalize_feed(document, existing_keys=frozenset()):
    """Turn a feed document into threats ready to store.

    Returns {"feed", "accepted": [threat...], "rejected": [{"index", "reason"}...],
             "duplicates": [{"index", "threat_type", "threat_value"}...]}
    """
    if not isinstance(document, dict) or not isinstance(document.get("indicators"), list):
        raise FeedFormatError("Feed body must be a JSON object with an 'indicators' list")
    feed_name = _FEED_NAME.sub("", str(document.get("feed") or "External feed"))[:40].strip() or "External feed"
    source = f"Feed: {feed_name}"[:MAX_SOURCE]

    result = {"feed": feed_name, "accepted": [], "rejected": [], "duplicates": []}
    seen = set(existing_keys)
    for index, entry in enumerate(document["indicators"][:MAX_INDICATORS]):
        try:
            if not isinstance(entry, dict):
                raise ValueError("entry is not an object")
            raw_type = str(entry.get("type", "")).strip().lower()
            if raw_type not in TYPE_MAP:
                raise ValueError(f"unsupported indicator type '{clean_text(raw_type, 30)}'")
            threat_type = TYPE_MAP[raw_type]
            value = entry.get("value")
            if not isinstance(value, str):
                raise ValueError("value must be a string")
            threat_value = ThreatValidator.normalize_value(threat_type, clean_text(value, 300))
            severity = severity_for(entry)
        except ValueError as exc:
            result["rejected"].append({"index": index, "reason": str(exc)})
            continue

        key = (threat_type, threat_value)
        if key in seen:
            result["duplicates"].append({"index": index, "threat_type": threat_type, "threat_value": threat_value})
            continue
        seen.add(key)
        external_id = clean_text(entry.get("id", index), 40)
        summary = clean_text(entry.get("description") or "No description supplied by the feed", 800)
        result["accepted"].append({
            "threat_type": threat_type, "threat_value": threat_value, "severity": severity, "source": source,
            "description": f"[{feed_name} #{external_id}] {summary}"[:MAX_DESCRIPTION],
        })
    if len(document["indicators"]) > MAX_INDICATORS:
        result["rejected"].append({"index": MAX_INDICATORS,
                                   "reason": f"feed truncated to the first {MAX_INDICATORS} indicators"})
    return result


class ThreatFeedClient:
    def __init__(self, url, timeout=DEFAULT_TIMEOUT_SECONDS):
        self.url = url
        self.timeout = timeout

    def fetch(self):
        """Download and parse the feed. Raises FeedUnavailableError or FeedFormatError."""
        if not self.url:
            raise FeedUnavailableError("No threat feed is configured (THREAT_FEED_URL)")
        if urlparse(self.url).scheme not in ("http", "https"):
            raise FeedUnavailableError("The configured threat feed URL must use http or https")
        timed_out = FeedUnavailableError(f"The threat feed did not answer within {self.timeout:g} seconds")
        try:
            response = requests.get(self.url, timeout=(min(self.timeout, 2.0), self.timeout),
                                    allow_redirects=False, stream=True, headers={"Accept": "application/json"})
        except requests.Timeout:
            raise timed_out
        except requests.RequestException:
            raise FeedUnavailableError("The threat feed is not reachable")
        with response:
            try:
                body = response.raw.read(MAX_RESPONSE_BYTES + 1, decode_content=True)
            except urllib3.exceptions.TimeoutError:
                raise timed_out
            except (urllib3.exceptions.HTTPError, OSError):
                raise FeedUnavailableError("The threat feed connection failed while reading")

        if response.status_code != 200:
            raise FeedFormatError(f"The threat feed answered HTTP {response.status_code}")
        if len(body) > MAX_RESPONSE_BYTES:
            raise FeedFormatError(f"The threat feed response exceeds {MAX_RESPONSE_BYTES} bytes")
        if "json" not in response.headers.get("Content-Type", ""):
            raise FeedFormatError("The threat feed did not return JSON")
        try:
            return json.loads(body)
        except ValueError:
            raise FeedFormatError("The threat feed returned invalid JSON")
