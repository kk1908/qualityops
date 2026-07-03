# QualityOps — MVP

Quality decision engine for generated video jobs.

---

## What It Does

QualityOps accepts a structured evaluation request for a generated video job,
runs three evaluators (metadata → rules → AI-assisted), scores five dimensions
(relevance, publishability, brand fit, edit burden, retry reason), applies a
deterministic threshold policy, returns one of five verdicts (approve / warn /
retry / escalate / reject) with reason codes and guidance, and stores everything
in PostgreSQL.

---

## Prerequisites

| Tool          | Version  | Notes                                  |
|---------------|----------|----------------------------------------|
| Python        | 3.11+    | `python --version`                     |
| Node.js       | 18+      | `node --version`                       |
| PostgreSQL    | 14+      | Local install **or** Docker            |
| Docker        | Optional | Easiest way to run PostgreSQL          |

---

## Option A — Run with Docker (Recommended)

This starts PostgreSQL + the backend together.

```bash
# 1. Clone / unzip the project
cd qualityops

# 2. Start the database + backend
docker compose up -d

# 3. Wait ~10 seconds for PostgreSQL to be healthy, then run migrations
docker exec qualityops_backend alembic upgrade head

# 4. Seed the database with 5 default policies
docker exec qualityops_backend python -m app.seed.run_seed

# 5. Install frontend dependencies
cd frontend
npm install

# 6. Start the React dev server (separate terminal)
npm run dev
```

Open your browser:
- **React UI:**   http://localhost:3000
- **API docs:**   http://localhost:8000/docs
- **Health:**     http://localhost:8000/health

---

## Option B — Run Locally Without Docker

### macOS / Linux

```bash
# ── Backend ────────────────────────────────────────────────────────────────

cd qualityops/backend

# 1. Create and activate virtualenv
python3 -m venv .venv
source .venv/bin/activate

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Start PostgreSQL (if not already running)
#    macOS Homebrew:
brew services start postgresql@15
#    Linux:
sudo systemctl start postgresql

# 4. Create the database and user
psql -U postgres -c "CREATE USER qualityops WITH PASSWORD 'qualityops_secret';"
psql -U postgres -c "CREATE DATABASE qualityops_db OWNER qualityops;"

# 5. Copy environment file
cp .env.example .env
# (DATABASE_URL is already set correctly for local postgres in .env)

# 6. Run Alembic migrations (creates the 5 tables)
alembic upgrade head

# 7. Seed default policies
python -m app.seed.run_seed

# 8. Start the FastAPI backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# ── Frontend (new terminal) ─────────────────────────────────────────────────

cd qualityops/frontend
npm install
npm run dev
```

### Windows (PowerShell)

```powershell
# ── Backend ────────────────────────────────────────────────────────────────

cd qualityops\backend

# 1. Create and activate virtualenv
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Start PostgreSQL
#    If using pgAdmin or Postgres installer, ensure the service is running.
#    Or use Docker just for the database:
docker run -d --name qualityops_db `
  -e POSTGRES_USER=qualityops `
  -e POSTGRES_PASSWORD=qualityops_secret `
  -e POSTGRES_DB=qualityops_db `
  -p 5432:5432 `
  postgres:15-alpine

# 4. Copy environment file
copy .env.example .env

# 5. Run Alembic migrations
alembic upgrade head

# 6. Seed default policies
python -m app.seed.run_seed

# 7. Start the FastAPI backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# ── Frontend (new PowerShell window) ───────────────────────────────────────

cd qualityops\frontend
npm install
npm run dev
```

---

## Optional: Enable AI-Assisted Evaluator (OpenAI)

The system works fully without an API key using a deterministic mock evaluator.
To enable real AI scoring:

```bash
# Edit backend/.env and add your key:
OPENAI_API_KEY=sk-...your-key-here...

# Restart the backend
```

When an API key is present, the AI evaluator calls `gpt-4o-mini` with a
structured JSON schema (OpenAI Structured Outputs) to score the output.

---

## API Endpoints

| Method | Path                                        | Description                        |
|--------|---------------------------------------------|------------------------------------|
| POST   | /api/qualityops/evaluations                 | Submit a job for evaluation        |
| GET    | /api/qualityops/evaluations                 | List evaluations (filterable)      |
| GET    | /api/qualityops/evaluations/{id}            | Get full evaluation detail         |
| POST   | /api/qualityops/evaluations/{id}/override   | Human reviewer override            |
| POST   | /api/qualityops/simulate                    | Run a seeded sample job            |
| GET    | /api/qualityops/sample-jobs                 | List available sample job IDs      |
| GET    | /api/qualityops/policies                    | List all quality policies          |
| PATCH  | /api/qualityops/policies/{id}               | Update a policy                    |
| GET    | /api/qualityops/stats                       | Verdict distribution stats         |
| GET    | /health                                     | Health check                       |
| GET    | /docs                                       | Swagger UI (auto-generated)        |

---

## Running the Test Suite

```bash
# macOS / Linux — requires curl (jq optional but pretty-prints JSON)
chmod +x test_api.sh
bash test_api.sh

# Windows — use Git Bash or WSL
bash test_api.sh
```

The test script runs 18 tests covering:
- Health check
- Sample job listing
- Simulations (good job, banned words, no assets, fintech escalation)
- Evaluation create, get, list, filter
- Input validation (missing fields, invalid use_case)
- Human override + duplicate override rejection
- Policy listing
- Stats
- 404 handling

---

## Quick API Test Commands (manual curl)

```bash
# Health
curl http://localhost:8000/health

# Run a simulation
curl -X POST http://localhost:8000/api/qualityops/simulate \
  -H "Content-Type: application/json" \
  -d '{"sample_job_id": "sample_01"}'

# Create an evaluation manually
curl -X POST http://localhost:8000/api/qualityops/evaluations \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "00000000-0000-0000-0000-000000000001",
    "use_case": "article_to_short_video",
    "provider": "openai",
    "model": "sora-2",
    "input_summary": "Strategic insight article for enterprise SaaS efficiency.",
    "output_asset_refs": ["asset://preview_01.mp4"],
    "target_platform": "linkedin",
    "brand_rules": {"tone": "professional", "avoid_words": ["clickbait"]},
    "simulation_mode": true
  }'

# Get evaluation result (replace {id} with the UUID returned above)
curl http://localhost:8000/api/qualityops/evaluations/{id}

# List evaluations filtered by verdict
curl "http://localhost:8000/api/qualityops/evaluations?verdict=warn"

# Override a verdict
curl -X POST http://localhost:8000/api/qualityops/evaluations/{id}/override \
  -H "Content-Type: application/json" \
  -d '{
    "override_verdict": "approve",
    "override_reason": "Reviewed manually — acceptable for this campaign.",
    "reviewer_id": "reviewer@incubrix.com"
  }'

# List policies
curl http://localhost:8000/api/qualityops/policies

# Verdict stats
curl http://localhost:8000/api/qualityops/stats
```

---

## Test Cases and Expected Outputs

| Sample Job  | Input Signal                            | Expected Verdict  | Expected Reason Codes                   |
|-------------|-----------------------------------------|-------------------|-----------------------------------------|
| sample_01   | Clean professional content, LinkedIn    | approve or warn   | (none or minor)                         |
| sample_02   | Contains "clickbait", "guaranteed"      | warn or escalate  | BRAND_TONE_MISMATCH                     |
| sample_03   | Clean product launch article            | approve or warn   | (none)                                  |
| sample_04   | No asset refs, no input summary         | retry             | NO_ASSET_REFS, INPUT_SUMMARY_MISSING    |
| sample_05   | Very long input (text density)          | warn              | TEXT_OVERLAY_DENSE, CTA_WEAK            |
| sample_07   | Contains "boring", "legacy" (startupboost brand) | warn    | BRAND_TONE_MISMATCH                     |
| sample_12   | Fintech brand + "YOLO", "moon"          | escalate          | BRAND_TONE_MISMATCH                     |
| sample_14   | Empty input summary                     | retry or warn     | INPUT_SUMMARY_MISSING_OR_SHORT          |
| sample_22   | Multi-variant with only 1 asset ref     | warn              | LOW_VARIANT_COUNT                       |
| sample_24   | Campaign with "clickbait", "guaranteed" | warn or retry     | BRAND_TONE_MISMATCH                     |

---

## End-to-End Verification Checklist

Run through these in order after starting the project:

- [ ] `curl http://localhost:8000/health` returns `{"status":"ok"}`
- [ ] `curl http://localhost:8000/api/qualityops/policies` returns 5 policies
- [ ] `POST /simulate` with `sample_01` returns `status: completed` and a verdict
- [ ] `GET /evaluations/{id}` returns scores for all 5 dimensions
- [ ] At least one simulation returns `verdict: warn` or `verdict: retry`
- [ ] `POST /evaluations/{id}/override` with a reason stores the override
- [ ] `GET /evaluations/{id}` after override shows `original_verdict` and `override_verdict`
- [ ] Second override attempt on same evaluation returns HTTP 400
- [ ] `POST /evaluations` with `output_asset_refs: []` returns HTTP 422
- [ ] React UI at http://localhost:3000 shows the evaluation queue
- [ ] Queue page shows verdict badges and reason codes
- [ ] Simulate page allows picking a sample job and running evaluation inline
- [ ] Detail page shows score bars, verdict, reason codes, and override form
- [ ] Swagger docs at http://localhost:8000/docs are accessible

---

## Common Errors and Fixes

### `connection refused` on startup
The backend can't reach PostgreSQL.
- Docker: run `docker compose ps` — check `qualityops_db` is healthy
- Local: check PostgreSQL is running: `pg_isready -U qualityops`
- Check `DATABASE_URL` in `backend/.env` matches your setup

### `relation "quality_policies" does not exist`
Migrations haven't run yet.
```bash
# Docker:
docker exec qualityops_backend alembic upgrade head
# Local:
cd backend && alembic upgrade head
```

### `alembic: command not found`
Your virtualenv is not activated.
```bash
source .venv/bin/activate   # macOS/Linux
.venv\Scripts\Activate.ps1  # Windows
```

### `ModuleNotFoundError: No module named 'app'`
Run Python commands from inside the `backend/` directory.
```bash
cd qualityops/backend
python -m app.seed.run_seed
```

### `CORS error` in browser console
The React dev server is not running on port 3000 or 5173.
- Check `frontend/vite.config.js` — the proxy target must match your backend port
- Check the `allow_origins` list in `backend/app/main.py`

### `npm: command not found`
Node.js is not installed. Download from https://nodejs.org (LTS version).

### All verdicts are `approve`
The seeder hasn't run — policies with proper thresholds aren't in the DB.
```bash
python -m app.seed.run_seed
```

### OpenAI evaluator errors
If you set `OPENAI_API_KEY` and get errors, check:
1. Key is valid and has credits
2. You have access to `gpt-4o-mini`
3. Remove the key to fall back to the deterministic mock evaluator

---

## What To Do Next After Setup

1. **Run the full test suite** (`bash test_api.sh`) and confirm all 18 tests pass
2. **Open the Swagger UI** at http://localhost:8000/docs and explore the schema
3. **Simulate all 25 sample jobs** from the UI or via curl to see the range of verdicts
4. **Override a verdict** on the detail page to verify the audit trail works
5. **Add your OpenAI key** to try the real AI-assisted evaluator path
6. **Edit a policy** via PATCH /policies/{id} and re-run the same simulation — the verdict will change
7. **Wire in a real job** by calling POST /evaluations with real asset refs and job metadata
