#!/usr/bin/env bash
set -euo pipefail

CONTROLLER_URL="${JENKINS_URL:-http://fa23-bse-041-jenkins-controller:8080}"
NODE_NAME="${JENKINS_AGENT_NAME:-fa23-bse-041-linux}"
WORKDIR="${JENKINS_AGENT_WORKDIR:-/home/jenkins/agent}"
ADMIN_USER="${JENKINS_ADMIN_USER:-admin}"
ADMIN_PASS="${JENKINS_ADMIN_PASSWORD:-admin123}"

echo "[agent] Waiting for Jenkins Controller at ${CONTROLLER_URL} ..."
for i in $(seq 1 60); do
    code="$(curl -s -o /dev/null -w '%{http_code}' "${CONTROLLER_URL}/login" || true)"
    if [ "${code}" = "200" ]; then
        echo "[agent] Controller is reachable (HTTP 200)."
        break
    fi
    sleep 3
done

if [ -z "${JENKINS_SECRET:-}" ]; then
    echo "[agent] Fetching JNLP secret for node '${NODE_NAME}' ..."
    for i in $(seq 1 30); do
        JNLP_XML="$(curl -fsSL -u "${ADMIN_USER}:${ADMIN_PASS}" "${CONTROLLER_URL}/computer/${NODE_NAME}/jenkins-agent.jnlp" || true)"
        if [ -n "${JNLP_XML}" ]; then
            JENKINS_SECRET="$(python3 -c '
import sys, xml.etree.ElementTree as ET
root = ET.fromstring(sys.stdin.read())
args = root.findall(".//argument")
print(args[0].text.strip() if args else "")
' <<< "${JNLP_XML}" || true)"
            if [ -n "${JENKINS_SECRET}" ]; then
                echo "[agent] Retrieved JNLP secret successfully."
                break
            fi
        fi
        sleep 3
    done
fi

if [ -z "${JENKINS_SECRET:-}" ]; then
    echo "[agent] ERROR: Could not obtain JNLP secret for ${NODE_NAME}." >&2
    exit 1
fi

export JENKINS_URL="${CONTROLLER_URL}"
export JENKINS_AGENT_NAME="${NODE_NAME}"
export JENKINS_SECRET
export JENKINS_AGENT_WORKDIR="${WORKDIR}"
export JENKINS_WEB_SOCKET="true"

echo "[agent] Connecting node '${NODE_NAME}' to ${CONTROLLER_URL} via WebSocket..."
exec /usr/local/bin/jenkins-agent
