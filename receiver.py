"""Local HTTP receiver: saves the CI test report as test-report.json.

Must run on the host machine (outside Docker), bound to 0.0.0.0:5001 so the
Jenkins Agent container can reach it at http://host.docker.internal:5001/report.
"""
import json
import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPORT_FILE = os.path.join(BASE_DIR, "test-report.json")
HISTORY_DIR = os.path.join(BASE_DIR, "received-reports")


@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "receiver running", "port": 5001}), 200


@app.route("/report", methods=["POST"])
def receive_report():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"status": "error", "message": "Body must be a JSON object"}), 400

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    os.makedirs(HISTORY_DIR, exist_ok=True)
    summary = data.get("summary", {})
    build_num = str(data.get("build_number", "unknown")).replace("/", "_")
    status = str(summary.get("status", "unknown"))
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    history_file = os.path.join(HISTORY_DIR, f"build-{build_num}-{status}-{ts}.json")
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    print(
        f"[receiver] Report saved -> {REPORT_FILE} | "
        f"job={data.get('job_name', 'n/a')} build=#{data.get('build_number', 'n/a')} "
        f"agent={data.get('agent_name', 'n/a')} commit={str(data.get('commit_sha', ''))[:7]} "
        f"status={status} passed={summary.get('passed')} failed={summary.get('failed')}",
        flush=True,
    )
    return jsonify({"status": "success", "message": "Report saved", "file": REPORT_FILE}), 200


if __name__ == "__main__":
    print("[receiver] Listening on http://0.0.0.0:5001/report", flush=True)
    app.run(host="0.0.0.0", port=5001)
