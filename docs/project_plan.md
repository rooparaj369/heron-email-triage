# Project Plan — Heron Email Triage Pipeline

## Context

Heron Joinery receives customer enquiries in varied formats — typed emails, photos, handwritten notes, scanned documents, and voicemails. This project builds a proof-of-concept AI pipeline that ingests these inputs, extracts structured requirements, and routes them to the appropriate department and staff member. It's a technical exercise with a 10-minute video demo.

**Current state:** Pipeline implementation complete. All 4 example emails processed with structured, triaged output via CLI, REST API, and web dashboard. Handwritten schedule extraction is prompt-driven and subject to LLM non-determinism — results carry verification flags.

**Architecture:** Python (FastAPI) backend + Next.js frontend + OpenAI GPT-4o + Neon PostgreSQL + Qdrant vector DB.

---

## Phase 1: Core Pipeline — COMPLETE

### Step 1 — Pydantic Schema (`src/pipeline/standardise.py`)
- `EmailTriage` — top-level model with confidence scoring and source attribution
- `TriageResult` — primary/secondary route, reasoning, human review flags
- `StaffRouting` — recommended staff, role, team, reasoning
- `ExtractedItem` — value, source, confidence
- `Requirement` — description, dimensions, quantity, material, finish, opening direction

### Step 2 — Multi-Format Ingestion (`src/pipeline/ingest.py`)
- PDF: text extraction via PyMuPDF + full-page renders for scanned documents
- Images: direct loading for GPT-4o vision (WhatsApp photos, handwritten notes)
- Audio: OpenAI Whisper transcription for voicemails
- Text: plain text and .eml raw text extraction (does not decode MIME attachments)
- Auto-discovers attachments via naming conventions
- Prioritises smaller attachments (schedules) over large photo PDFs

### Step 3 — LLM Extraction (`src/pipeline/extract.py`)
- OpenAI GPT-4o with multimodal content (text + images)
- Domain-aware prompt with joinery terminology
- Confidence scoring (0.0–1.0) on key extracted fields
- Source attribution (email_body, photograph, handwritten_note, etc.)
- Fallback to text-only if vision request is refused

### Step 4 — Triage & Routing (`src/pipeline/triage.py`)
- Intent-based department routing (not keyword matching)
- Staff assignment from configurable directory
- Human review flagging for missing info, handwritten input, ambiguous routing

---

## Phase 2: Entry Points — COMPLETE

### Step 5 — CLI (`src/cli.py`)
- `--input <path>` for any supported file format
- `--all` for all example emails
- `--init-db` to initialise database and vector collection
- Results saved to `output/` as JSON

### Step 6 — FastAPI REST API (`src/api.py`)
- POST `/process` — upload any supported file
- POST `/process-example/{name}` — process bundled examples
- GET `/results`, `/results/{id}`, `/similar?query=`, `/staff`, `/examples`
- CORS enabled, graceful fallbacks if DB/Qdrant unavailable

### Step 7 — Next.js Dashboard (`frontend/app/page.tsx`)
- Example email buttons + multi-format file upload
- Triage routing cards with confidence badges
- Requirements list with dimensions and source attribution
- Uncertainties panel with human review flags
- Raw JSON output for debugging

---

## Phase 3: Results & Documentation — IN PROGRESS

### Step 8 — Process All Examples
- All 4 example emails processed and results saved to `output/`
- Heron_4 (complex, multi-attachment, handwriting) extracts door schedule with verification flags

### Step 9 — Documentation
- `docs/technical_explanation.md` — architecture, AI vs rules-based, limitations (~1.5 pages)
- `docs/explainer.html` — visual pipeline explainer
- `README.md` — setup, usage, API reference, project structure
- `WORKLOG.md` — chronological progress log

### Step 10 — Video Demo
- ~10-minute walkthrough of the pipeline, dashboard, and results

---

## Project Structure

```
├── src/                        # Python source code
│   ├── api.py                  # FastAPI REST backend
│   ├── cli.py                  # CLI entry point
│   └── pipeline/
│       ├── ingest.py           # Multi-format ingestion
│       ├── extract.py          # GPT-4o extraction
│       ├── standardise.py      # Pydantic schema
│       ├── triage.py           # Department + staff routing
│       ├── database.py         # Neon PostgreSQL
│       └── vectors.py          # Qdrant vector similarity
├── frontend/                   # Next.js + TypeScript + Tailwind CSS
├── config/                     # Staff directory (JSON)
├── data/examples/              # Test emails + attachments
├── input/                      # Drop zone (pdf/images/audio/text)
├── output/                     # Pipeline results (JSON)
└── docs/                       # Technical docs + explainer
```

## Verification

1. `cd src && python cli.py --input "../data/examples/Heron_1.pdf"` — produces valid JSON with customer, summary, triage
2. `cd src && python cli.py --all` — produces 4 result files in `output/`
3. `cd src && uvicorn api:app --reload` + `cd frontend && npm run dev` — dashboard processes emails
4. Heron_4 extracts the handwritten door schedule with uncertainty flags
5. Changing `config/staff_directory.json` changes routing without code changes