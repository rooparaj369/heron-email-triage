# Technical Explanation — Heron Email Triage Pipeline

## Architecture

The pipeline processes customer emails through four stages:

```
Input → Ingest → Extract (GPT-4o) → Triage (GPT-4o) → Structured Output
```

**Backend:** Python + FastAPI (deployed on Railway) | **Frontend:** Next.js + Tailwind CSS (deployed on Vercel)
**AI:** OpenAI GPT-4o (multimodal extraction + triage) | **Storage:** Neon PostgreSQL + Qdrant vector DB

## Why AI Instead of Rules-Based?

Heron's emails include typed text, scanned documents with no selectable text, WhatsApp photos of defects, and handwritten schedules with informal terminology ("dorsets", "cill", "astrigals"). A rules-based system would need separate OCR, regex patterns, terminology tables, and image classifiers — each new email type requiring new rules.

A multimodal LLM handles all of these natively in a single call. The conventional code handles what it's good at: PDF parsing, schema validation, and routing logic.

## Pipeline Stages

**1. Ingest** — Detects file format and prepares content for the LLM. Text PDFs are parsed via PyMuPDF; scanned PDFs are rendered as full-page images at 150 DPI. Attachments are auto-discovered by naming convention and sorted by size (smallest first, so schedules are processed before bulk photos).

**2. Extract** — First GPT-4o call. Sends text + images as multimodal content with a domain-aware prompt. Extracts customer, project, requirements, defects, and deadlines. Key fields carry a confidence score (0.0–1.0) and source attribution (email_body, photograph, handwritten_note, etc.). The prompt instructs the model to extract each item from a handwritten schedule as its own requirement entry with actual dimensions, exclude known staff from customer identification, capture all reference numbers, and extract general specifications (thickness, mouldings, thresholds) that apply across items. The model is instructed never to invent information — unclear values get low confidence and verification notes.

**3. Triage** — Second GPT-4o call. Routes by intent, not keywords — "the sash won't stay up" goes to Remedials even without the word "defect". Recommends a staff member from a configurable JSON directory; matched names have their role and team pulled from the directory, and unmatched names are logged with reduced confidence. Human review flags are enforced in code as well as prompts: the system checks for extraction uncertainties, missing information, handwritten sources, photo-only defects, and low-confidence routing, appending reasons to whatever the LLM already flagged.

**4. Storage** — Results are saved to Neon PostgreSQL (upsert-based — reprocessing an email overwrites the previous result) and embedded in Qdrant (semantic similarity search using text-embedding-3-small).

## Handling Difficult Inputs

- **Scanned PDFs (Heron_1, Heron_3):** Rendered as full-page images rather than fragmented tiles, which reduces content filter refusals (a text-only fallback handles remaining cases).
- **Handwritten notes (Heron_4):** The prompt instructs GPT-4o to read each individual item from a handwritten schedule as a separate requirement. In the current result, 21 door entries were extracted with reduced confidence (0.5–0.7) and verification notes. Code-level enforcement flags all handwritten content for human review. The 15-image cap means not all attachment pages are processed — this is recorded as an uncertainty in the result. Handwriting OCR is non-deterministic: some values may be misread across runs.
- **Informal terminology:** The prompt includes a joinery glossary mapping abbreviations and misspellings to standard terms.
- **Missing information:** Listed explicitly rather than guessed, so staff know exactly what to follow up on.

## Limitations

- **Latency:** Estimated 10–30 seconds per email (2 GPT-4o calls, varies with image count)
- **Cost:** Estimated ~£0.03–0.10 per email depending on image count
- **Hallucination risk:** Mitigated by confidence scoring and uncertainty flagging, not eliminated
- **Small evaluation set:** 4 emails demonstrate the concept but don't prove production accuracy

## Next Steps

- **Email integration:** Connect to a mailbox (IMAP/Graph API) for real-time processing
- **Feedback loop:** Staff corrections improve future extraction and routing
- **Cost optimisation:** GPT-4o-mini for simple text emails, GPT-4o for images/handwriting