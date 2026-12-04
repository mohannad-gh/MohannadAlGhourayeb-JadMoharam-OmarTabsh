# Malformed upstream fixture for the Security Reports 500 demonstration - DEMONSTRATION ONLY
# Omar Tabsh - 202400798
#
# Pretends to be the Threat Intelligence service but returns records whose IDs mix text and
# numbers. Sorting "recently added threats" then raises a TypeError inside the report builder,
# an unexpected server-side error: the Reports service must answer 500 without leaking details.

from flask import Flask, jsonify
from waitress import serve

app = Flask("fault-upstream")


@app.get("/threats")
def threats():
    same_date = "2026-12-01 09:00:00"
    return jsonify({"status": "success", "data": [
        {"threat_id": 1, "threat_type": "Domain", "severity": "High", "date_added": same_date},
        {"threat_id": "MALFORMED-ID", "threat_type": "Domain", "severity": "Low", "date_added": same_date},
    ]})


if __name__ == "__main__":
    serve(app, host="0.0.0.0", port=8081)
