# Heron Email Triage — Project Walkthrough

## 1. Understanding the Brief

Heron Joinery receives customer enquiries in many forms: typed emails, informal messages, photographs, scanned documents, handwritten notes, spreadsheets and technical drawings. The task was to build a proof-of-concept pipeline that:

- Ingests emails and attachments
- Extracts structured data (customer, project, dimensions, defects, etc.)
- Standardises the output into a consistent schema
- Routes to the correct department and staff member
- Flags uncertainty and cases requiring human review

**Assessment criteria:** Understanding & extraction (20%), Standardisation (20%), Triage & reasoning (20%), Difficult inputs (15%), Engineering (15%), Communication (10%).

**Deliverables:** Working prototype, results for all 4 examples, 1-2 page technical explanation, 20-minute demo.

---

## 2. Analysing the Example Emails

Four example emails were provided, each with different challenges:

| Email | Content | Challenge |
|-------|---------|-----------|
| **Heron_1** | Sash window remedial enquiry, 21 Alpha Road | Scanned PDF — no extractable text, image-only |
| **Heron_2** | Top sash not staying up, WA260492, 212 Mont Cour | Typed email with references, straightforward |
| **Heron_3** | Internal email from Shane McLaughlin to Emma, forwarding 3 WhatsApp photos of defects | Photos only, no written defect description, internal forwarding |
| **Heron_4** | Quotation request for 21 doorsets at Murray Cottages, Edinburgh | Handwritten schedule, ~50 door photos, informal terminology ("dorsets", "cill", "astrigals") |

---

## 3. Architecture Decision

**Chose:** Python + OpenAI GPT-4o (multimodal LLM)

**Why GPT-4o and not a rules-based system:**
- A rules-based system would need a separate OCR engine, regex patterns for every reference format, terminology lookup tables, image classifiers, and extensive post-processing. Every new email type would need new rules.
- GPT-4o handles text, images, handwriting, and informal language natively in a single call. The conventional code handles what it's good at: PDF parsing, schema validation, and routing logic.

**Why two LLM calls (extract + triage) instead of one:**
- Separation of concerns. The extraction prompt focuses on understanding the email content. The triage prompt focuses on routing decisions. This makes each prompt simpler and independently tunable.

---

## 4. Technology Stack

| Component | Technology | Purpose |
|-----------|-----------|---------|
| Backend | Python + FastAPI | REST API, pipeline orchestration |
| Frontend | Next.js 16 + TypeScript + Tailwind CSS 4 | Web dashboard for demo |
| AI Extraction | OpenAI GPT-4o | Multimodal text + image understanding |
| Speech | OpenAI Whisper | Voicemail/audio transcription |
| Schema | Pydantic v2 | Structured output validation |
| PDF Parsing | PyMuPDF (fitz) | Text extraction, page rendering |
| Database | Neon PostgreSQL | Persistent audit trail |
| Vector DB | Qdrant | Semantic email similarity search |
| Hosting | Vercel (frontend) + Railway (backend) | Live deployment |

---

## 5. Building the Pipeline

### Step 5.1 — Schema Definition (`src/pipeline/standardise.py`)

Defined the output structure first so all modules target the same shape:

- **`EmailTriage`** — top-level model containing all extracted fields
- **`RequestType`** — enum with 30 domain-specific types (e.g., `new_quotation`, `defect_report`, `technical_query`, `warranty_claim`, `order_confirmation`)
- **`Department`** — 4 departments from the brief + `MANUAL_TRIAGE` fallback
- **`ExtractedItem`** — value + source + confidence score
- **`Requirement`** — description, dimensions, quantity, material, finish, opening direction
- **`Uncertainty`** — field, issue, suggested value, confidence, human verification flag
- **`TriageResult`** — primary route, secondary route, reason, confidence, human review
- **`StaffRouting`** — recommended staff, role, team, reason, confidence

Every extracted field carries:
- A **confidence score** (0.0–1.0)
- A **source attribution** (email_body, photograph, handwritten_note, schedule, voicemail)

### Step 5.2 — Multi-Format Ingestion (`src/pipeline/ingest.py`)

The system detects file type and routes to the appropriate handler:

- **PDFs with text:** PyMuPDF extracts text directly
- **Scanned PDFs (no text):** Renders each page as a full-page image at 150 DPI and sends to GPT-4o vision
- **Images (JPG/PNG):** Loaded directly for GPT-4o vision
- **Audio (MP3/WAV/M4A):** Sent to OpenAI Whisper for transcription, then processed as text
- **Text (.txt/.eml/.html):** Read directly

**Attachment discovery:** Automatically finds related files using naming conventions (`Heron_X_attachment_*.pdf`, `Heron_X_attachments/` directory).

**Attachment ordering:** Sorted by file size (smallest first). This was critical for Heron_4 — the 15-image cap was being filled by door photos (large PDFs) before reaching the handwritten schedule (small PDF). Sorting by size ensures schedules and notes are processed before bulk photos.

**Constants:** `MAX_IMAGES_PER_PDF = 10`, `MAX_TOTAL_IMAGES = 15`, `PAGE_RENDER_DPI = 150`

### Step 5.3 — LLM Extraction (`src/pipeline/extract.py`)

First GPT-4o call — reads and understands the email:

- Sends email text + images together as multimodal content
- System prompt frames this as an "authorised business workflow" — this prevents GPT-4o's content filters from refusing to process what looks like personal correspondence
- Prompt includes joinery terminology guide: "dorsets" = doorsets, "cill" = sill, "astrigals" = astragals, "plant ons" = applied mouldings, "doorblanks" = unglazed door blanks
- Uses `response_format: json_object` to enforce JSON output
- Response is validated against the Pydantic schema

**Fallback:** If GPT-4o refuses the multimodal request (content filter), retries with text-only input.

### Step 5.4 — Triage & Routing (`src/pipeline/triage.py`)

Second GPT-4o call — routes the enquiry:

- Receives the structured extraction from step 5.3
- Also receives department descriptions and the full staff directory
- Routes by **intent**, not keywords — "the sash won't stay up" goes to Remedials even without the word "defect"

**Human review is flagged when:**
- Critical information is missing (dimensions, quantities, specifications)
- Input includes handwriting or photos where confidence is uncertain
- Defects are reported only via photos with no written description
- The request could go to multiple departments with similar confidence
- Customer appears frustrated or mentions a complaint

**Staff directory** is loaded from `config/staff_directory.json`. Changing the file changes routing — no code changes needed.

### Step 5.5 — Storage

- **Neon PostgreSQL:** Every processed result is saved with full JSON data, creating an audit trail. Tables: `email_records`, `staff_members`.
- **Qdrant Vector DB:** Each email's summary is embedded using `text-embedding-3-small` (1536 dimensions) and stored for semantic similarity search. Query "sash window repair" returns the most similar past enquiries.

---

## 6. Building Entry Points

### Step 6.1 — CLI (`src/cli.py`)

- `python cli.py --input <path>` — process any supported file
- `python cli.py --all` — process all 4 example emails
- `python cli.py --init-db` — initialise database tables and vector collection
- Results saved as JSON to `output/`

### Step 6.2 — REST API (`src/api.py`)

FastAPI with CORS enabled:

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| POST | `/process` | Upload and process any file |
| POST | `/process-example/{name}` | Process a bundled example |
| GET | `/results` | List all results from Neon |
| GET | `/results/{email_id}` | Get a single result |
| GET | `/similar?query=` | Semantic search via Qdrant |
| GET | `/staff` | List staff directory |
| GET | `/examples` | List available examples |

Graceful fallbacks if Neon or Qdrant are unavailable — the pipeline still works, just without persistence.

### Step 6.3 — Web Dashboard (`frontend/app/page.tsx`)

Next.js + TypeScript + Tailwind CSS:

- Example email buttons (click to process)
- Multi-format file upload (drag and drop PDF, images, audio, text)
- Results display with triage routing cards, confidence badges, requirements list, uncertainties panel
- Raw JSON view for debugging

---

## 7. Challenges and Solutions

### 7.1 — Scanned PDFs triggering GPT-4o content filter refusal

**Problem:** Heron_1 and Heron_3 are scanned PDFs with no extractable text. Initially, embedded image tiles were extracted and sent to GPT-4o, but the fragmented tiles looked like personal correspondence and triggered content filter refusals ("I'm sorry, I can't assist with that").

**Solution:** Render each PDF page as a single full-page image at 150 DPI instead of extracting embedded tiles. Also updated the system prompt to say "authorised business workflow". Added text-only fallback if vision is still refused.

### 7.2 — Heron_4 missing the handwritten schedule

**Problem:** Heron_4 has 4 attachment PDFs. The 15-image cap was filled by attachment_1 (door photos, large file) before reaching attachment_4 (handwritten schedule, small file). The schedule with dimensions was never processed.

**Solution:** Sort attachments by file size (smallest first). The handwritten schedule (3 pages) is now processed before the bulk door photos.

### 7.3 — Rate limiting on large emails

**Problem:** Heron_4 with 54 attachment pages exceeded GPT-4o's 30K tokens-per-minute limit.

**Solution:** Reduced DPI from 200 to 150, limited images per PDF to 10, total cap of 15 images per request.

### 7.4 — Weak human review flags

**Problem:** Heron_3 (photos only, no text) and Heron_4 (missing finish details) initially returned `human_review_required: false`.

**Solution:** Added explicit rules to the triage prompt for when to flag human review.

### 7.5 — Customer identification errors

**Problem:** Heron_3 extracted "Emma" as the customer, but Emma is actually Emma Johnston — an internal Heron staff member being addressed. The real customer is not identified by name. Similarly, Heron_2 initially extracted Joseph Rafferty (the exercise contact at Ulster University) as the customer.

**Status:** Known limitation. In production, a validation step would cross-reference extracted names against the staff directory to catch internal names being misidentified as customers.

### 7.6 — Qdrant null field crash

**Problem:** Heron_3 has `customer: null` (no customer identified). The Qdrant storage code called `.get()` on `None`, crashing with `AttributeError`.

**Solution:** Added null-safe handling: `customer = result_dict.get("customer") or {}` before accessing nested fields.

---

## 8. Project Structure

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
├── data/examples/              # Provided test emails + attachments
├── input/                      # Drop zone (pdf/images/audio/text)
├── output/                     # Pipeline results (JSON)
└── docs/                       # Technical docs + explainer
```

---

## 9. Deployment

| Service | Platform | URL |
|---------|----------|-----|
| Frontend | Vercel | https://heron-email-triage.vercel.app |
| Backend API | Railway | https://heron-email-triage-production.up.railway.app |
| Database | Neon PostgreSQL | Cloud-hosted (eu-west-2) |
| Vector DB | Qdrant Cloud | Cloud-hosted |
| Source Code | GitHub (private) | rooparaj96327/heron-email-triage |

---

## 10. Results

| Email | Request Type | Route | Staff | Human Review | Reason |
|-------|-------------|-------|-------|-------------|--------|
| Heron_1 | defect_report | Remedials / Customer Service | Emma Johnston | Yes | Missing specific details about the sash issue |
| Heron_2 | defect_report | Remedials / Customer Service | Emma Johnston | Yes | Missing tenant details for engineer visit |
| Heron_3 | defect_report | Remedials / Customer Service | Emma Johnston | Yes | Photos only, no written description, no site address |
| Heron_4 | new_quotation | Estimating / Commercial | Mark Crilly | Yes | Missing finish details, handwritten dimensions need verification |

---

## 11. Limitations

- **API latency:** 10-30 seconds per email (2 GPT-4o calls)
- **Cost:** ~£0.03-0.10 per email depending on image count
- **Hallucination risk:** Mitigated by confidence scoring and uncertainty flagging, not eliminated
- **Small evaluation set:** 4 emails demonstrate the concept but don't prove production accuracy
- **Customer identification:** System can confuse email recipients/internal staff with customers
- **Attachment coverage:** PDF and images only — no Word documents, spreadsheets, or technical drawings yet

---

## 12. Next Steps

1. **Email server integration** — IMAP polling or webhook for automatic processing
2. **Feedback loop** — staff corrections improve future extraction and routing
3. **Batch processing** — queue-based processing for high-volume periods
4. **Cost optimisation** — GPT-4o-mini for simple text emails, GPT-4o for images/handwriting
5. **Larger evaluation set** — more email types to validate the 30 request type categories
6. **Staff directory validation** — cross-reference extracted names against staff list to prevent misidentification
