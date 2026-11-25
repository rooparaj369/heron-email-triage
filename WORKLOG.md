# Work Log — Heron Email Triage

## 2026-08-20

### Project Setup
- Read and analysed the technical exercise brief
- Reviewed all 4 example emails and their attachments:
  - **Heron_1**: Sash window remedial enquiry (21 Alpha Road)
  - **Heron_2**: Top sash not staying up (WA260492, 212 Mont Cour)
  - **Heron_3**: Remedial images via WhatsApp (3 photo attachments)
  - **Heron_4**: Quotation request for 21 doorsets at Murray Cottages, Edinburgh — includes handwritten schedule with dimensions/opening directions and ~50 photos of existing doors
- Identified key challenges: handwriting recognition, photo interpretation, informal terminology ("dorsets", "no cill", "astrigals"), multi-attachment emails
- Created illustrated visual explainer (`heron_mail_sorter_explained.html`) to communicate the pipeline concept simply

### Architecture Decision
- Chose Python + OpenAI GPT-4o (multimodal LLM) approach
- Rationale: multimodal LLM handles the hardest parts (handwriting, photos, informal language) while conventional code handles ingestion and schema enforcement
- Prioritised simplicity and explainability over complexity, as the brief suggests

### Repo & Structure
- Initialised git repo and pushed to GitHub (private): `rooparaj96327/heron-email-triage`
- Set up folder structure: `pipeline/`, `config/`, `output/`, `docs/`, `Example_Emails/`
- Created configurable staff directory (`config/staff_directory.json`) with 5 sample staff members
- Added `requirements.txt`, `.gitignore`, `.env.example`, `README.md`

## 2026-08-21

### Core Pipeline Built
- [x] `pipeline/standardise.py` — Pydantic schema with enums, confidence scoring, source attribution
- [x] `pipeline/ingest.py` — PDF text + image extraction, attachment auto-discovery
- [x] `pipeline/extract.py` — GPT-4o multimodal extraction with joinery domain knowledge
- [x] `pipeline/triage.py` — Department routing + staff assignment via second LLM call
- [x] `main.py` — CLI with `--input`, `--all`, `--init-db` flags

### Backend & Services
- [x] `pipeline/database.py` — Neon PostgreSQL layer (SQLAlchemy, email_records + staff_members tables)
- [x] `pipeline/vectors.py` — Qdrant vector similarity search (text-embedding-3-small, 1536 dims)
- [x] `api.py` — FastAPI REST API with CORS, 8 endpoints, graceful fallbacks
- [x] `.env` configured with OpenAI, Neon, and Qdrant credentials

### Frontend
- [x] Scaffolded Next.js 16 + TypeScript + Tailwind CSS 4 project in `frontend/`
- [x] Built triage dashboard (`frontend/app/page.tsx`) — example email selector, PDF upload, results display with confidence badges, triage routing cards, requirements list, uncertainties panel, raw JSON view
- [x] Frontend `.env.local` with `NEXT_PUBLIC_API_URL`
- [x] Layout metadata updated for Heron branding
- [x] Verified clean production build

### Documentation
- [x] Updated README.md for full-stack architecture (FastAPI + Next.js + Neon + Qdrant)
- [x] Updated `.env.example` with all required variables

### Next Steps
- [ ] Run pipeline against all 4 example emails and save results to `output/`
- [ ] Write technical explanation (`docs/technical_explanation.md`)
- [ ] Test FastAPI + Next.js end-to-end
- [ ] Commit and push all changes to GitHub
- [ ] Prepare for 20-minute demo
