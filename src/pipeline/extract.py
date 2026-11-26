from __future__ import annotations

import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from .ingest import IngestedEmail
from .standardise import EmailTriage, RequestType, SourceType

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

## Instructions
1. Extract all available information from the email text AND images (photos of doors/windows, handwritten notes, schedules).
2. For handwritten content, do your best to interpret it but flag uncertainty.
3. Handle informal terminology: "dorsets" = doorsets, "cill" = sill/cill, "astrigals" = astragals (glazing bars), "plant ons" = applied mouldings, "doorblanks" = unglazed door blanks.
4. Assign a confidence score (0.0-1.0) to each extracted item.
5. Tag the source of each item: "email_body", "attachment", "photograph", "handwritten_note", "schedule".
6. List any missing information that would normally be needed.
7. List any uncertainties where human verification is recommended.
8. Do NOT invent information. If something is unclear, say so.

## Required JSON structure:
{
  "email_id": "string",
  "customer": {"value": "name", "source": "email_body", "confidence": 0.95, "notes": null},
  "organisation": {"value": "org name or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "project": {"value": "project name or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "site_address": {"value": "address or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "reference": {"value": "ref number or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "request_type": "one of: new_quotation, tender_invitation, budget_estimate, quote_revision, sample_request, technical_query, drawing_request, drawing_approval, specification_change, site_measurement, order_confirmation, order_variation, production_update, scheduling, delivery_query, installation_coordination, defect_report, warranty_claim, site_attendance_request, replacement_parts, complaint, document_request, invoice_payment, supplier_quotation, material_availability, subcontractor, health_safety, job_application, marketing_sales, spam, general_enquiry",
  "summary": "1-3 sentence summary of what the customer is asking for",
  "requirements": [
    {
      "description": "what is needed",
      "dimensions": "width x height or null",
      "quantity": "number or null",
      "material": "material or null",
      "finish": "finish or null",
      "opening_direction": "LH/RH or null",
      "source": "email_body|attachment|photograph|handwritten_note|schedule",
      "confidence": 0.9,
      "notes": "any clarifying notes"
    }
  ],
  "deadline": {"value": "deadline or null", "source": "email_body", "confidence": 0.9, "notes": null},
  "defects": [{"value": "description", "source": "email_body", "confidence": 0.9, "notes": null}],
  "required_action": "what Heron needs to do",
  "missing_information": ["list of missing items"],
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
        max_tokens=4096,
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

    if not raw and refusal and email.images:
        print(f"  Warning: GPT-4o refused with images ({refusal}). Retrying text-only...")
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
    return _parse_response(raw, email.email_id)
