# Golden Config AI — Demo Guide

End-to-end guide for running the Golden Config AI multi-agent pipeline against
a GitHub repository and seeing real drift analysis in the web UI.

---

## What this demo does

Given a repo with two branches — one clean (**golden**) and one with deliberate
drift (**main**) — the pipeline:

1. Clones both branches into the container
2. Snapshots the drifted branch as a new `drift-*` branch in your remote
3. Diffs the snapshot against the golden branch
4. Runs 5 agents: Config Collector → Drift Detector → Guardrails & Policy →
   Triaging & Routing → Certification Engine
5. Produces a verdict (`APPROVED` / `REVIEW_REQUIRED` / `BLOCKED`) with
   findings, severities, and policy violations, viewable in the web UI

---

## Prerequisites

- **Docker + Docker Compose** (Docker Desktop on Mac/Windows, or
  `docker` + `docker compose` plugin on Linux)
- **An Anthropic API key** — [console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys)
- **A GitHub Personal Access Token** with `repo` scope (classic PAT) —
  [github.com/settings/tokens](https://github.com/settings/tokens)
- **A target GitHub repository** you control, containing:
  - A **golden branch** — clean baseline config
  - A **main branch** (or any other) — same config with deliberate drift
  - At least one recognized config file (`application.yml`, `application.properties`,
    `values.yaml`, `application.yaml`, etc.)

> **Note on the PAT:** the token needs **write** access. The Config Collector
> pushes auto-generated snapshot branches (`drift-prod-*`, `golden_*`) back to
> your remote during each analysis run. Read-only tokens will fail.

---

## Quickstart (Docker Compose)

### 1. Clone this repo

```bash
git clone <this-repo-url>
cd <this-repo>/gcpv1
```

### 2. Create your `.env`

```bash
cp .env.example .env
```

Open `.env` and fill in **four values minimum**:

```bash
ANTHROPIC_API_KEY=sk-ant-api03-...
GITHUB_TOKEN=github_pat_...
DEMO_REPO_URL=https://github.com/<your-user>/<your-repo>.git
DEMO_MAIN_BRANCH=<branch-with-drift>      # e.g. scenario/block
DEMO_GOLDEN_BRANCH=<clean-baseline>        # e.g. main
```

Everything else in `.env.example` has sensible defaults.

### 3. Build and start

```bash
docker compose up --build
```

First build takes ~3 minutes (installs Python deps). Subsequent starts are
seconds. You'll see:

```
🔧 Golden Config AI — container entrypoint
🌱 Seeding database from env vars...
✅ Added service: demo_service
✅ Registered golden branch '<golden>' for demo_service/prod
🚀 Starting Golden Config AI server on port 3000...
INFO:     Uvicorn running on http://0.0.0.0:3000
```

### 4. Open the UI

[http://localhost:3000](http://localhost:3000)

You'll see your service listed. Click into it.

### 5. Run the analysis

Click **"Run Analysis"** (or "Analyze") on the `prod` environment.

The run takes ~60–90 seconds. You'll see all 5 agents complete in the
terminal logs:

```
Step 1/5: Running Config Collector Agent    ✅
Step 2/5: Running Drift Detector Agent      ✅
Step 3/5: Running Guardrails & Policy Agent ✅
Step 4/5: Running Triaging-Routing Agent    ✅
Step 5/5: Running Certification Engine      ✅
```

The UI will render the verdict, severity breakdown, and findings.

### 6. Shut down

```bash
docker compose down
```

SQLite state is persisted in the named volume `gca-db`, so runs and history
survive restarts. To wipe state completely:

```bash
docker compose down -v
```

---

## ⚠️ Important warnings

### DO NOT click the "Certify" / "Set Golden" button in the UI

This button snapshots whatever is in `DEMO_MAIN_BRANCH` (the drifted branch)
and saves **that** as the new golden baseline — destroying your clean baseline
and making subsequent runs detect zero drift. The button exists for a
different workflow and is dangerous in the demo context.

If you accidentally click it, restore the golden with:

```bash
docker compose exec golden-config-ai python scripts/bootstrap_demo.py
```

### The analysis creates branches in your target repo

Every analysis run pushes a new `drift-prod-<timestamp>` branch to your
remote (this is how the pipeline snapshots state for reproducibility). These
branches accumulate over time. To clean them up:

```bash
cd <your-target-repo>
git fetch --prune
git branch -r | grep -E 'origin/(drift_|golden_)' | sed 's|origin/||' | \
    xargs -I {} git push origin --delete {}
```

### Never commit your `.env`

`.env` contains your Anthropic key and GitHub PAT. The `.gitignore` in this
repo already excludes it, but double-check before pushing anywhere.

---

## Running against a different repository

To point the demo at a new repo, edit **only** the `DEMO_*` variables in `.env`:

```bash
DEMO_REPO_URL=https://github.com/myorg/otherservice.git
DEMO_MAIN_BRANCH=feature/broken-config
DEMO_GOLDEN_BRANCH=production
DEMO_SERVICE_ID=otherservice
DEMO_SERVICE_NAME=Other Service
```

Then either restart the container:

```bash
docker compose restart
```

Or (if the service already exists in the DB) re-run the bootstrap:

```bash
docker compose exec golden-config-ai python scripts/bootstrap_demo.py
```

Existing services are preserved — the new one is added alongside them and
becomes visible in the UI after the next server restart.

### Multiple services at once

The DB supports multiple services simultaneously, but the bootstrap script
only seeds one per run. To add more, either:

1. Change `DEMO_*` values and re-run `bootstrap_demo.py` multiple times, or
2. Use the REST API:

```bash
curl -X POST http://localhost:3000/api/services \
  -H "Content-Type: application/json" \
  -d '{
    "service_id": "another_service",
    "service_name": "Another Service",
    "repo_url": "https://github.com/myorg/another.git",
    "main_branch": "main",
    "environments": ["prod"]
  }'
```

---

## How it works under the hood

### Inputs flow

```
.env
  ├─ ANTHROPIC_API_KEY  ─────────────►  Claude API (Sonnet + Haiku)
  ├─ GITHUB_TOKEN       ─────────────►  GitPython clone/push
  └─ DEMO_*             ─┐
                         ▼
               scripts/bootstrap_demo.py
                         │
                         ▼
               SQLite DB (services + golden_branches tables)
                         │
                         ▼
                   main.py loads
                         │
                         ▼
              UI "Run Analysis" → /api/inference
                         │
                         ▼
           Supervisor Agent orchestrates 5 workers
                         │
                         ▼
              Verdict rendered in UI
```

### What's in the container

- **Base:** `python:3.11-slim`
- **System packages:** `git`, `ca-certificates`, `curl`
- **Code:** everything under `gcpv1/` (mounted at `/app`)
- **Persistent state:** `/app/config_data` → Docker named volume `gca-db`
- **Port:** 3000 (HTTP)

### Key environment variables

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | ✅ | — | Claude API credential |
| `GITHUB_TOKEN` | ✅ | — | GitHub PAT with `repo` scope |
| `DEMO_REPO_URL` | ✅ | — | Target repo URL (https://.../*.git) |
| `DEMO_MAIN_BRANCH` | ✅ | — | Branch the pipeline snapshots |
| `DEMO_GOLDEN_BRANCH` | ✅ | — | Clean baseline to diff against |
| `DEMO_SERVICE_ID` | ❌ | `demo_service` | DB key for the service |
| `DEMO_SERVICE_NAME` | ❌ | `Demo Service` | Display name in UI |
| `DEMO_ENVIRONMENT` | ❌ | `prod` | Environment label |
| `ANTHROPIC_MODEL_ID` | ❌ | `claude-sonnet-4-5` | Supervisor model |
| `ANTHROPIC_WORKER_MODEL_ID` | ❌ | `claude-haiku-4-5` | Worker model |
| `DISABLE_VSAT_SYNC` | ❌ | `true` | **Keep `true` for demos** |
| `PORT` | ❌ | `3000` | Server port |

---

## Troubleshooting

### "Missing required environment variables"
The entrypoint script can't find one of `ANTHROPIC_API_KEY`, `DEMO_REPO_URL`,
`DEMO_MAIN_BRANCH`, or `DEMO_GOLDEN_BRANCH`. Check `.env` exists and has no
typos on those keys.

### Analysis shows zero drift
Three possible causes:
1. **Golden was overwritten** by the Certify button. Re-run
   `bootstrap_demo.py` inside the container (see warning above).
2. **`DEMO_GOLDEN_BRANCH` and `DEMO_MAIN_BRANCH` point at the same content**
   (same branch or identical commits). Make sure they actually differ.
3. **No recognized config files in the repo.** The pipeline only inspects
   files matching `application*.yml`, `application*.properties`,
   `values*.yaml`, etc. If your repo has none, nothing gets diffed.

### `401 Unauthorized` from GitHub
The `GITHUB_TOKEN` is wrong, expired, or missing `repo` scope. Regenerate it
on GitHub, update `.env`, and restart with `docker compose restart`.

### Port 3000 already in use
Change `PORT` in `.env` *and* the `ports:` mapping in `docker-compose.yml`:

```yaml
ports:
  - "8080:3000"   # host:container
```

Then open `http://localhost:8080` instead.

### Container won't start — "permission denied: /app/entrypoint.sh"
Rebuild with no cache:

```bash
docker compose build --no-cache
docker compose up
```

### `Unexpected token 'I', "Internal S"...` in the browser
A backend endpoint returned HTML instead of JSON — check the container logs
(`docker compose logs -f`) for the actual Python stack trace.

---

## Running locally without Docker (developer mode)

If you want to run the server directly on your machine instead of in a
container:

```bash
cd gcpv1
python -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # then fill in values
python scripts/bootstrap_demo.py  # seed the DB
python main.py                    # start the server
```

Same UI at [http://localhost:3000](http://localhost:3000).

---

## Credits & licenses

Built on:
- [Strands Agents](https://pypi.org/project/strands-agents/) — multi-agent orchestration
- [FastAPI](https://fastapi.tiangolo.com/) — API server
- [Anthropic Claude](https://www.anthropic.com/) — LLM backend
- [GitPython](https://gitpython.readthedocs.io/) — Git operations
