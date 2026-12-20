"""Build test-report.json from pytest's JUnit XML and POST it to the receiver.

Supports both Jenkins pipeline environment variables and local runs.
Usage:
    python scripts/make_report.py --generate   # generate test-report.json + email-body.txt
    python scripts/make_report.py --send       # POST existing test-report.json to RECEIVER_URL
    python scripts/make_report.py              # generate and send (if RECEIVER_URL is set)
"""
import argparse
import json
import os
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

JUNIT_FILE = "result.xml"
REPORT_FILE = "test-report.json"
EMAIL_BODY_FILE = "email-body.txt"


def parse_junit(path):
    tests = []
    if not os.path.exists(path):
        return tests
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return tests
    for case in root.iter("testcase"):
        classname = case.attrib.get("classname", "")
        name = case.attrib.get("name", "")
        full_name = f"{classname}::{name}" if classname else name
        bad = case.find("failure")
        if bad is None:
            bad = case.find("error")
        if bad is not None:
            message = (bad.attrib.get("message") or bad.text or "Test failed").strip()
            tests.append({"name": full_name, "result": "failed", "message": message[:2000]})
        elif case.find("skipped") is not None:
            tests.append({"name": full_name, "result": "skipped", "message": None})
        else:
            tests.append({"name": full_name, "result": "passed", "message": None})
    return tests


def build_payload():
    tests = parse_junit(JUNIT_FILE)
    passed = sum(1 for t in tests if t["result"] == "passed")
    failed = sum(1 for t in tests if t["result"] == "failed")
    skipped = sum(1 for t in tests if t["result"] == "skipped")

    repo = (
        os.environ.get("GIT_URL")
        or os.environ.get("GITHUB_REPOSITORY")
        or "khubaibhussain/assignment-portal"
    )
    branch = (
        os.environ.get("GIT_BRANCH")
        or os.environ.get("GITHUB_REF_NAME")
        or "main"
    )
    commit_sha = (
        os.environ.get("GIT_COMMIT")
        or os.environ.get("GITHUB_SHA")
        or "local"
    )
    job_name = os.environ.get("JOB_NAME", "local")
    build_number = os.environ.get("BUILD_NUMBER") or os.environ.get("GITHUB_RUN_NUMBER") or "local"
    build_url = os.environ.get("BUILD_URL", "")
    agent_name = os.environ.get("NODE_NAME", "local")

    status = "passed" if tests and failed == 0 else "failed"
    return {
        "repository": repo,
        "branch": branch,
        "commit_sha": commit_sha,
        "job_name": job_name,
        "build_number": build_number,
        "build_url": build_url,
        "agent_name": agent_name,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tests": tests,
        "summary": {
            "total": len(tests),
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "status": status,
        },
    }


def write_email_body(p):
    s = p["summary"]
    lines = [
        f"Job Name   : {p['job_name']}",
        f"Build #    : {p['build_number']}",
        f"Agent Name : {p['agent_name']}",
        f"Repository : {p['repository']}",
        f"Branch     : {p['branch']}",
        f"Commit     : {p['commit_sha']}",
        f"Build URL  : {p['build_url']}",
        f"Time (UTC) : {p['timestamp']}",
        "",
        f"OVERALL RESULT: {s['status'].upper()}",
        f"Total: {s['total']} | Passed: {s['passed']} | Failed: {s['failed']}",
        "",
        "Individual results:",
    ]
    if not p["tests"]:
        lines.append("  (no test results were produced)")
    for t in p["tests"]:
        lines.append(f"  [{t['result'].upper()}] {t['name']}")
        if t["message"]:
            lines.append(f"      {t['message'].splitlines()[0]}")
    lines += ["", "The full JSON report is attached/archived in Jenkins."]
    with open(EMAIL_BODY_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def send(payload, url):
    data = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, data=data, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                print(f"Report delivered to receiver {url} (HTTP {resp.status}): {body}")
                return True
        except (urllib.error.URLError, OSError) as exc:
            print(f"Attempt {attempt}/3 failed sending to {url}: {exc}")
            time.sleep(3)
    print(f"ERROR: could not deliver report to receiver {url}.")
    return False


def main():
    parser = argparse.ArgumentParser(description="Generate and/or send CI test report JSON.")
    parser.add_argument("--generate", action="store_true", help="Only generate test-report.json")
    parser.add_argument("--send", action="store_true", help="Only send existing test-report.json")
    args = parser.parse_args()

    do_generate = args.generate or (not args.generate and not args.send)
    do_send = args.send or (not args.generate and not args.send)

    payload = None
    if do_generate:
        payload = build_payload()
        with open(REPORT_FILE, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=4)
        write_email_body(payload)
        print(f"Generated {REPORT_FILE}: {json.dumps(payload['summary'])}")

    if do_send:
        if payload is None:
            with open(REPORT_FILE, "r", encoding="utf-8") as f:
                payload = json.load(f)
        url = os.environ.get("RECEIVER_URL", "").strip()
        if not url:
            print("WARNING: RECEIVER_URL is not set - report was NOT sent.")
            return
        send(payload, url)


if __name__ == "__main__":
    main()
