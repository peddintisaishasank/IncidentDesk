# Incident Desk with local ML

On Windows install Python 3.12, extract the whole folder, and double-click start.cmd. The first launch needs internet to install packages. Keep the console open and copy the temporary admin token to the browser at http://127.0.0.1:8000. Choose Open / refresh, Load sample ticket and fields, then Analyze incident. Expect Fileservice and Reassignment predicted. Use a demo bank and leave cloud off when trying synthetic data. A duplicate shares the existing report until reviewed.

## Which model runs?

- Select the ticket checkbox for human-written IT requests. Linear SVM classified 413 of 519 unseen tickets correctly (79.58%). No novel EOL cases were available for testing.
- Select reassignment when you have all ten benchmark fields. Extra Trees classified 3,256 of 4,816 later incidents correctly (67.61%). It led the test comparison by 16 cases over validation winner logistic regression. The fields use anonymized identifiers unique to that dataset. An unrelated ServiceNow instance requires its own mapping or retraining. This predicts a change of analyst or group, not severity or root cause.
- Both predictions run locally, persist in reports and leave severity, notifications and approvals unchanged. Metadata stays in the local database. The separate cloud opt-in can transmit text. Ordinary logs keep the original behavior. Historical summary tags are experimental.

## API

Admin GET /triage-options lists allowed strings and a sample. For POST /incidents or /queue use a JSON body with log, optional ticket boolean, and optional servicenow object matching Study/sample.json. A missing object skips reassignment. Partial or unrecognized codes return 422. The watcher sends logs only. Both prediction options participate in duplicate detection.

The Study directory contains fitted models, evaluation results, training code and download instructions. Run retraining in a separate copy with Study/requirements.txt. The app pins the two runtime model checksums in triage.py. If intentionally replacing models, verify them first, update checksums and regenerate options.json from the new encoder and test before deploying. Never load untrusted joblib files. Model dependencies are included in the root requirements. See Study/README.md for dataset credit and limitations.

**ML edition** See MODEL.md for the bundled experimental tagger and its limitations. The optional MODEL_DATA workflow below is separate.

# Incident desk

A local DevOps triage assistant for Python 3.12. Cloud access defaults to off.
The application never runs recommended commands. A human decides which resolutions enter memory.

## Windows quick start

Extract the ZIP. Open PowerShell inside IncidentAgent and run

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe launch.py
```

If your Python launcher uses a different installed version, use that version in the first command. Tests ran with Python 3.12. On Linux use python3.12 and .venv/bin/python.

1. Open http://127.0.0.1:8000 and paste the temporary token printed in your terminal. Click **Open / refresh**. Keep this token private. Set PORT=9000 in .env if 8000 is occupied.
2. Submit the synthetic log `ERROR TLS certificate expired`. Expect Certificate, P3, offline guidance and no history on a fresh bank. Offline guidance is a checklist, with no model inference.
3. For this synthetic test only, enter “Test certificate renewed after checking expiry” and approve. Submit the same log again. Expect two events, a reopened incident and the verified resolution in history. Reject to skip learning. Use a separate bank for real work.
4. Stop with Ctrl+C. SQLite data persists in incidents.db in your working folder. Protect this file. Use the same working folder on restart.

## Optional integrations

Copy .env.example to .env once. Restart after changes. Never commit credentials. Use a unique BANK_ID per project and environment. Only connect a dedicated Hindsight bank containing reviewed data. The app cannot verify who wrote external memories.

- Set ADMIN_TOKEN to a random secret for stable access. READER_TOKEN is optional and must differ. Generate each separately with `python -c "import secrets;print(secrets.token_urlsafe(32))"`. Readers see incident details. Only admins can submit and review.
- ALLOW_CLOUD=yes enables configured cloud integrations. GROQ_API_KEY sends the filtered log and selected history to Groq. Choose one of llama-3.3-70b-versatile or llama-3.1-8b-instant if available to your account. No automatic model discovery. Verify access before relying on inference.
- HINDSIGHT_API_KEY enables recall and approved writes. Set HINDSIGHT_BASE_URL to the trusted HTTPS origin for your account, without a path. Verify with a synthetic incident in a clean bank, then inspect Sync and Recall separately. Local history alone does not prove remote storage. Queued or unconfirmed writes need manual verification. No background resync.
- For local inference install Ollama separately and set OLLAMA_MODEL to a locally installed model tag. The app uses 127.0.0.1:11434 when Groq is off or fails. In Docker this address is inside the container.
- SLACK_WEBHOOK enables P1/P2 notifications containing only bank, priority, category and ID. No message on repeated pending incidents.
- For PostgreSQL install `python -m pip install "psycopg[binary]>=3.2,<4"` and set DATABASE_URL to a PostgreSQL connection URI. The database user must be able to create tables. Existing SQLite data is not migrated. The supplied Docker image uses SQLite.
- To follow a local text file, configure a stable ADMIN_TOKEN and run `.\.venv\Scripts\python.exe watch.py C:\logs\app.log` in a second terminal. It starts at EOF and forwards new matching lines one by one. Restart after file replacement or request failure. Accepted lines enter a database queue. The watcher has no multiline assembly or replay before acceptance.

## API and deployment

Send Authorization with Bearer followed by a space and your token. GET /incidents returns the latest 50 records plus all-time priority counts. POST /incidents accepts {"log":"ERROR timeout"}. POST /incidents/{id}/review accepts {"approve":true,"resolution":"confirmed cause and fix"} or {"approve":false}. Refresh to see updates.

```sh
docker build -t incident-desk .
docker run --rm --env-file .env -p 127.0.0.1:8000:8000 -v incident-data:/data incident-desk
```

## Operational limits

- This is a single-team prototype. Keep loopback binding. Before shared deployment add TLS and enable identity integration, rate limits, retention policies and backups. A process interruption can leave incomplete reports. Review a case only after analysis finishes.
- Regex redaction is best effort. Remove sensitive information before ingestion. Stored data is plaintext. History and model output are untrusted. Evidence must occur in the log and source IDs must exist, but this cannot establish causality or block all prompt injection.
- Priority and category use keyword rules. Validate impact manually. Optional ML covers category only. No calibrated confidence score. Collect labelled incidents and evaluate on a held-out time range before introducing ML.
- File picker limit is 100 KB. API limit is 100,000 characters and 256,000 request bytes. Split large logs by incident. The app prioritizes error lines, keeps up to 800 characters per unique line and 6,000 characters overall. Inspect original logs for missing context.
- Deduplication matches identical sanitized text after trimming. Varying timestamps can split incidents. Local retrieval ranks the last 200 approved records by keyword overlap and selects up to three. Remote retrieval adds up to three. Matches can be irrelevant. Reopening preserves prior approved versions.
- Cloud calls are synchronous and use per-operation timeouts. Recall and inference retry once on selected transient errors. A retry may incur extra cost. Check provider status in each report. No guarantee of external service availability.
- Automated tests use temporary SQLite and mocked external requests. Live cloud integrations, PostgreSQL, Ollama, Docker and browser interactions require environment-specific checks.

## V3 operations

On Windows with Python 3.12 double-click start.cmd. It creates a virtual environment, installs core dependencies, preserves existing .env, starts launch.py and opens your browser. Keep the terminal open. For Docker use a persistent ADMIN_TOKEN in .env and run `docker compose up --build`. The default image includes core SQLite functionality only. GET /health probes database access.

launch.py starts one queue consumer. For separate processes use agent.py plus worker.py with the same configuration, working directory and database. POST /queue takes the same body as /incidents and returns HTTP 202. The watcher uses /queue. Browser requests still use synchronous /incidents. Refresh to view new reports. Queued work survives restart. After a crash the claim expires in ten minutes. Jobs stop after three claims. Inspect the jobs table for expired leases with attempts >= 3. After resolving the cause, an operator can reset attempts and lease to zero for the affected job. Delivery is at least once and notifications may repeat. Synchronous submissions do not have this recovery. GET /audit lists 100 recent submissions and reviews for admins. The audit table is local and mutable.

### Identity provider

Optional bearer token mode replaces both local tokens. Set OIDC_ISSUER, OIDC_AUDIENCE and JWKS_URL for a trusted issuer. Supply an RS256 API access token with exp, iat, sub and roles array containing incident-reader or incident-admin. Paste the access token into the dashboard. No interactive SSO or refresh flow is bundled. Use a dedicated audience per deployment. The watcher supports local tokens only. Validate roles with your identity team before deployment.

### Train from reviewed data

Prepare private UTF-8 cases.csv with columns log,category ordered oldest first. Use independent human labels, one row per incident, consistent category names and representative examples per class. Keep related incidents together to avoid leakage. Use the same virtual environment for each command.

```
python -m pip install -r requirements-ml.txt
python check_ml.py
python learning.py cases.csv training.json
```

The first check uses synthetic logs only. The training command removes exact duplicate summaries, compares rules and logistic regression on the newest 20 percent, and writes sanitized training examples. Inspect per-class recall and macro F1 before enabling. Set MODEL_DATA=training.json in .env and restart to train on all examples at first use. Leave blank for rules. Treat the JSON as sensitive. Use a separate real evaluation set to verify diagnoses against confirmed causes with engineer review. No real accuracy estimate is included.

### Checks performed

24 unit/API tests passed. Run python benchmark.py for a temporary offline SQLite exercise with 200 submissions, eight concurrent clients and 50 unique reports. It measures in-process enqueue latency, excluding network and AI calls. The synthetic ML smoke test passed. The browser workflow passed in Linux Chromium. Live providers, identity tenant, Docker, PostgreSQL and Windows remain unverified. FastAPI issued a test-client deprecation warning for httpx. Recheck compatibility before upgrading.
