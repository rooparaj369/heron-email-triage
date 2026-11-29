from __future__ import annotations

import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from .ingest import IngestedEmail
from .standardise import EmailTriage, RequestType, SourceType, Uncertainty

load_dotenv()

EXTRACTION_PROMPT = """You are an internal email processing assistant for Heron Joinery, a company that manufactures bespoke timber windows and doors. You are part of an authorised business workflow that processes incoming customer enquiries to route them to the correct department.

Your role is to read customer emails and their attachments (photos of existing joinery, handwritten measurement notes, door/window schedules) and extract the structured information needed to produce a quotation or handle a service request. This is standard business correspondence processing.

Analyse the email and any attachments provided. Extract structured information and return a JSON object.

## Context
Heron Joinery receives enquiries about:
- Quotations for new windows, doors, doorsets
- Remedial/warranty issues (sashes not staying open, defects, repairs)
- Technical queries about specifications and dimensions
- Orders and delivery coordination

## Critical Rules

### Customer identification
The CUSTOMER is the external person or company requesting work from Heron Joinery — the homeowner, builder, architect, or property manager who needs joinery work done.

Do NOT identify any of the following as the customer:
- Internal Heron Joinery staff (the email may be addressed TO a Heron employee — they are NOT the customer)
- The person who FORWARDED or COMPILED the email if they are not the one requesting joinery work
- University or academic contacts who provided this email as a test/exercise example

To identify the customer correctly:
1. Look for who is REQUESTING joinery work, reporting a defect, or asking for a quotation
2. If the email is FROM a Heron employee or was forwarded by one, the customer is the person THEY are writing about — look for names in the body text, signatures, or the original message
3. If the email was provided as a test exercise by a university contact, the customer is whoever is mentioned in the email content as needing work from Heron — NOT the university contact
4. If the real customer cannot be identified, set customer to null and note why

Known Heron Joinery staff (NEVER list as customers):
- Mark Crilly, Emma Johnston, Michael Bell, John Mullan, Susan Clarke, Shane McLaughlin

Known exercise/academic contacts (NEVER list as customers):
- Joseph Rafferty, Ulster University

### Reference numbers
Extract ALL reference numbers, order numbers, job numbers, warranty references, or tracking codes mentioned anywhere in the email. If there are MULTIPLE references (e.g. "WA260492" AND "126671-168 ERC"), combine them all in the reference field separated by " / " (e.g. "WA260492 / 126671-168 ERC"). These are critical for Heron's internal tracking. Look carefully in email headers, signatures, subject lines, and body text.

### Handwritten schedules and dimensions
When a handwritten schedule lists individual items (e.g. doors with dimensions, opening directions), extract EACH item as a SEPARATE requirement entry with its own dimensions, quantity, and opening direction. Do NOT summarise them as "Various as per handwritten note". Read the actual values from the image.

**Confidence for handwritten content:** Handwritten dimensions and opening directions are inherently uncertain. Set confidence to 0.5-0.7 for clearly legible handwriting, and 0.3-0.5 for partially illegible handwriting. NEVER set confidence above 0.75 for handwritten values. Add notes "Handwritten value — verify against original schedule" on each requirement. Add ONE overall uncertainty entry noting that the schedule contains handwritten values requiring verification.

For example, if a schedule shows 21 doors with dimensions, create 21 separate requirement entries (not one "Various" entry), each with confidence 0.5-0.7, source "handwritten_note", and notes about verification. Do NOT skip items — extract ALL of them even if there are many.

### General specifications
When the email or attachments mention specifications that apply to ALL or MOST items (e.g. "44mm door thickness", "45 x 25 hardwood plant-ons", "all open in", "no cill", "softwood"), extract these as:
- A separate requirement entry with description "General specification: ..." and source from wherever it was stated
- Also apply them to individual item entries where relevant (e.g. set material, finish, or add to notes)
These shared specs are critical for accurate quotations — do not omit them even if they seem like minor details.

### Warranty and guarantee context
If the email mentions a guarantee, warranty period, or prior work/parts already supplied, note this context in the summary and relevant requirement notes. Distinguish between what has already been done and what is now being requested.

## Instructions
1. Extract all available information from the email text AND images (photos of doors/windows, handwritten notes, schedules).
2. For handwritten content, read actual values from the image. Flag each with confidence and "human_verification_recommended": true if the handwriting is unclear.
3. Handle informal terminology: "dorsets" = doorsets, "cill" = sill/cill, "astrigals" = astragals (glazing bars), "plant ons" = applied mouldings, "doorblanks" = unglazed door blanks.
4. Assign a confidence score (0.0-1.0) to each extracted item.
5. Tag the source of each item: "email_body", "attachment", "photograph", "handwritten_note", "schedule".
6. List any missing information that would normally be needed.
7. List any uncertainties where human verification is recommended.
8. Do NOT invent information. If something is unclear, give your best reading with a LOW confidence score and flag it for human verification.

## Required JSON structure:
{
  "email_id": "string",
  "customer": {"value": "name or null if not identifiable", "source": "email_body", "confidence": 0.95, "notes": "explain who was identified and why, or why customer could not be identified"},
  "organisation": {"value": "org name or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "project": {"value": "project name or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "site_address": {"value": "address or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "reference": {"value": "ref number or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "request_type": "one of: new_quotation, tender_invitation, budget_estimate, quote_revision, sample_request, technical_query, drawing_request, drawing_approval, specification_change, site_measurement, order_confirmation, order_variation, production_update, scheduling, delivery_query, installation_coordination, defect_report, warranty_claim, site_attendance_request, replacement_parts, complaint, document_request, invoice_payment, supplier_quotation, material_availability, subcontractor, health_safety, job_application, marketing_sales, spam, general_enquiry",
  "summary": "1-3 sentence summary of what the customer is asking for, including any warranty/guarantee context",
  "requirements": [
    {
      "description": "what is needed — one entry per distinct item, not a summary",
      "dimensions": "width x height in mm, or null — read actual values, never 'Various'",
      "quantity": "number or null",
      "material": "material or null",
      "finish": "finish or null",
      "opening_direction": "LH/RH or null",
      "source": "email_body|attachment|photograph|handwritten_note|schedule",
      "confidence": "0.5-0.7 for handwritten, 0.8-0.95 for typed/printed",
      "notes": "any clarifying notes, e.g. 'handwriting partially illegible'"
    }
  ],
  "deadline": {"value": "deadline or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "defects": [{"value": "description of each defect observed", "source": "email_body|photograph", "confidence": 0.9, "notes": null}],
  "required_action": "what Heron needs to do",
  "missing_information": ["list of missing items needed to fulfil the request"],
  "uncertainties": [
    {
      "field": "which field",
      "issue": "what is uncertain",
      "suggested_value": "best guess or null",
      "confidence": 0.6,
      "human_verification_recommended": true
    }
  ],
  "attachments_processed": ["list of attachment filenames processed"]
}

Return ONLY the JSON object, no other text."""


def _build_messages(email: IngestedEmail) -> list[dict]:
    content: list[dict] = []

    content.append({
        "type": "text",
        "text": f"## Email Content\n\n{email.text}",
    })

    for img in email.images:
        content.append({
            "type": "text",
            "text": f"\n[Image: {img.label} from {img.source_file}]",
        })
        content.append({
            "type": "image_url",
            "image_url": {
                "url": f"data:{img.mime_type};base64,{img.data_b64}",
                "detail": "high",
            },
        })

    return [
        {"role": "system", "content": EXTRACTION_PROMPT},
        {"role": "user", "content": content},
    ]


def _parse_response(raw_json: str, email_id: str) -> EmailTriage:
    text = raw_json.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text[3:]
        if text.endswith("```"):
            text = text[:-3]

    data = json.loads(text)
    data["email_id"] = email_id

    if "request_type" in data:
        try:
            RequestType(data["request_type"])
        except ValueError:
            data["request_type"] = "general_enquiry"

    for field_name in ["customer", "organisation", "project", "site_address", "reference", "deadline"]:
        item = data.get(field_name)
        if isinstance(item, dict) and item.get("value") is None:
            data[field_name] = None
        if isinstance(item, dict) and "source" in item:
            try:
                SourceType(item["source"])
            except ValueError:
                item["source"] = "unknown"

    if "requirements" in data:
        for req in data["requirements"]:
            if isinstance(req, dict) and "source" in req:
                try:
                    SourceType(req["source"])
                except ValueError:
                    req["source"] = "unknown"

    if "defects" in data:
        for defect in data["defects"]:
            if isinstance(defect, dict) and "source" in defect:
                try:
                    SourceType(defect["source"])
                except ValueError:
                    defect["source"] = "unknown"

    return EmailTriage.model_validate(data)


def _call_openai(client, model: str, messages: list[dict]) -> str:
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.1,
        max_tokens=16384,
        response_format={"type": "json_object"},
    )
    choice = response.choices[0]
    raw = choice.message.content
    refusal = getattr(choice.message, "refusal", None)
    return raw, refusal


def extract(email: IngestedEmail, model: str = "gpt-4o") -> EmailTriage:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    messages = _build_messages(email)
    raw, refusal = _call_openai(client, model, messages)

    text_only_fallback = False
    dropped_image_count = 0

    if not raw and refusal and email.images:
        print(f"  Warning: GPT-4o refused with images ({refusal}). Retrying text-only...")
        text_only_fallback = True
        dropped_image_count = len(email.images)
        text_only_messages = [
            {"role": "system", "content": EXTRACTION_PROMPT},
            {"role": "user", "content": f"Email text:\n\n{email.text}\n\nAttachments found: {email.attachment_names}"},
        ]
        raw, refusal = _call_openai(client, model, text_only_messages)

    if not raw:
        raise ValueError(
            f"OpenAI returned empty content. Refusal: {refusal}. "
            f"Check your API key and account balance."
        )

    result = _parse_response(raw, email.email_id)

    if email.metadata.get("images_truncated"):
        dropped = email.metadata.get("images_dropped", 0)
        total = email.metadata.get("images_total_found", 0)
        result.uncertainties.append(Uncertainty(
            field="attachments_processed",
            issue=f"Image cap reached: {total} images found but only {total - dropped} processed. {dropped} image(s) from later attachments were not sent to the LLM.",
            suggested_value=None,
            confidence=0.0,
            human_verification_recommended=True,
        ))
        result.missing_information.append(
            f"{dropped} image(s) from attachments were not processed due to the {total - dropped}-image cap"
        )

    if text_only_fallback:
        loss_note = (
            f"Content loss: {dropped_image_count} image(s) dropped due to GPT-4o content filter refusal. "
            f"Extraction based on text only — visual information from photographs, "
            f"handwritten notes, and scanned documents was not processed."
        )
        if result.uncertainties is None:
            result.uncertainties = []
        result.uncertainties.append(Uncertainty(
            field="attachments_processed",
            issue=loss_note,
            suggested_value=None,
            confidence=0.0,
            human_verification_recommended=True,
        ))
        if result.missing_information is None:
            result.missing_information = []
        result.missing_information.append(
            f"Visual content from {dropped_image_count} image(s) was not processed due to content filter"
        )

    return result
