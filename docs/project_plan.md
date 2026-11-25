# Project Plan — Heron Email Triage Pipeline

## Context

Heron Joinery receives customer enquiries in varied formats — typed emails, photos, handwritten notes, scanned documents. This project builds a proof-of-concept AI pipeline that ingests these inputs, extracts structured requirements, and routes them to the right department and staff member. It's a technical exercise for a job interview with a 20-minute demo.

**Current state:** Scaffolding is complete (repo, folder structure, config, example data). No pipeline code exists yet.

**Goal:** A working prototype that processes all 4 example emails and produces structured, triaged output — demonstrable via both CLI and Streamlit web app.

---

## Phase 1: Core Pipeline (estimated ~2 hours)

### Step 1 — Pydantic Schema (`pipeline/standardise.py`)
Define the output data model first so all other modules target the same structure:
- `EmailTriage` — top-level model with fields: customer, project, request_type, summary, requirements, deadline, missing_info, uncertainties, triage, source_attribution
- `TriageResult` — primary_route, secondary_route, reason, confidence, human_review_required
- `StaffRouting` — recommended_staff, reason, confidence
- `ExtractedItem` — value, source (email_body / attachment / photo / handwritten_note), confidence
- `Requirement` — description, dimensions, quantity, material, finish, confidence

### Step 2 — PDF & Image Ingestion (`pipeline/ingest.py`)
Parse input files and prepare content for the LLM:
- Use **PyMuPDF (fitz)** to extract text from PDF pages
- Extract embedded images from PDFs (door photos, handwritten notes)
- Load standalone image files (WhatsApp JPGs)
- Convert images to base64 for the OpenAI API's vision capability
- Return a structured `IngestedEmail` object: text content, list of images with labels, metadata (from, to, date, subject)
- Handle the folder convention: `Heron_X.pdf` is the email, `Heron_X_attachment_*.pdf` and `Heron_X_attachments/` are its attachments

### Step 3 — LLM Extraction (`pipeline/extract.py`)
Send ingested content to GPT-4o for understanding:
- Use **OpenAI GPT-4o** (strong multimodal, cost-effective for a PoC)
- Build a structured prompt that sends email text + images together
- Prompt instructs GPT-4o to:
  - Extract all fields from the schema
  - Assign confidence scores (0.0–1.0) to each extracted item
  - Tag the source of each item (email body, photo, handwritten note, etc.)
  - Flag missing information and uncertainties explicitly
  - Handle informal terminology, abbreviations, spelling mistakes
  - NOT invent information — say "unknown" with low confidence instead
- Parse the LLM response into the Pydantic schema using structured output (JSON mode)

### Step 4 — Triage & Routing (`pipeline/triage.py`)
Route the extracted enquiry to the right team and person:
- Load staff directory from `config/staff_directory.json`
- Use a second, focused LLM call with:
  - The extracted/standardised data
  - The 4 department descriptions from the brief
  - The staff directory
- LLM determines: primary route, secondary route, reasoning, confidence
- LLM also picks the best staff member based on specialisms
- Return `TriageResult` + `StaffRouting`

---

## Phase 2: Entry Points (estimated ~1 hour)

### Step 5 — CLI (`main.py`)
- Accept `--input <path>` for a single email or `--all` for all examples
- Run the full pipeline: ingest → extract → standardise → triage
- Print structured results to console (formatted JSON)
- Save results to `output/heron_X_result.json`
- Show a summary table at the end

### Step 6 — Streamlit Web App (`app.py`)
- File upload or select from example emails
- "Process" button runs the pipeline
- Display results in organised sections:
  - Customer & project info
  - Extracted requirements (with confidence badges)
  - Uncertainties and missing info (highlighted)
  - Triage routing (department + staff, with reasoning)
  - Source attribution (where each item came from)
- Sidebar with staff directory viewer

---

## Phase 3: Results & Documentation (estimated ~1 hour)

### Step 7 — Process All Examples
- Run `python main.py --all` to generate output for all 4 emails
- Review and validate results manually
- Save JSON outputs to `output/`

### Step 8 — Technical Explanation (`docs/technical_explanation.md`)
1-2 pages covering:
- Architecture overview (pipeline diagram)
- AI vs conventional software (why LLM, what rules-based code handles)
- Attachment processing (PDF parsing, image extraction, multimodal vision)
- Routing logic (intent-based, not keyword-based)
- Limitations (API cost, latency, hallucination risk, no OCR fallback)
- Next steps (batch processing, email integration, feedback loop, fine-tuning)

### Step 9 — Final Cleanup
- Update WORKLOG.md with all completed steps
- Update README.md with actual usage examples
- Commit and push to GitHub

---

## Files to Create/Modify

| File | Action | Purpose |
|------|--------|---------|
| `pipeline/standardise.py` | Create | Pydantic schema definitions |
| `pipeline/ingest.py` | Create | PDF/image parsing and preparation |
| `pipeline/extract.py` | Create | LLM-based extraction |
| `pipeline/triage.py` | Create | Department and staff routing |
| `main.py` | Create | CLI entry point |
| `app.py` | Create | Streamlit web app |
| `output/heron_*_result.json` | Create | Pipeline results for each email |
| `docs/technical_explanation.md` | Create | Architecture writeup |
| `WORKLOG.md` | Update | Log progress |
| `README.md` | Update | Final usage instructions |

## Existing Files to Reuse
- `config/staff_directory.json` — already has 5 staff members defined
- `Example_Emails/` — all 4 emails + attachments ready
- `requirements.txt` — dependencies listed (needs update: openai instead of anthropic)

---

## Verification

1. **Unit check:** Run `python main.py --input "Example_Emails/Heron_1.pdf"` — should produce valid JSON output with customer, summary, triage
2. **All examples:** Run `python main.py --all` — should produce 4 result files in `output/`
3. **Web app:** Run `streamlit run app.py` — should display upload interface, process an email, show structured results
4. **Edge cases:** Heron_4 (complex, multi-attachment, handwriting) should extract the door schedule with appropriate confidence flags
5. **Staff routing:** Changing `config/staff_directory.json` should change routing without code changes

---

## Prerequisites

- Python 3.10+ installed
- OpenAI API key (set in `.env` as `OPENAI_API_KEY`)
- Install dependencies: `pip install -r requirements.txt`

---

## Build Order

```
standardise.py → ingest.py → extract.py → triage.py → main.py → app.py → results → docs
```

Schema first (so everything targets the same structure), then ingestion, then extraction, then routing, then the interfaces on top.
