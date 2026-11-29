from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from .standardise import (
    Department,
    EmailTriage,
    StaffRouting,
    TriageResult,
)

load_dotenv()

DEPARTMENTS = [
    {
        "name": "Estimating / Commercial",
        "responsibility": "Quotations, tenders, pricing and commercial deadlines.",
    },
    {
        "name": "Technical / Design",
        "responsibility": "Drawings, specifications, dimensions and technical queries.",
    },
    {
        "name": "Remedials / Customer Service",
        "responsibility": "Defects, warranty, repairs, replacement parts and site attendance.",
    },
    {
        "name": "Production / Operations",
        "responsibility": "Confirmed manufacturing requirements, scheduling and delivery coordination.",
    },
]

TRIAGE_PROMPT = """You are a routing expert for Heron Joinery. Given a structured email summary, decide which department and staff member should handle it.

## Departments
{departments}

## Staff Directory
{staff_directory}

## Instructions
1. Determine the PRIMARY department based on the intent of the enquiry, not just keywords.
2. If relevant, suggest a SECONDARY department.
3. Pick the best staff member from the directory based on their specialisms and responsibilities.
4. Assign confidence scores (0.0-1.0).
5. Flag if human review is required and explain why.

## Routing guidelines
- Customer asking for a price/quote → Estimating / Commercial
- Customer reporting something broken, not working, or needing repair → Remedials / Customer Service
- Customer asking about specifications, drawings, or dimensions → Technical / Design
- Customer confirming an order for manufacturing → Production / Operations
- Mixed enquiries: route to the DOMINANT intent as primary, secondary for the other part

## Human review rules — set human_review_required to TRUE when ANY of these apply:
- Missing critical information (dimensions, quantities, or specifications needed to quote or manufacture)
- Input includes handwritten notes, photos, or scanned content where OCR/vision confidence is uncertain
- Defect or remedial reports based only on photos without written description
- Ambiguous request type (could be routed to more than one department with similar confidence)
- Customer appears frustrated or the enquiry mentions a complaint
Always explain the reason clearly in human_review_reason.

Return ONLY a JSON object:
{{
  "primary_route": "department name exactly as listed",
  "secondary_route": "department name or null",
  "reason": "1-2 sentences explaining routing decision",
  "confidence": 0.9,
  "human_review_required": false,
  "human_review_reason": "reason or null",
  "recommended_staff": "staff name",
  "staff_role": "their role",
  "staff_team": "their team",
  "staff_reason": "why this person is the best fit",
  "staff_confidence": 0.85
}}"""


def _load_staff_directory(config_path: Path | None = None) -> list[dict]:
    if config_path is None:
        config_path = Path(__file__).resolve().parent.parent.parent / "config" / "staff_directory.json"

    if not config_path.exists():
        return []

    with open(config_path) as f:
        data = json.load(f)

    return data.get("staff", [])


def _format_departments() -> str:
    lines = []
    for dept in DEPARTMENTS:
        lines.append(f"- **{dept['name']}**: {dept['responsibility']}")
    return "\n".join(lines)


def _format_staff(staff: list[dict]) -> str:
    if not staff:
        return "No staff directory available."

    lines = []
    for person in staff:
        specs = ", ".join(person.get("specialisms", []))
        resps = ", ".join(person.get("responsibilities", []))
        lines.append(
            f"- **{person['name']}** | {person['role']} | Team: {person['team']} | "
            f"Responsibilities: {resps} | Specialisms: {specs} | Location: {person.get('location', 'N/A')}"
        )
    return "\n".join(lines)


def _build_triage_summary(triage_data: EmailTriage) -> str:
    parts = [f"Email ID: {triage_data.email_id}"]

    if triage_data.customer:
        parts.append(f"Customer: {triage_data.customer.value}")
    if triage_data.organisation:
        parts.append(f"Organisation: {triage_data.organisation.value}")
    if triage_data.project:
        parts.append(f"Project: {triage_data.project.value}")

    parts.append(f"Request type: {triage_data.request_type.value}")
    parts.append(f"Summary: {triage_data.summary}")

    if triage_data.requirements:
        parts.append(f"Requirements count: {len(triage_data.requirements)}")
        for i, req in enumerate(triage_data.requirements, 1):
            dims = f" [{req.dimensions}]" if req.dimensions else ""
            conf = f" (confidence: {req.confidence})" if req.confidence and req.confidence < 0.8 else ""
            parts.append(f"  Req {i}: {req.description}{dims}{conf}")

    if triage_data.defects:
        parts.append("Defects reported:")
        for d in triage_data.defects:
            parts.append(f"  - {d.value}")

    if triage_data.deadline:
        parts.append(f"Deadline: {triage_data.deadline.value}")

    if triage_data.required_action:
        parts.append(f"Required action: {triage_data.required_action}")

    if triage_data.missing_information:
        parts.append(f"Missing info: {', '.join(triage_data.missing_information)}")

    if triage_data.uncertainties:
        parts.append("Uncertainties flagged by extraction:")
        for u in triage_data.uncertainties:
            flag = " [VERIFY]" if u.human_verification_recommended else ""
            parts.append(f"  - {u.field}: {u.issue}{flag}")

    return "\n".join(parts)


def _parse_department(name: str) -> Department:
    name_lower = name.lower().strip()
    for dept in Department:
        if dept.value.lower() == name_lower:
            return dept
    if "estimat" in name_lower or "commercial" in name_lower:
        return Department.ESTIMATING
    if "technical" in name_lower or "design" in name_lower:
        return Department.TECHNICAL
    if "remedial" in name_lower or "customer" in name_lower or "service" in name_lower:
        return Department.REMEDIALS
    if "production" in name_lower or "operation" in name_lower:
        return Department.PRODUCTION
    return Department.MANUAL_TRIAGE


def triage(
    extraction: EmailTriage,
    model: str = "gpt-4o",
    staff_config_path: Path | None = None,
) -> EmailTriage:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    staff = _load_staff_directory(staff_config_path)

    prompt = TRIAGE_PROMPT.format(
        departments=_format_departments(),
        staff_directory=_format_staff(staff),
    )

    summary = _build_triage_summary(extraction)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": summary},
        ],
        temperature=0.1,
        max_tokens=1024,
        response_format={"type": "json_object"},
    )

    raw = response.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
        if raw.endswith("```"):
            raw = raw[:-3]

    data = json.loads(raw)

    extraction.triage = TriageResult(
        primary_route=_parse_department(data["primary_route"]),
        secondary_route=_parse_department(data["secondary_route"]) if data.get("secondary_route") else None,
        reason=data.get("reason", ""),
        confidence=data.get("confidence", 0.5),
        human_review_required=data.get("human_review_required", False),
        human_review_reason=data.get("human_review_reason"),
    )

    if data.get("recommended_staff"):
        recommended = data["recommended_staff"]
        staff_lookup = {s["name"]: s for s in staff}
        staff_names = list(staff_lookup.keys())

        staff_unmatched = False
        if not staff:
            staff_unmatched = True
            print(f"  Warning: Staff directory is empty — cannot validate '{recommended}'.")
        elif recommended not in staff_names:
            closest = next((s for s in staff_names if s.lower() in recommended.lower() or recommended.lower() in s.lower()), None)
            if closest:
                recommended = closest
            else:
                print(f"  Warning: LLM recommended '{recommended}' who is not in staff directory.")
                staff_unmatched = True

        matched = staff_lookup.get(recommended)
        role = matched["role"] if matched else data.get("staff_role", "")
        team = matched["team"] if matched else data.get("staff_team", "")

        extraction.staff_routing = StaffRouting(
            recommended_staff=recommended,
            role=role,
            team=team,
            reason=data.get("staff_reason", ""),
            confidence=data.get("staff_confidence", 0.5) if matched else min(data.get("staff_confidence", 0.5), 0.3),
        )

    _enforce_human_review(extraction, staff_unmatched=staff_unmatched if data.get("recommended_staff") else False)

    return extraction


def _enforce_human_review(extraction: EmailTriage, staff_unmatched: bool = False) -> None:
    """Code-level enforcement of human review rules — catches cases the LLM misses."""
    reasons = []

    if staff_unmatched:
        reasons.append("Recommended staff member not found in staff directory — assignment needs manual review")

    if extraction.uncertainties:
        high_uncertainty = [u for u in extraction.uncertainties if u.human_verification_recommended]
        if high_uncertainty:
            reasons.append(f"{len(high_uncertainty)} field(s) flagged for human verification during extraction")

    if extraction.missing_information and len(extraction.missing_information) >= 2:
        reasons.append(f"{len(extraction.missing_information)} pieces of missing information identified")

    has_handwritten = any(
        r.source in ("handwritten_note", "schedule") for r in (extraction.requirements or [])
    )
    if has_handwritten:
        reasons.append("Contains handwritten content requiring verification")

    has_photo_only_defects = (
        extraction.defects
        and all(d.source in ("photograph", "attachment") for d in extraction.defects)
        and not any("written" in (d.notes or "").lower() or "email" in (d.source or "").lower() for d in extraction.defects)
    )
    if has_photo_only_defects:
        reasons.append("Defects reported via photos only, no written description")

    if extraction.triage and extraction.triage.confidence < 0.75:
        reasons.append(f"Triage routing confidence is low ({extraction.triage.confidence:.2f})")

    if reasons and extraction.triage:
        extraction.triage.human_review_required = True
        existing = extraction.triage.human_review_reason or ""
        new_reason = "; ".join(reasons)
        extraction.triage.human_review_reason = f"{existing}; {new_reason}".strip("; ") if existing else new_reason
