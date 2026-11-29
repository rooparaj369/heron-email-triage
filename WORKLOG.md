# Work Log — Heron Email Triage

## 2026-11-27

### Project Setup
- Read and analysed the technical exercise brief
- Reviewed all 4 example emails and their attachments:
  - **Heron_1**: Sash window remedial enquiry (21 Alpha Road)
  - **Heron_2**: Top sash not staying up (WA260492, 212 Mont Cour)
  - **Heron_3**: Remedial images via WhatsApp (3 photo attachments)
  - **Heron_4**: Quotation request for 21 doorsets at Murray Cottages, Edinburgh — includes handwritten schedule with dimensions/opening directions and ~50 photos of existing doors
- Identified key challenges: handwriting recognition, photo interpretation, informal terminology ("dorsets", "no cill", "astrigals"), multi-attachment emails
- Created illustrated visual explainer (`docs/explainer.html`) to communicate the pipeline concept simply

### Architecture Decision
- Chose Python + OpenAI GPT-4o (multimodal LLM) approach
- Rationale: multimodal LLM handles the hardest parts (handwriting, photos, informal language) while conventional code handles ingestion and schema enforcement
- Prioritised simplicity and explainability over complexity, as the brief suggests

### Repo & Structure
- Initialised git repo and pushed to GitHub (private): `rooparaj369/heron-email-triage`
- Set up initial folder structure and configurable staff directory (`config/staff_directory.json`)
- Added `requirements.txt`, `.gitignore`, `.env.example`, `README.md`

## 2026-11-27

### Core Pipeline Built
- [x] `src/pipeline/standardise.py` — Pydantic schema with enums, confidence scoring, source attribution
- [x] `src/pipeline/ingest.py` — PDF text + image extraction, attachment auto-discovery
- [x] `src/pipeline/extract.py` — GPT-4o multimodal extraction with joinery domain knowledge
- [x] `src/pipeline/triage.py` — Department routing + staff assignment via second LLM call
- [x] `src/cli.py` — CLI with `--input`, `--all`, `--init-db` flags

### Backend & Services
- [x] `src/pipeline/database.py` — Neon PostgreSQL layer (SQLAlchemy, email_records + staff_members tables)
- [x] `src/pipeline/vectors.py` — Qdrant vector similarity search (text-embedding-3-small, 1536 dims)
- [x] `src/api.py` — FastAPI REST API with CORS, 8 endpoints, graceful fallbacks
- [x] `.env` configured with OpenAI, Neon, and Qdrant credentials

### Frontend
- [x] Scaffolded Next.js 16 + TypeScript + Tailwind CSS 4 project in `frontend/`
- [x] Built triage dashboard (`frontend/app/page.tsx`) — example email selector, multi-format file upload, results display with confidence badges, triage routing cards, requirements list, uncertainties panel, raw JSON view
- [x] Frontend `.env.local` with `NEXT_PUBLIC_API_URL`
- [x] Verified clean production build

## 2026-11-27

### Scanned PDF Handling
- Discovered Heron_1 and Heron_3 are scanned images (0 extractable text)
- Added full-page rendering at 150 DPI for scanned PDFs — sends complete page images to GPT-4o instead of fragmented tiles that triggered content filter refusals
- Text-only fallback when GPT-4o refuses multimodal request

### Multi-Format Ingestion
- Extended ingestion to support 4 input formats: PDF, images, audio (Whisper transcription), text
- Created `input/` drop zone with subfolders: `pdf/`, `images/`, `audio/`, `text/`
- API and frontend updated to accept all formats

### Heron_4 Improvements
- Fixed attachment processing order: smaller attachments processed first so the handwritten door schedule (attachment_4, 3 pages) is reached before the 15-image cap
- Previously only attachment_1 (door photos) was processed, missing all dimensions

### Human Review Flags
- Added explicit rules to triage prompt: flag human review for missing dimensions, handwritten input, photo-only defects, and ambiguous routing
- Heron_3 now correctly flags: "based on images showing defects without written description"
- Heron_4 now correctly flags: "Missing critical information such as finish details"

### Project Restructure
- Moved Python source code to `src/` (api.py, cli.py, pipeline/)
- Moved example emails to `data/examples/`
- Moved exercise brief and explainer to `docs/`
- Removed stale files: Streamlit app, zip backups, default Next.js SVGs
- Updated all internal path references to use `PROJECT_ROOT`

### Documentation & Delivery
- [x] `docs/technical_explanation.md` — architecture, AI vs rules-based, confidence scoring, limitations
- [x] `docs/project_plan.md` — updated to reflect completed state
- [x] `README.md` — full-stack setup, API reference, project structure
- [x] `.env.example` — all 4 required environment variables
- [x] All 4 example email results generated and committed to `output/`
- [x] Pushed to GitHub

### Results Summary (initial run — superseded by latest results below)

| Email | Type | Route | Staff | Human Review |
|-------|------|-------|-------|-------------|
| Heron_1 | warranty_claim | Remedials / Customer Service | Emma Johnston | Yes |
| Heron_2 | defect_report | Remedials / Customer Service | Emma Johnston | Yes |
| Heron_3 | defect_report | Remedials / Customer Service | Emma Johnston | Yes |
| Heron_4 | new_quotation | Estimating / Commercial | Mark Crilly | Yes |

## 2026-11-27

### Schema Expansion
- Expanded `RequestType` enum from 7 generic types to 30 domain-specific types plus a `general_enquiry` fallback (31 total), covering the full range of joinery correspondence (quotations, remedials, technical queries, orders, complaints, internal/business support)
- Added `Department.MANUAL_TRIAGE` fallback for emails that don't fit the 4 main departments
- Updated extraction prompt to use expanded types — GPT-4o now returns specific types like `defect_report` and `new_quotation` instead of generic `remedial` and `quotation`

### Bug Fixes
- Fixed Qdrant storage failure on Heron_3: `customer` field was `None` (not a dict), causing `.get()` to crash. Added null-safe handling in `vectors.py`
- Fixed code inconsistency between `standardise.py` (updated schema) and `extract.py`/`triage.py` (old schema)

### Infrastructure
- Created dedicated Neon PostgreSQL project (`heron-email-triage`) — previously sharing database with another project
- Re-initialised Qdrant collection and reprocessed all 4 emails
- All results stored in both Neon (persistent storage) and Qdrant (semantic search)

### Deployment
- Deployed FastAPI backend to Railway: `https://heron-email-triage-production.up.railway.app`
- Deployed Next.js frontend to Vercel: `https://heron-email-triage.vercel.app`
- Frontend connects to Railway backend via `NEXT_PUBLIC_API_URL` environment variable
- Full stack now accessible via shareable link — no local setup required for demo

## 2026-11-27

### Extraction Quality Improvements
- Rewrote extraction prompt with critical rules: customer identification (excludes known Heron staff and exercise contacts), individual handwritten schedule extraction (not "Various"), reference number capture (multiple refs combined), general specifications extraction (thickness, mouldings, thresholds)
- Handwritten values now carry reduced confidence (0.5–0.7, never above 0.75) with verification notes
- Added code-level human review enforcement in `triage.py` — catches handwritten content, photo-only defects, high uncertainty count, and unmatched staff names
- Staff recommendations validated against directory (role/team pulled from config, unmatched names trigger review)
- Image cap truncation now recorded as uncertainty when images are dropped
- Text-only fallback records content loss as uncertainty
- Increased `max_tokens` from 4096 to 16384 for large schedule extractions
- Removed "audit trail" claims — storage is upsert-based (reprocessing overwrites)

### Latest Results (verified)

| Email | Type | Route | Staff | Human Review | Key Details |
|-------|------|-------|-------|-------------|-------------|
| Heron_1 | defect_report | Remedials / Customer Service | Emma Johnston | Yes | Customer: Nick, sash window repair |
| Heron_2 | defect_report | Remedials / Customer Service | Emma Johnston | Yes | Refs: WA260492 / 126671-168 ERC, customer correctly unidentified |
| Heron_3 | defect_report | Remedials / Customer Service | Emma Johnston | Yes | Customer: null (internal forward), 3 defects from photos |
| Heron_4 | new_quotation | Estimating / Commercial | Mark Crilly | Yes | 21 doors + 1 general spec, 44mm thickness, hardwood plant-ons |