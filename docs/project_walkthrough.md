# Heron Email Triage — Project Walkthrough

## 1. Understanding the Brief

Heron Joinery receives customer enquiries in many forms: typed emails, informal messages, photographs, scanned documents, handwritten notes, spreadsheets and technical drawings. The task was to build a proof-of-concept pipeline that:

- Ingests emails and attachments
- Extracts structured data (customer, project, dimensions, defects, etc.)
- Standardises the output into a consistent schema
- Routes to the correct department and staff member
- Flags uncertainty and cases requiring human review

**Assessment criteria:** Understanding & extraction (20%), Standardisation (20%), Triage & reasoning (20%), Difficult inputs (15%), Engineering (15%), Communication (10%).

**Deliverables:** Results for all 4 examples, 1-2 page technical explanation, 10-minute video demo.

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
| Frontend | Next.js 16 + TypeScript + Tailwind CSS 4 | Web dashboard for video demo |
| AI Extraction | OpenAI GPT-4o | Multimodal text + image understanding |
| Speech | OpenAI Whisper | Voicemail/audio transcription |
| Schema | Pydantic v2 | Structured output validation |
| PDF Parsing | PyMuPDF (fitz) | Text extraction, page rendering |
| Database | Neon PostgreSQL | Persistent storage (upsert-based) |
| Vector DB | Qdrant | Semantic email similarity search |
| Hosting | Vercel (frontend) + Railway (backend) | Live deployment |

---

## 5. Building the Pipeline

### Step 5.1 — Schema Definition (`src/pipeline/standardise.py`)

Defined the output structure first so all modules target the same shape:

- **`EmailTriage`** — top-level model containing all extracted fields
- **`RequestType`** — enum with 30 domain-specific types plus `general_enquiry` fallback (31 total, e.g., `new_quotation`, `defect_report`, `technical_query`, `warranty_claim`, `order_confirmation`)
- **`Department`** — 4 departments from the brief + `MANUAL_TRIAGE` fallback
- **`ExtractedItem`** — value + source + confidence score
- **`Requirement`** — description, dimensions, quantity, material, finish, opening direction
- **`Uncertainty`** — field, issue, suggested value, confidence, human verification flag
- **`TriageResult`** — primary route, secondary route, reason, confidence, human review
- **`StaffRouting`** — recommended staff, role, team, reason, confidence

Key extracted fields carry:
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
- System prompt frames this as an "authorised business workflow" — this reduces GPT-4o content filter refusals when processing what looks like personal correspondence (a text-only fallback handles remaining cases)
- Prompt includes joinery terminology guide: "dorsets" = doorsets, "cill" = sill, "astrigals" = astragals, "plant ons" = applied mouldings, "doorblanks" = unglazed door blanks
- Uses `response_format: json_object` to enforce JSON output
- Response is validated against the Pydantic schema

**Key prompt rules** (prompt-instructed, best-effort — LLM output is non-deterministic):
- Extract EACH item from handwritten schedules as a separate requirement with actual dimensions — never summarise as "Various"
- Handwritten values carry reduced confidence (0.5–0.7, never above 0.75) with verification notes
- Known Heron staff and exercise contacts are listed to prevent misidentification as customers
- All reference numbers are captured; multiple refs are combined with " / "
- General specifications (thickness, mouldings, thresholds) extracted as a separate requirement entry

**Fallback:** If GPT-4o refuses the multimodal request (content filter), retries with text-only input. The result records the content loss as an uncertainty with `human_verification_recommended: true`.

**Image cap:** When more than 15 images are found (e.g. Heron_4 with ~50 door photos), the excess is dropped and recorded as an uncertainty in the result, so reviewers know some attachments were not processed.

### Step 5.4 — Triage & Routing (`src/pipeline/triage.py`)

Second GPT-4o call — routes the enquiry:

- Receives the structured extraction from step 5.3
- Also receives department descriptions and the full staff directory
- Routes by **intent**, not keywords — "the sash won't stay up" goes to Remedials even without the word "defect"

**Human review flagging** has two layers:

*Prompt-instructed (best-effort):* The triage prompt tells GPT-4o to flag human review when critical info is missing, input includes handwriting/photos, defects are photo-only, routing is ambiguous, or the customer seems frustrated.

*Code-enforced (guaranteed):* `_enforce_human_review()` runs after every triage call and appends additional reasons when it detects: extraction uncertainties flagged for verification, 2+ pieces of missing information, handwritten source content, photo-only defects without written description, low-confidence routing (<0.75), or an unmatched staff recommendation.

**Staff routing:** Staff directory is loaded from `config/staff_directory.json`. Recommended names are matched against the directory; matched staff have their role and team pulled from the directory rather than trusting the LLM output. Unmatched names trigger mandatory human review with reduced confidence. Changing the file changes routing — no code changes needed.

### Step 5.5 — Storage

- **Neon PostgreSQL:** Every processed result is saved with full JSON data via upsert — reprocessing an email overwrites the previous result rather than appending. Tables: `email_records`, `staff_members`.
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
- Multi-format file upload (PDF, images, audio, text via file picker)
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

**Solution:** Added a "Known Heron staff" list to the extraction prompt with explicit instructions: "The CUSTOMER is the external person or company requesting work — do NOT confuse internal Heron staff, forwarding contacts, or exercise contacts with customers." The prompt now sets customer to null with a note when the customer cannot be identified, rather than guessing.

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
| Source Code | GitHub (private) | rooparaj369/heron-email-triage |

---

## 10. Results

| Email | Request Type | Route | Staff | Human Review | Reason |
|-------|-------------|-------|-------|-------------|--------|
| Heron_1 | defect_report | Remedials / Customer Service | Emma Johnston | Yes | Missing specific details about the sash needing repair |
| Heron_2 | defect_report | Remedials / Customer Service | Emma Johnston | Yes | Missing tenant details for engineer visit |
| Heron_3 | defect_report | Remedials / Customer Service | Emma Johnston | Yes | Photos only, no written description, missing critical info |
| Heron_4 | new_quotation | Estimating / Commercial | Mark Crilly | Yes | 21 doors + general spec extracted, handwritten values flagged for verification |

---

## 11. Limitations

- **API latency:** Estimated 10-30 seconds per email (2 GPT-4o calls, varies with image count)
- **Cost:** Estimated ~£0.03-0.10 per email depending on image count
- **Hallucination risk:** Mitigated by confidence scoring and uncertainty flagging, not eliminated
- **Small evaluation set:** 4 emails demonstrate the concept but don't prove production accuracy
- **Customer identification:** Mitigated by staff exclusion list in prompt, but could still misidentify unfamiliar internal names
- **Attachment coverage:** PDF and images only — no Word documents, spreadsheets, or technical drawings yet

---

## 12. Next Steps

1. **Email server integration** — IMAP polling or webhook for automatic processing
2. **Feedback loop** — staff corrections improve future extraction and routing
3. **Batch processing** — queue-based processing for high-volume periods
4. **Cost optimisation** — GPT-4o-mini for simple text emails, GPT-4o for images/handwriting
5. **Larger evaluation set** — more email types to validate the 31 request type categories
6. **Staff directory validation** — cross-reference extracted names against staff list to prevent misidentification