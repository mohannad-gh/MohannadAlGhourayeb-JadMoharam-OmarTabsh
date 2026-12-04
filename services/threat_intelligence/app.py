# Service 4 - Threat Intelligence Service (port 5004)
# Omar Tabsh - 202400798
#
# Run from the project root:   python -m services.threat_intelligence.app
# Production (Docker):         waitress-serve --call services.threat_intelligence.app:create_app

import os

from flask import Flask

from common import config
from common.app_setup import configure_app
from common.audit_events import THREATS_SERVICE
from common.omar_errors import install_error_handlers
from services.threat_intelligence.feed import DEFAULT_TIMEOUT_SECONDS, ThreatFeedClient
from services.threat_intelligence.feed_routes import feed_bp
from services.threat_intelligence.repository import ThreatRepository
from services.threat_intelligence.routes import threats_bp

DEVELOPER = "Omar Tabsh"


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.update(
        SERVICE_NAME=THREATS_SERVICE,
        DATABASE_PATH=config.DATABASE_PATH,
        AUDIT_HOOK=None,          # None -> send events to the Audit Logging service over HTTP
        LOGS_SERVICE_URL=None,    # None -> config.service_url("logs")
        THREAT_FEED_URL=os.environ.get("THREAT_FEED_URL", ""),          # Sprint II external feed
        THREAT_FEED_TIMEOUT=float(os.environ.get("THREAT_FEED_TIMEOUT", DEFAULT_TIMEOUT_SECONDS)),
        MAX_CONTENT_LENGTH=1_048_576,
    )
    app.config.update(overrides or {})

    repository = ThreatRepository(app.config["DATABASE_PATH"])
    repository.create_table()
    app.extensions["threat_repository"] = repository
    app.extensions["threat_feed_client"] = ThreatFeedClient(app.config["THREAT_FEED_URL"],
                                                            app.config["THREAT_FEED_TIMEOUT"])

    app.register_blueprint(threats_bp, url_prefix=config.TABSH_ROUTE_PREFIX or None)
    app.register_blueprint(feed_bp, url_prefix=config.TABSH_ROUTE_PREFIX or None)
    configure_app(app, DEVELOPER)
    install_error_handlers(app)
    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=config.SERVICE_PORTS["threats"])
