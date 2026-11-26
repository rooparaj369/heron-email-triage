from __future__ import annotations
from enum import Enum
from pydantic import BaseModel, Field


class SourceType(str, Enum):
    EMAIL_BODY = "email_body"
    ATTACHMENT = "attachment"
    PHOTOGRAPH = "photograph"
    HANDWRITTEN_NOTE = "handwritten_note"
    SCHEDULE = "schedule"
    VOICEMAIL = "voicemail"
    UNKNOWN = "unknown"


class RequestType(str, Enum):
    # Estimating / Commercial
    NEW_QUOTATION = "new_quotation"
    TENDER_INVITATION = "tender_invitation"
    BUDGET_ESTIMATE = "budget_estimate"
    QUOTE_REVISION = "quote_revision"
    SAMPLE_REQUEST = "sample_request"

    # Technical / Design
    TECHNICAL_QUERY = "technical_query"
    DRAWING_REQUEST = "drawing_request"
    DRAWING_APPROVAL = "drawing_approval"
    SPECIFICATION_CHANGE = "specification_change"
    SITE_MEASUREMENT = "site_measurement"

    # Production / Operations
    ORDER_CONFIRMATION = "order_confirmation"
    ORDER_VARIATION = "order_variation"
    PRODUCTION_UPDATE = "production_update"
    SCHEDULING = "scheduling"
    DELIVERY_QUERY = "delivery_query"
    INSTALLATION_COORDINATION = "installation_coordination"

    # Remedials / Customer Service
    DEFECT_REPORT = "defect_report"
    WARRANTY_CLAIM = "warranty_claim"
    SITE_ATTENDANCE_REQUEST = "site_attendance_request"
    REPLACEMENT_PARTS = "replacement_parts"
    COMPLAINT = "complaint"
    DOCUMENT_REQUEST = "document_request"

    # Internal / Business support
    INVOICE_PAYMENT = "invoice_payment"
    SUPPLIER_QUOTATION = "supplier_quotation"
    MATERIAL_AVAILABILITY = "material_availability"
    SUBCONTRACTOR = "subcontractor"
    HEALTH_SAFETY = "health_safety"
    JOB_APPLICATION = "job_application"
    MARKETING_SALES = "marketing_sales"
    SPAM = "spam"

    # Fallback
    GENERAL_ENQUIRY = "general_enquiry"


class Department(str, Enum):
    ESTIMATING = "Estimating / Commercial"
    TECHNICAL = "Technical / Design"
    REMEDIALS = "Remedials / Customer Service"
    PRODUCTION = "Production / Operations"
    MANUAL_TRIAGE = "Manual Triage"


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
    request_type: RequestType = RequestType.GENERAL_ENQUIRY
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
