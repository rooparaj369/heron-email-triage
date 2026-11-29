# Heron Email Triage

AI-assisted email triage and requirements extraction for Heron Joinery.

## Overview

This proof-of-concept pipeline ingests customer emails (including photos, scanned documents, handwritten notes, and voicemails), extracts structured requirements, and routes them to the appropriate department and staff member.

**Pipeline:** Ingest → Extract → Understand → Standardise → Triage

**Live Demo:** https://heron-email-triage.vercel.app
**API:** https://heron-email-triage-production.up.railway.app

## Architecture

- **Backend:** Python + FastAPI REST API (deployed on Railway)
- **Frontend:** Next.js + TypeScript + Tailwind CSS (deployed on Vercel)
- **AI:** OpenAI GPT-4o (multimodal extraction + triage reasoning)
- **Speech:** OpenAI Whisper (voicemail transcription)
- **Database:** Neon PostgreSQL (persistent storage, upsert-based)
- **Vector DB:** Qdrant (semantic email similarity search)
- **PDF Parsing:** PyMuPDF (fitz) for text and embedded image extraction
- **Schema:** Pydantic v2 (structured output validation)

## Setup

```bash
# Clone the repo
git clone https://github.com/rooparaj369/heron-email-triage.git
cd heron-email-triage

# Python backend
python -m venv venv
venv\Scripts\Activate.ps1    # Windows PowerShell
# source venv/bin/activate   # Linux/Mac
pip install -r requirements.txt

# Copy .env.example to .env and fill in your keys
cp .env.example .env

# Initialise database and vector collection
cd src
python cli.py --init-db

# Next.js frontend
cd ../frontend
npm install
```

## Usage

### Run the API server

```bash
cd src
uvicorn api:app --reload
```

The API runs at http://localhost:8000 — interactive docs at http://localhost:8000/docs.

### Run the frontend

```bash
cd frontend
npm run dev
```

The dashboard runs at http://localhost:3000.

### CLI

```bash
cd src

# Process a single file (PDF, image, audio, or text)
python cli.py --input "../data/examples/Heron_1.pdf"

# Process all 4 example emails
python cli.py --all
```

## Supported Input Formats

| Format | Extensions | Processing |
|--------|-----------|------------|
| PDF | `.pdf` | Text extraction + page render for scans |
| Image | `.jpg`, `.png`, `.gif`, `.webp`, `.bmp` | Direct GPT-4o vision |
| Audio | `.mp3`, `.wav`, `.m4a`, `.ogg` | Whisper transcription → text extraction |
| Text | `.txt`, `.eml`, `.html` | Raw text extraction (`.eml` reads text content, does not decode MIME attachments) |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/process` | Upload and process any supported file |
| POST | `/process-example/{name}` | Process a bundled example email |
| GET | `/results` | List all processed results |
| GET | `/results/{email_id}` | Get a single result |
| GET | `/similar?query=` | Semantic similarity search |
| GET | `/staff` | List staff directory |
| GET | `/examples` | List available example emails |

## Project Structure

```
├── src/                        # Python source code
│   ├── api.py                  # FastAPI REST backend
│   ├── cli.py                  # CLI entry point
│   └── pipeline/
│       ├── ingest.py           # Format detection + ingestion
│       ├── extract.py          # LLM extraction (GPT-4o)
│       ├── standardise.py      # Pydantic schema + validation
│       ├── triage.py           # Department routing + staff assignment
│       ├── database.py         # Neon PostgreSQL layer
│       └── vectors.py          # Qdrant vector similarity
├── frontend/                   # Next.js + TypeScript + Tailwind CSS
│   └── app/page.tsx            # Triage dashboard
├── config/
│   └── staff_directory.json    # Configurable staff routing
├── data/
│   └── examples/               # Provided test emails + attachments
├── input/                      # Drop zone for new files to process
│   ├── pdf/
│   ├── images/
│   ├── audio/
│   └── text/
├── output/                     # Pipeline results (JSON, tracked)
├── docs/
│   ├── exercise_brief.pdf      # Original exercise brief
│   ├── technical_explanation.md
│   ├── project_plan.md
│   └── explainer.html          # Visual pipeline explainer
├── .env.example
├── requirements.txt
├── README.md
└── WORKLOG.md
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | OpenAI API key (required) |
| `DATABASE_URL` | Neon PostgreSQL connection string |
| `QDRANT_URL` | Qdrant Cloud cluster URL |
| `QDRANT_API_KEY` | Qdrant API key |
| `NEXT_PUBLIC_API_URL` | Backend URL for frontend (default: http://localhost:8000) |

## Assessment Criteria

| Criterion | Weight |
|-----------|--------|
| Understanding and extraction | 20% |
| Standardisation and requirements understanding | 20% |
| Triage and business reasoning | 20% |
| Handling difficult or ambiguous inputs | 15% |
| Engineering and architecture | 15% |
| Communication and commercial awareness | 10% |