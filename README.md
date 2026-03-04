# Clara Answers Onboarding Pipeline

An automation pipeline that takes call transcripts (demo and onboarding), extracts structured business configuration using Google Gemini AI, and generates AI voice agent specifications — all orchestrated through n8n and stored as versioned JSON files.

---

## Architecture

```
┌──────────────┐     ┌──────────┐     ┌──────────────┐     ┌────────────────┐
│  Input Files │────▶│   n8n    │────▶│  Python      │────▶│  Gemini API    │
│  (transcripts)│    │ (Docker) │     │  Scripts     │     │ (gemini-1.5    │
│              │     │          │     │              │     │   -flash)      │
└──────────────┘     └──────────┘     └──────────────┘     └───────┬────────┘
                                                                    │
                                      ┌────────────────────────────┘
                                      ▼
                           ┌──────────────────────┐
                           │   Output JSON Files  │
                           │  (versioned per      │
                           │   account: v1 → v2)  │
                           └──────────────────────┘
```

---

## Prerequisites

| Requirement         | Details                                                   |
|---------------------|-----------------------------------------------------------|
| **Docker**          | Docker Desktop or Docker Engine                          |
| **Docker Compose**  | v2+ (included with Docker Desktop)                       |
| **Python**          | 3.11+                                                    |
| **Gemini API Key**  | Free at [aistudio.google.com](https://aistudio.google.com/app/apikey) |

---

## Setup Instructions

### 1. Clone / copy the repo

```bash
cd clara-pipeline
```

### 2. Environment variables

```bash
cp .env.example .env
# Edit .env and set your GEMINI_API_KEY
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Place transcript files

Put demo transcripts in `inputs/demo/` and onboarding transcripts in `inputs/onboarding/`.  
Files should be named `account_XXX_demo.txt` and `account_XXX_onboarding.txt`.

Sample files are included for accounts 001–005.

### 5. Start n8n

```bash
docker compose up -d --build
```

This builds a custom n8n image with Python 3 and the pipeline's dependencies installed, then starts the container.

### 6. Open n8n

Navigate to [http://localhost:5678](http://localhost:5678) in your browser.

### 7. Import the workflow

1. In n8n, go to **Workflows → Import from File**
2. Select `workflows/clara_pipeline.json`
3. Activate the workflow

---

## Running the Pipeline

### Option A — Batch run via CLI (recommended)

```bash
cd clara-pipeline
python scripts/batch_run.py
```

This processes all 10 input files end-to-end and prints a summary.

### Option B — Batch run via n8n webhook

```bash
curl -X POST http://localhost:5678/webhook/batch
```

### Option C — Process individual accounts via n8n

**Demo processing:**
```bash
curl -X POST http://localhost:5678/webhook/demo \
  -H "Content-Type: application/json" \
  -d '{"account_id": "account_001", "transcript_path": "/data/inputs/demo/account_001_demo.txt"}'
```

**Onboarding processing:**
```bash
curl -X POST http://localhost:5678/webhook/onboarding \
  -H "Content-Type: application/json" \
  -d '{"account_id": "account_001", "transcript_path": "/data/inputs/onboarding/account_001_onboarding.txt"}'
```

---

## Output Structure

After a full run, each account directory looks like:

```
outputs/accounts/account_001/
├── v1/
│   ├── account_memo.json    ← extracted from demo call
│   └── agent_spec.json      ← generated voice agent spec (v1)
└── v2/
    ├── account_memo.json    ← merged demo + onboarding
    ├── agent_spec.json      ← updated voice agent spec (v2)
    └── changelog.json       ← field-level diff: v1 → v2
```

### Key files

| File                | Description                                                   |
|---------------------|---------------------------------------------------------------|
| `account_memo.json` | Structured business config (hours, services, routing, etc.)  |
| `agent_spec.json`   | Retell-style agent spec with fully rendered system prompt     |
| `changelog.json`    | Every field that changed from v1 to v2 with before/after     |
| `tasks.json` (root) | Task tracker entries for all processed accounts              |

### Retell Agent Setup

See **[RETELL_SETUP.md](RETELL_SETUP.md)** for step-by-step instructions on creating a Retell account, importing the generated agent spec, and upgrading from v1 to v2.

---

## Limitations

- **No live Jobber/ServiceTitan integration** — outputs are local JSON only
- **On-call rotation is static** — emergency contacts don't auto-update weekly
- **Gemini free tier rate limits** — batch processing adds 1s delay between calls
- **No authentication** on n8n webhooks in this setup

---

## What I'd Improve With Production Access

- **Database storage** — Replace local JSON with PostgreSQL for querying and audit trails
- **Live CRM integration** — Push memos directly into Jobber / ServiceTitan / Housecall Pro
- **Retell API integration** — Auto-provision agents via Retell's API instead of JSON drafts
- **Webhook authentication** — Add API keys or OAuth to n8n webhook endpoints
- **CI/CD pipeline** — Automated testing, linting, and deployment on every push
