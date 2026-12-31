# Reverie

A personal journal intelligence application that turns Day One exports into searchable entries, semantic representations, sentiment, concepts and evidence-grounded AI insights.

**Live application:** [Reverie](https://drnftyquomw3s.cloudfront.net/) (API key required)

## Architecture

```mermaid
flowchart TD
    Browser -->|HTTPS| CF[CloudFront]
    CF -->|Signed HTTPS| S3[Private S3 / React build]
    CF -->|HTTPS /api/*| Proxy[Caddy on EC2]
    Proxy -->|Loopback| API[FastAPI]
    API --> DB[(PostgreSQL and pgvector)]
    API --> Cohere[Cohere embeddings]
    API --> Groq[Groq language models]
    Import[Day One ingestion] --> DB
    Import --> Cohere
    Import --> Groq
```

The browser uses same-origin API requests. CloudFront serves static assets from a private S3 bucket and forwards API traffic over TLS to Caddy. FastAPI and PostgreSQL listen locally on the EC2 host. CloudFront caches static content and disables caching for API responses.

## Features

- Paginated journal browsing and keyword matching with PostgreSQL ILIKE.
- Semantic search using Cohere 1,024-dimensional embeddings and pgvector cosine distance.
- Local sentiment scoring with VADER.
- Concept extraction, frequency, co-occurrence and sentiment analytics.
- Retrieval-augmented Insights that combine retrieved entries, statistics and generated answers with source references.
- API-key unlock and lock controls with sensitive UI state cleared on lock.

## Stack

Python, FastAPI, PostgreSQL 16, pgvector, VADER, Cohere, Groq, React, Vite, Tailwind CSS, Docker, Linux systemd, Caddy, Amazon EC2, S3 and CloudFront.

## Local development

Use an isolated development database and synthetic entries. Requirements are Python, Node.js, Docker Compose and provider credentials for AI operations.

From the repository root in PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose up -d
python -m database.migrate
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Create a local .env before running these commands. Set a nonempty, random API_KEY and the database configuration. Never commit actual credentials or journal export files.

| Variable | Purpose |
| --- | --- |
| DB_NAME, DB_USER, DB_PASSWORD | PostgreSQL connection |
| API_KEY | Application access |
| COHERE_API_KEY | Embedding requests |
| GROQ_API_KEY | Concept extraction and Insights |
| GROQ_MODEL | Optional Insights model override |
| GROQ_CONCEPTS_MODEL | Optional concept extraction model override |

In a separate terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Vite proxies /api to the local FastAPI service.

## Data ingestion

Place an authorized Day One JSON export named Reverie.json in the repository root and run these modules in order from the activated virtual environment.

```powershell
python -m ingestion.entries_ingest
python -m ingestion.sentiment_ingest
python -m ingestion.concepts_ingest
python -m ingestion.embeddings_ingest
```

The importer deduplicates by Day One identifier. Each entry has at most one feature row, enforced by a unique index. Feature ingestion selects missing values and supports sequential reruns. VADER runs locally. Cohere receives text for embedding; Groq receives text for concept extraction and retrieved excerpts for Insights. Review provider privacy and retention settings before processing private data.

## API

All application endpoints require X-API-Key except /api/ping.

| Method | Path | Input |
| --- | --- | --- |
| GET | /api/ping | None |
| GET | /api/session | None |
| GET | /api/entries | limit, offset, start_date, end_date |
| POST | /api/search | JSON word |
| POST | /api/semantic_search | JSON word |
| POST | /api/insights | JSON q, optional k |
| POST | /api/analytics/sentiment | JSON word |
| GET | /api/analytics/concept/frequency | None |
| POST | /api/analytics/concept/cooccurence | JSON word |

Legacy GET search, Insights and filtered analytics routes remain supported for compatibility. Prefer POST for sensitive free-text inputs. Pagination is bounded; expensive requests are rate limited.

## Verification

```powershell
python -m compileall -q app ingestion database
Get-Content tests/api_smoke.py -Raw | venv/Scripts/python.exe -B -
Push-Location frontend
npm run build
Pop-Location
python -B tests/browser_smoke.py
```

The API and browser smoke tests use synthetic responses. The ingestion integration test requires a fresh disposable pgvector database named reverie_test on a loopback port specified by REVERIE_TEST_PORT, using the synthetic credentials in tests/ingestion_smoke.py. Run it from the repo root with the script piped into the venv interpreter. It checks two full runs, data uniqueness and one request per mocked provider.

## Deployment and operations

The current deployment uses HTTPS on both internet connections, a CloudFront-specific origin header, restricted EC2 ingress, private S3, no-store API responses, and encrypted daily PostgreSQL backups. A separate restore drill verified aggregate counts. See [deployment notes](docs/DEPLOYMENT.md) for the release process.

## Limitations and roadmap

Reverie targets a single owner. The API rate limit is process-local and shared. GET compatibility routes can still put sensitive values in URLs. AI answers require human interpretation, and concept coverage can be incomplete. Automated off-host backup replication, expanded analytics tests and reproducible dependency pinning remain future work.
