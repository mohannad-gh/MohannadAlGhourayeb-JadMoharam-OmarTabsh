# Service 4 - Threat Intelligence: Sprint II feed endpoints (External Threat-Intelligence Feed)
# Omar Tabsh - 202400798
#
# GET  /threats/feed/preview  Administrator, Analyst  retrieve + normalize, store nothing
# POST /threats/feed/import   Administrator           retrieve + normalize + store new indicators
# 503 = feed unreachable or too slow, 502 = feed answered with an unusable response.

from flask import Blueprint, current_app

from common.audit_client import audit_event
from common.audit_events import INFORMATION, THREAT_FEED_IMPORTED
from common.auth import current_user_id, require_roles
from common.omar_errors import service_unavailable
from common.responses import error, success
from common.roles import ADMIN, ANALYST
from services.threat_intelligence.feed import FeedFormatError, FeedUnavailableError, normalize_feed

feed_bp = Blueprint("threat_feed", __name__)


def _load_feed():
    """Return (normalized feed, None) or (None, error response)."""
    client = current_app.extensions["threat_feed_client"]
    repository = current_app.extensions["threat_repository"]
    try:
        document = client.fetch()
        candidates = normalize_feed(document)
    except FeedUnavailableError as exc:
        return None, service_unavailable(f"Threat feed unavailable: {exc}", retry_after=30)
    except FeedFormatError as exc:
        return None, error(f"Threat feed rejected: {exc}", 502)
    existing = repository.existing_keys((t["threat_type"], t["threat_value"]) for t in candidates["accepted"])
    for threat in [t for t in candidates["accepted"] if (t["threat_type"], t["threat_value"]) in existing]:
        candidates["accepted"].remove(threat)
        candidates["duplicates"].append({"threat_type": threat["threat_type"], "threat_value": threat["threat_value"],
                                         "already_stored": True})
    return candidates, None


def _summary(feed):
    return {"feed": feed["feed"], "accepted": len(feed["accepted"]), "rejected": len(feed["rejected"]),
            "duplicates": len(feed["duplicates"])}


# Preview External Feed - route developed by Omar Tabsh
@feed_bp.get("/threats/feed/preview")
@require_roles(ADMIN, ANALYST)
def preview_feed():
    feed, failure = _load_feed()
    if failure:
        return failure
    return success(feed, "Threat feed retrieved and normalized (nothing stored)", summary=_summary(feed))


# Import External Feed - route developed by Omar Tabsh
@feed_bp.post("/threats/feed/import")
@require_roles(ADMIN)
def import_feed():
    feed, failure = _load_feed()
    if failure:
        return failure
    created, duplicate_ids = current_app.extensions["threat_repository"].add_batch(feed["accepted"])
    summary = {**_summary(feed), "imported": len(created), "duplicates": len(feed["duplicates"]) + len(duplicate_ids)}
    if created:
        audit_event(THREAT_FEED_IMPORTED,
                    f"Imported {len(created)} indicator(s) from feed '{feed['feed']}' "
                    f"({summary['rejected']} rejected, {summary['duplicates']} duplicate)",
                    INFORMATION, user_id=current_user_id())
    return success({"imported": created, "rejected": feed["rejected"], "duplicates": feed["duplicates"]},
                   f"Imported {len(created)} new threat indicator(s) from {feed['feed']}",
                   201 if created else 200, summary=summary)
