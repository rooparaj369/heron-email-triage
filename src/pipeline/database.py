from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    Boolean,
    create_engine,
)
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

Base = declarative_base()


class EmailRecord(Base):
    __tablename__ = "email_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email_id = Column(String(100), unique=True, nullable=False, index=True)
    customer = Column(String(255))
    organisation = Column(String(255))
    project = Column(String(255))
    site_address = Column(Text)
    reference = Column(String(255))
    request_type = Column(String(50), nullable=False)
    summary = Column(Text, nullable=False)
    required_action = Column(Text)
    primary_route = Column(String(100))
    secondary_route = Column(String(100))
    triage_reason = Column(Text)
    triage_confidence = Column(Float)
    human_review_required = Column(Boolean, default=False)
    assigned_staff = Column(String(255))
    staff_role = Column(String(255))
    full_result_json = Column(Text)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class StaffMember(Base):
    __tablename__ = "staff_members"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    role = Column(String(255))
    team = Column(String(255))
    responsibilities = Column(Text)
    specialisms = Column(Text)
    location = Column(String(255))


def get_engine():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError("DATABASE_URL not set in .env")
    return create_engine(database_url)


def get_session():
    engine = get_engine()
    Session = sessionmaker(bind=engine)
    return Session()


def init_db():
    engine = get_engine()
    Base.metadata.create_all(engine)


def save_result(result_dict: dict) -> EmailRecord:
    session = get_session()
    try:
        existing = session.query(EmailRecord).filter_by(
            email_id=result_dict["email_id"]
        ).first()

        triage = result_dict.get("triage") or {}
        staff = result_dict.get("staff_routing") or {}

        record_data = dict(
            email_id=result_dict["email_id"],
            customer=result_dict.get("customer", {}).get("value") if result_dict.get("customer") else None,
            organisation=result_dict.get("organisation", {}).get("value") if result_dict.get("organisation") else None,
            project=result_dict.get("project", {}).get("value") if result_dict.get("project") else None,
            site_address=result_dict.get("site_address", {}).get("value") if result_dict.get("site_address") else None,
            reference=result_dict.get("reference", {}).get("value") if result_dict.get("reference") else None,
            request_type=result_dict.get("request_type", "general_enquiry"),
            summary=result_dict.get("summary", ""),
            required_action=result_dict.get("required_action"),
            primary_route=triage.get("primary_route"),
            secondary_route=triage.get("secondary_route"),
            triage_reason=triage.get("reason"),
            triage_confidence=triage.get("confidence"),
            human_review_required=triage.get("human_review_required", False),
            assigned_staff=staff.get("recommended_staff"),
            staff_role=staff.get("role"),
            full_result_json=json.dumps(result_dict),
        )

        if existing:
            for key, value in record_data.items():
                if key != "email_id":
                    setattr(existing, key, value)
            record = existing
        else:
            record = EmailRecord(**record_data)
            session.add(record)

        session.commit()
        session.refresh(record)
        return record
    finally:
        session.close()


def get_all_results() -> list[dict]:
    session = get_session()
    try:
        records = session.query(EmailRecord).order_by(EmailRecord.created_at.desc()).all()
        results = []
        for r in records:
            results.append({
                "id": r.id,
                "email_id": r.email_id,
                "customer": r.customer,
                "project": r.project,
                "request_type": r.request_type,
                "summary": r.summary,
                "primary_route": r.primary_route,
                "assigned_staff": r.assigned_staff,
                "triage_confidence": r.triage_confidence,
                "human_review_required": r.human_review_required,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            })
        return results
    finally:
        session.close()


def get_result_by_id(email_id: str) -> dict | None:
    session = get_session()
    try:
        record = session.query(EmailRecord).filter_by(email_id=email_id).first()
        if not record or not record.full_result_json:
            return None
        return json.loads(record.full_result_json)
    finally:
        session.close()


def sync_staff_from_json(json_path: str | None = None):
    if json_path is None:
        from pathlib import Path
        json_path = str(Path(__file__).resolve().parent.parent.parent / "config" / "staff_directory.json")
    with open(json_path) as f:
        data = json.load(f)

    session = get_session()
    try:
        session.query(StaffMember).delete()
        for person in data.get("staff", []):
            member = StaffMember(
                name=person["name"],
                role=person.get("role"),
                team=person.get("team"),
                responsibilities=json.dumps(person.get("responsibilities", [])),
                specialisms=json.dumps(person.get("specialisms", [])),
                location=person.get("location"),
            )
            session.add(member)
        session.commit()
    finally:
        session.close()


def get_staff_from_db() -> list[dict]:
    session = get_session()
    try:
        members = session.query(StaffMember).all()
        return [
            {
                "name": m.name,
                "role": m.role,
                "team": m.team,
                "responsibilities": json.loads(m.responsibilities) if m.responsibilities else [],
                "specialisms": json.loads(m.specialisms) if m.specialisms else [],
                "location": m.location,
            }
            for m in members
        ]
    finally:
        session.close()
