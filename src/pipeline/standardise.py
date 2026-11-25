from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, Field


class SourceType(str, Enum):
    EMAIL_BODY = "email_body"
    ATTACHMENT = "attachment"
    PHOTOGRAPH = "photograph"
    HANDWRITTEN_NOTE = "handwritten_note"
    SCHEDULE = "schedule"
    UNKNOWN = "unknown"


class RequestType(str, Enum):
    QUOTATION = "quotation"
    REMEDIAL = "remedial"
    TECHNICAL_QUERY = "technical_query"
    ORDER = "order"
    GENERAL_ENQUIRY = "general_enquiry"
    COMPLAINT = "complaint"
    INFORMATION = "information"


class Department(str, Enum):
    ESTIMATING = "Estimating / Commercial"
    TECHNICAL = "Technical / Design"
    REMEDIALS = "Remedials / Customer Service"
    PRODUCTION = "Production / Operations"


class ExtractedItem(BaseModel):
    value: str
    source: SourceType = SourceType.UNKNOWN
    confidence: float = Field(ge=0.0, le=1.0)
    notes: str | None = None


class Requirement(BaseModel):
    description: str
    dimensions: str | None = None
    quantity: int | str | None = None
    material: str | None = None
    finish: str | None = None
    opening_direction: str | None = None
    source: SourceType = SourceType.UNKNOWN
    confidence: float = Field(ge=0.0, le=1.0)
    notes: str | None = None


class Uncertainty(BaseModel):
    field: str
    issue: str
    suggested_value: str | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    human_verification_recommended: bool = True


class TriageResult(BaseModel):
    primary_route: Department
    secondary_route: Department | None = None
    reason: str
    confidence: float = Field(ge=0.0, le=1.0)
    human_review_required: bool = False
    human_review_reason: str | None = None


class StaffRouting(BaseModel):
    recommended_staff: str
    role: str
    team: str
    reason: str
    confidence: float = Field(ge=0.0, le=1.0)


class EmailTriage(BaseModel):
    email_id: str
    customer: ExtractedItem | None = None
    organisation: ExtractedItem | None = None
    project: ExtractedItem | None = None
    site_address: ExtractedItem | None = None
    reference: ExtractedItem | None = None
    request_type: RequestType
    summary: str
    requirements: list[Requirement] = Field(default_factory=list)
    deadline: ExtractedItem | None = None
    defects: list[ExtractedItem] = Field(default_factory=list)
    required_action: str | None = None
    missing_information: list[str] = Field(default_factory=list)
    uncertainties: list[Uncertainty] = Field(default_factory=list)
    triage: TriageResult | None = None
    staff_routing: StaffRouting | None = None
    attachments_processed: list[str] = Field(default_factory=list)
    raw_email_metadata: dict | None = None
