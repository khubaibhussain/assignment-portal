# Assignment Submission Portal — Jenkins CI Pipeline (CSC418 Assignment #3)

- **Student Registration Number:** `FA23-BSE-041` (`fa23-bse-041`)
- **Course:** CSC418 — DevOps for Cloud Computing
- **Institution:** COMSATS University Islamabad, Attock Campus
- **GitHub Repository:** https://github.com/khubaibhussain/assignment-portal

This project reuses the Midterm **Assignment Submission Portal** (Flask + `pytest`) and implements a complete **Continuous Integration (CI)** workflow using a **Jenkins Controller–Agent architecture** running in separate Docker containers, with a local Flask report receiver running on the host machine.

---

## Unique Resource Naming Convention (`fa23-bse-041`)

| Component | Name |
| --- | --- |
| Jenkins Controller container | `fa23-bse-041-jenkins-controller` |
| Jenkins Agent container | `fa23-bse-041-jenkins-agent` |
| Jenkins Agent node name | `fa23-bse-041-linux` |
| Jenkins Agent label | `fa23-bse-041-linux` |
| Jenkins Pipeline job | `fa23-bse-041-assignment-pipeline` |
| Controller persistent volume | `fa23-bse-041-jenkins-home` |
| Agent workspace volume | `fa23-bse-041-agent-workspace` |
| Docker bridge network | `fa23-bse-041-jenkins-network` |

---

## Architecture Overview

- **Jenkins Controller (`fa23-bse-041-jenkins-controller`)**:
  - Built-in executors set to **`0`** (only coordinates jobs, scheduling, build queue, config, and build history).
  - Resource limits: `2.0` CPUs, `2 GB` memory.
  - Persistent volume: `fa23-bse-041-jenkins-home:/var/jenkins_home`.
  - Exposed on `http://localhost:8081` (host port `8081` mapped to container `8080` to avoid colliding with any existing host service on `8080`) and port `50000`.
- **Jenkins Agent (`fa23-bse-041-jenkins-agent`)**:
  - Connects to the Controller via WebSocket as node `fa23-bse-041-linux` (label `fa23-bse-041-linux`, `2` executors).
  - Executes all pipeline stages in its own workspace (`/home/jenkins/agent`).
  - Resource limits: `1.5` CPUs, `1 GB` memory.
  - Persistent volume: `fa23-bse-041-agent-workspace:/home/jenkins/agent`.
  - Uses `host.docker.internal:host-gateway` to reach the local Flask report receiver at `http://host.docker.internal:5001/report`.
- **Local Report Receiver (`receiver.py`)**:
  - Runs directly on the host machine (outside Docker).
  - Binds to `0.0.0.0:5001` and accepts `POST /report`.
  - Saves the latest report to `test-report.json` and keeps timestamped copies in `received-reports/`.

---

## Prerequisites

- Docker Desktop (with WSL 2 backend on Windows 11) or Docker Engine on Linux
- Python 3.10+ on the host machine (for running the app and `receiver.py`)
- Git

---

## 1. Run the Existing Application Locally

```powershell
python -m pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser. The portal:
- Accepts student **Name**, **Registration Number**, **Assignment Title**, and **Submission URL**.
- Rejects missing/blank fields and invalid URLs.
- Saves and lists valid submissions.

Run automated tests locally:

```powershell
python -m pytest -v
```

Required test cases in `test_app.py`:
1. `test_valid_submission_is_saved_and_listed` — valid submission is saved and displayed.
2. `test_missing_registration_number_is_rejected` — missing registration number is rejected and not saved.
3. `test_invalid_url_is_rejected` — invalid URL is rejected and not saved.

---

## 2. Start the Local Flask Report Receiver (Host Machine)

Start this **before** triggering the Jenkins pipeline:

```powershell
python receiver.py
```

The receiver listens on `http://0.0.0.0:5001/report` (health check at `http://127.0.0.1:5001/`).

---

## 3. Start Jenkins Controller and Agent (Docker)

1. Optionally copy `.env.example` to `.env` and set your own `JENKINS_ADMIN_PASSWORD`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Build and start both containers:
   ```powershell
   docker compose up -d --build
   ```
3. Verify both containers, volumes, and network:
   ```powershell
   docker ps --filter "name=fa23-bse-041"
   docker volume ls --filter "name=fa23-bse-041"
   docker network ls --filter "name=fa23-bse-041"
   ```
4. Open Jenkins in your browser: `http://localhost:8081`
   - Default credentials (if `.env` is not customized): `admin` / `admin123`
   - Built-in executors on Controller: **`0`**
   - Agent node `fa23-bse-041-linux`: online with **`2`** executors and label `fa23-bse-041-linux`
   - Pipeline job `fa23-bse-041-assignment-pipeline`: automatically created and configured with **SCM Polling (`H/2 * * * *`)**

---

## 4. Pipeline Stages (`Jenkinsfile`)

Every stage runs on the Agent labeled `fa23-bse-041-linux`:

1. **Checkout** — retrieves the triggering commit from GitHub.
2. **Environment Check** — prints job name, build number, agent name, labels, workspace, hostname, and Python version.
3. **Install Dependencies** — creates `.venv` and installs `requirements.txt`.
4. **Test** — runs `pytest -v --junitxml=result.xml`. Uses `catchError(buildResult: 'FAILURE', stageResult: 'FAILURE')` so failing tests mark the Jenkins build **FAILED** while subsequent reporting stages still execute.
5. **Generate Report** — runs `scripts/make_report.py --generate` to produce `test-report.json` and `email-body.txt` with actual test results and pass/fail counts.
6. **Archive Artifacts** — archives `result.xml`, `test-report.json`, and `email-body.txt` in Jenkins.
7. **Send Report** — runs `scripts/make_report.py --send` to POST `test-report.json` to `http://host.docker.internal:5001/report` on every build (including failed builds).

Automatic triggering is configured via **SCM Polling (`H/2 * * * *`)**.

---

## 5. Verification Commands (Task 5 & Task 6)

Check resource limits and live usage:

```powershell
docker stats --no-stream fa23-bse-041-jenkins-controller fa23-bse-041-jenkins-agent
```

Check Agent workspace contents:

```powershell
docker exec fa23-bse-041-jenkins-agent ls -la /home/jenkins/agent/workspace/fa23-bse-041-assignment-pipeline
```

Demonstrate Agent queueing:

```powershell
docker stop fa23-bse-041-jenkins-agent
# Trigger fa23-bse-041-assignment-pipeline in Jenkins -> it waits in the Build Queue
docker start fa23-bse-041-jenkins-agent
# Agent reconnects automatically and executes the queued build
```

Demonstrate Passing → Failing → Corrected builds:
1. Push working code → build succeeds (`3 passed, 0 failed`), `test-report.json` received.
2. Introduce a deliberate validation defect in `app.py`, commit & push → build marked **FAILED**, failed `test-report.json` archived and received locally.
3. Fix the defect, commit & push → build succeeds again, updated `test-report.json` received locally.
