# Local mock of an external threat-intelligence feed - DEMONSTRATION AND TESTS ONLY
# Omar Tabsh - 202400798
#
# Serves scripts/omar/feed_fixture.json (synthetic indicators) at GET /feeds/indicators.json.
# The fault modes below exist only in this mock, never in the Threat Intelligence service:
#
#   normal   200 with the fixture
#   slow     waits SLOW_SECONDS before answering (exercises the feed timeout)
#   broken   200 with invalid JSON
#   error    HTTP 500
#   html     200 with text/html instead of JSON
#
# Change mode:  POST /control/mode {"mode": "slow"}     Check: GET /control/mode
#
#   python -m scripts.omar.mock_threat_feed --port 18080

import argparse
import json
import time
from pathlib import Path

from flask import Flask, Response, jsonify, request

FIXTURE = Path(__file__).with_name("feed_fixture.json")
MODES = ("normal", "slow", "broken", "error", "html")
SLOW_SECONDS = 10


def create_app(mode="normal", slow_seconds=SLOW_SECONDS):
    app = Flask(__name__)
    state = {"mode": mode, "requests": 0}

    @app.get("/feeds/indicators.json")
    def indicators():
        state["requests"] += 1
        current = state["mode"]
        if current == "slow":
            time.sleep(slow_seconds)
        if current == "broken":
            return Response('{"feed": "Omar Mock Threat Feed", "indicators": [ {"type": "ipv4", ',
                            content_type="application/json")
        if current == "error":
            return jsonify({"error": "mock feed failure"}), 500
        if current == "html":
            return Response("<html><body>maintenance page</body></html>", content_type="text/html")
        return Response(FIXTURE.read_text(encoding="utf-8"), content_type="application/json")

    @app.get("/control/mode")
    def get_mode():
        return jsonify(state)

    @app.post("/control/mode")
    def set_mode():
        mode = (request.get_json(silent=True) or {}).get("mode")
        if mode not in MODES:
            return jsonify({"error": f"mode must be one of {MODES}"}), 400
        state["mode"] = mode
        return jsonify(state)

    return app


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Mock threat-intelligence feed (synthetic data)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=18080)
    parser.add_argument("--mode", choices=MODES, default="normal")
    args = parser.parse_args()
    from waitress import serve
    serve(create_app(args.mode), host=args.host, port=args.port)
