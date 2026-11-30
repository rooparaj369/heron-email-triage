# Technical Explanation: Heron Email Triage Pipeline

## Architecture

The pipeline processes customer emails through four stages:

```
Input → Ingest → Extract (GPT-4o) → Triage (GPT-4o) → Structured Output
```

**Backend:** Python + FastAPI (deployed on Railway) | **Frontend:** Next.js + Tailwind CSS (deployed on Vercel)
**AI:** OpenAI GPT-4o (multimodal extraction + triage) | **Storage:** Neon PostgreSQL + Qdrant vector DB

Two separate LLM calls are used rather than one. The extraction prompt focuses on understanding the email content, and the triage prompt focuses on routing decisions. This keeps each prompt simpler, easier to debug and independently tunable.

## Why AI Instead of Rules-Based?

Heron's emails include typed text, scanned documents with no selectable text, WhatsApp photos of defects, and handwritten schedules with informal terminology ("dorsets", "cill", "astrigals"). A rules-based system would need separate OCR, regex patterns, terminology tables, and image classifiers, and each new email type would require new rules.

A multimodal LLM handles all of these natively in a single call. The conventional code handles what it's good at: PDF parsing, schema validation, and routing logic.

## Pipeline Stages

**1. Ingest.** Detects file format and prepares content for the LLM. Text PDFs are parsed via PyMuPDF; scanned PDFs are rendered as full-page images at 150 DPI. Attachments are auto-discovered by naming convention and sorted by size (smallest first, so schedules are processed before bulk photos). Supports PDF, images, audio (via Whisper transcription) and plain text.

**2. Extract.** First GPT-4o call. Sends text + images as multimodal content with a domain-aware prompt. Extracts customer, project, requirements, defects, and deadlines. The prompt includes a joinery terminology guide so abbreviations like "dorsets", "cill" and "astrigals" are mapped to standard terms. It instructs the model to extract each item from a handwritten schedule as its own requirement entry with actual dimensions, exclude known Heron staff from customer identification, capture all reference numbers, and extract general specifications that apply across items. The model is instructed never to invent information. Unclear values get low confidence and verification notes.

**3. Triage.** Second GPT-4o call. Routes by intent, not keywords. For example, "the sash won't stay up" goes to Remedials even without the word "defect". Human review flags are enforced in two layers: the LLM flags what it is unsure about, and then hard-coded Python checks catch handwritten content, photo-only defects, missing information, low-confidence routing and unmatched staff names. The code checks are deterministic and reliable, while the LLM flags are best-effort.

**4. Storage.** Results are saved to Neon PostgreSQL (upsert-based, so reprocessing overwrites the previous result) and embedded in Qdrant for semantic similarity search, so staff can find similar past enquiries.

## Standardised Output

However messy the input, every email produces the same structured output, validated by a Pydantic schema before it is returned. The schema includes the following:

- **31 request types** (e.g. `new_quotation`, `defect_report`, `technical_query`, `warranty_claim`) plus a `general_enquiry` fallback, covering the full range of joinery correspondence
- **4 departments** matching the brief (Estimating, Technical, Remedials, Production) plus a `MANUAL_TRIAGE` fallback for emails that do not fit
- **Confidence scores** (0.0 to 1.0) on key fields. These are model-reported scores, not measured probabilities
- **Source attribution** on every extracted value (email_body, photograph, handwritten_note, schedule), so staff can trace where each piece of information came from
- **Requirements list**, with each item extracted individually with dimensions, quantity, material, finish and opening direction
- **Uncertainties**, each flagged with the specific field, the issue, and whether human verification is recommended

This consistent structure means the output could be read directly by a CRM, quoting tool, or job management system without manual re-entry.

## Staff Routing

The pipeline recommends a specific staff member from an editable JSON directory (`config/staff_directory.json`). Each person in the directory has a name, role, team, responsibilities and specialisms. When the LLM recommends someone, the system matches the name against the directory and pulls the real role and team from there, rather than trusting the LLM output. If a recommended name is not found in the directory, the confidence is reduced and human review is flagged.

If Heron's team changes (someone leaves, joins or moves department), the directory is updated in one place. No code changes are needed.

## Handling Difficult Inputs

- **Scanned PDFs (Heron 1, Heron 3):** Rendered as full-page images rather than fragmented tiles, which reduces content filter refusals. A text-only fallback handles remaining cases.
- **Handwritten notes (Heron 4):** 21 door entries were extracted individually from the handwritten schedule, each with reduced confidence (0.5 to 0.7) and verification notes. Code-level enforcement flags all handwritten content for human review. The 15-image cap means not all attachment pages are processed, and this is recorded as an uncertainty in the result.
- **Photo-only defects (Heron 3):** Three defects were identified from WhatsApp photos alone, with no written description. The system correctly identified Shane McLaughlin as an internal forwarder rather than the customer, and left the customer field blank rather than guessing.
- **Informal terminology:** The prompt includes a joinery glossary mapping abbreviations and misspellings to standard terms ("dorsets" to doorsets, "cill" to sill, "astrigals" to astragals).
- **Missing information:** Listed explicitly rather than guessed, so staff know exactly what to follow up on.

## How This Fits Into Heron's Workflow

Today, someone at Heron reads every incoming email, works out what is being asked, and passes it to the right person. This pipeline automates that first pass. It does not replace human judgement. It does the heavy lifting so the right person receives a structured summary instead of a raw email, and can review and correct it rather than starting from scratch.

In practice, connecting this to Heron's mailbox would mean emails are triaged as they arrive. The structured output could feed into an existing CRM or quoting system. The confidence scores and human review flags let staff focus their time on the emails that genuinely need attention, rather than reading every one from scratch.

## Live Demo and Source Code

- **Live dashboard:** https://heron-email-triage-liart.vercel.app
- **GitHub repository:** https://github.com/rooparaj369/heron-email-triage

## Limitations

- **Latency:** 10 to 30 seconds per email (2 GPT-4o calls, varies with image count)
- **Cost:** Estimated £0.03 to £0.10 per email depending on image count
- **Hallucination risk:** Mitigated by confidence scoring and uncertainty flagging, not eliminated. For example, Door 10 in Heron 4 was read as 1020 x 2120 when the schedule says 1020 x 2100.
- **Non-deterministic output:** Results may vary slightly between runs because LLM output is not fixed
- **Small evaluation set:** 4 emails demonstrate the concept but do not prove production accuracy
- **Attachment cap:** Only 15 images are processed per email. Heron 4 had 56 available, so 41 were skipped

## Next Steps

- **Email integration:** Connect to a mailbox (IMAP or Microsoft Graph API) for real-time processing
- **Feedback loop:** Staff corrections improve future extraction and routing accuracy over time
- **Cost optimisation:** Use the cheaper GPT-4o-mini for simple text emails, reserving GPT-4o for images and handwriting
