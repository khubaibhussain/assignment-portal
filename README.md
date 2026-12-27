# Assignment Submission Portal - Containerised CI/CD (CSC418 Lab Final)

- **Student Name:** Khubaib Hussain
- **Registration Number:** `FA23-BSE-041` (`fa23-bse-041`)
- **Course:** CSC418 - DevOps for Cloud Computing
- **Institution:** COMSATS University Islamabad, Attock Campus
- **GitHub Repository:** https://github.com/khubaibhussain/assignment-portal
- **Docker Hub Image (Bonus 1):** https://hub.docker.com/r/khubaibwxr/csc418-portal

This repository contains the containerised **Assignment Submission Portal** (Flask + `pytest`) with persistent storage via Docker named volumes, automated containerised testing, and a webhook-triggered **Jenkins Controller-Agent CI/CD pipeline**.

*(Note: Two compose files exist in this repository: `compose.yaml` runs the portal and its test service, while `docker-compose.yml` runs the Jenkins Controller and Agent.)*

---

## Method Comparison Summary

| Requirement | Dockerfile Method | Compose Method (`compose.yaml`) |
| --- | --- | --- |
| Build the image | `docker build -t csc418-portal:local .` | `build: .` entry of the `portal` service |
| Start the portal | `docker run -d --name portal-app -p 5000:5000 -e PORT=5000 -e DATA_DIR=/data -v portal_data:/data csc418-portal:local` | `docker compose -f compose.yaml up -d` |
| Persist submissions | Named volume mounted with `-v portal_data:/data` | Named volume `portal_data` declared under `volumes:` |
| Run the tests | `docker run --rm -e DATA_DIR=/tmp/test-data csc418-portal:local pytest -v` | `docker compose -f compose.yaml --profile test run --rm test` |

---

## Environment Configuration (Task 1)

- The portal reads `PORT` (default `5000`) and `DATA_DIR` (default `/data`) from environment variables and listens on `0.0.0.0`.
- Automated tests (`test_app.py`) run with temporary storage (`DATA_DIR=/tmp/test-data`) so they never modify real portal submissions.
- The three midterm test cases remain active:
  1. `test_valid_submission_is_saved_and_listed`
  2. `test_missing_registration_number_is_rejected`
  3. `test_invalid_url_is_rejected`

---

## Method 1: Dockerfile (`docker build` & `docker run`) - Task 2

Build the image:

```powershell
docker build -t csc418-portal:local .