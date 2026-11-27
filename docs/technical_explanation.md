# Technical Explanation — Heron Email Triage Pipeline

## Architecture Overview

The pipeline processes customer emails through four stages:

```
PDF/Image Input → Ingest → Extract (GPT-4o) → Triage (GPT-4o) → Structured Output
                     ↓            ↓                  ↓
               Parse PDFs    Multimodal LLM     Route to dept
               Extract text  Read handwriting   Assign staff
               Render scans  Confidence scores  Flag for review
```

**Backend:** FastAPI REST API (Python), deployed on Railway
**Frontend:** Next.js + TypeScript + Tailwind CSS, deployed on Vercel
**AI Model:** OpenAI GPT-4o (multimodal — text, images, handwriting)
**Storage:** Neon PostgreSQL (audit trail) + Qdrant (semantic search)

## Why AI? Why Not Rules-Based?

Heron's incoming emails vary wildly:

- **Typed emails** with structured references (Heron_2: "WA260492")
- **Scanned correspondence** with no selectable text (Heron_1: image-only PDF)
- **WhatsApp photos** showing defects (Heron_3: three JPGs of window issues)
- **Handwritten schedules** with dimensions and abbreviations (Heron_4: door schedule)

A rules-based system would need: an OCR engine, regex patterns for every reference format, a lookup table for informal joinery terminology ("dorsets" → doorsets, "cill" → sill, "astrigals" → astragals), image classification to distinguish photos from schedules, and extensive post-processing logic. Each new email variation would require new rules.

A multimodal LLM handles all of these natively — it reads text, interprets photos, deciphers handwriting, and understands domain-specific terminology in context. The conventional code handles what it's good at: PDF parsing, schema validation, and routing logic.

## Pipeline Stages

### 1. Ingest (`pipeline/ingest.py`)

Prepares raw input for the LLM:

- **Text PDFs:** PyMuPDF extracts selectable text directly
- **Scanned PDFs:** When no text is found, renders each page as a full-page image at 150 DPI and sends it to GPT-4o's vision capability
- **Embedded images:** Extracts photos from text PDFs (e.g., door photos in attachments)
- **Standalone images:** Loads JPG/PNG attachments directly (WhatsApp photos)
- **Attachment discovery:** Automatically finds related files using naming conventions (`Heron_X_attachment_*.pdf`, `Heron_X_attachments/` directory)

### 2. Extract (`pipeline/extract.py`)

First LLM call — reads and understands the email:

- Sends text + images together as multimodal content to GPT-4o
- Domain-aware prompt includes joinery terminology and common abbreviations
- Extracts: customer, project, address, reference, requirements, defects, deadlines
- Each extracted item gets a **confidence score** (0.0–1.0) and **source attribution** (email_body, photograph, handwritten_note, etc.)
- Explicitly flags missing information and uncertainties
- Instructed to never invent information — marks unknowns with low confidence instead

### 3. Triage (`pipeline/triage.py`)

Second LLM call — routes the enquiry:

- Takes the structured extraction and matches it against department descriptions from the brief:
  - **Estimating / Commercial** — quotations, pricing, contracts
  - **Technical / Design** — specifications, bespoke requirements, technical queries
  - **Remedials / Customer Service** — warranty, defects, complaints
  - **Production / Operations** — manufacturing schedules, delivery, orders
- Uses **intent-based routing**, not keyword matching — "the top sash won't stay up" routes to Remedials even though it mentions a product
- Loads staff directory from `config/staff_directory.json` and recommends a specific person based on their specialism
- Flags whether human review is required, with a reason

### 4. Storage

- **Neon PostgreSQL:** Stores every processed result with full JSON data, creating an audit trail
- **Qdrant Vector DB:** Embeds each email's summary using `text-embedding-3-small` and stores it for semantic similarity search ("find emails similar to this one")

## Handling Difficult Inputs

### Scanned/Image PDFs (Heron_1, Heron_3)
When PyMuPDF finds no selectable text, the pipeline renders each page as a single high-resolution image. This avoids the problem of fragmented image tiles from embedded images in scanned PDFs, which can confuse the LLM's content filter.

### Handwritten Notes (Heron_4)
The door schedule in Heron_4 includes handwritten dimensions and opening directions. GPT-4o reads these directly from the image, but each extracted value is flagged with lower confidence and `human_verification_recommended: true`.

### Informal Terminology
The extraction prompt includes a terminology guide for common joinery abbreviations and misspellings, reducing the chance of misinterpretation.

### Missing Information
Rather than guessing, the pipeline lists what's missing (e.g., "no delivery deadline specified") and what's uncertain. This lets staff know exactly what to follow up on.

## Confidence Scoring

Every extracted field carries a confidence score:

| Score | Meaning |
|-------|---------|
| 0.9–1.0 | Clearly stated in text |
| 0.7–0.8 | Inferred from context or partially legible |
| 0.5–0.6 | Best guess from ambiguous input |
| < 0.5 | Low confidence, human verification strongly recommended |

The frontend displays these as colour-coded badges (green/yellow/red).

## Limitations

- **API latency:** Each email requires 2 GPT-4o calls (extract + triage), taking 10-30 seconds
- **Cost:** GPT-4o with images costs ~$0.03–0.10 per email depending on image count
- **Hallucination risk:** Mitigated by confidence scoring and explicit uncertainty flagging, but not eliminated
- **No offline mode:** Requires internet access for OpenAI API, Neon DB, and Qdrant
- **Single-language:** Currently English only

## Next Steps

- **Email integration:** Connect to an actual mailbox (IMAP/Graph API) for real-time processing
- **Feedback loop:** Let staff correct extractions; use corrections to improve prompts
- **Batch processing:** Queue-based processing for high-volume periods
- **Fine-tuning:** If volume justifies it, fine-tune a model on Heron's historical emails
- **Cost optimisation:** Use GPT-4o-mini for simple text emails, reserve GPT-4o for images/handwriting
