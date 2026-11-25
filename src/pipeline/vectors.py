from __future__ import annotations

import os
from uuid import uuid5, NAMESPACE_DNS

from dotenv import load_dotenv
from openai import OpenAI
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    PointStruct,
    VectorParams,
)

load_dotenv()

COLLECTION_NAME = "heron_emails"
EMBEDDING_MODEL = "text-embedding-3-small"
VECTOR_DIM = 1536


def _get_qdrant_client() -> QdrantClient:
    url = os.getenv("QDRANT_URL")
    api_key = os.getenv("QDRANT_API_KEY")
    if not url:
        raise ValueError("QDRANT_URL not set in .env")
    return QdrantClient(url=url, api_key=api_key)


def _get_embedding(text: str) -> list[float]:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
    )
    return response.data[0].embedding


def _email_id_to_uuid(email_id: str) -> str:
    return str(uuid5(NAMESPACE_DNS, email_id))


def init_collection():
    client = _get_qdrant_client()
    collections = [c.name for c in client.get_collections().collections]
    if COLLECTION_NAME not in collections:
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
        )


def store_email(email_id: str, summary: str, result_dict: dict):
    client = _get_qdrant_client()

    text_to_embed = f"{summary}\n\nType: {result_dict.get('request_type', '')}"
    if result_dict.get("customer", {}).get("value"):
        text_to_embed += f"\nCustomer: {result_dict['customer']['value']}"
    if result_dict.get("project", {}).get("value"):
        text_to_embed += f"\nProject: {result_dict['project']['value']}"

    embedding = _get_embedding(text_to_embed)

    triage = result_dict.get("triage") or {}
    staff = result_dict.get("staff_routing") or {}

    point = PointStruct(
        id=_email_id_to_uuid(email_id),
        vector=embedding,
        payload={
            "email_id": email_id,
            "summary": summary,
            "request_type": result_dict.get("request_type", ""),
            "customer": result_dict.get("customer", {}).get("value") if result_dict.get("customer") else None,
            "project": result_dict.get("project", {}).get("value") if result_dict.get("project") else None,
            "primary_route": triage.get("primary_route"),
            "assigned_staff": staff.get("recommended_staff"),
            "triage_confidence": triage.get("confidence"),
        },
    )

    client.upsert(collection_name=COLLECTION_NAME, points=[point])


def find_similar(query: str, limit: int = 5) -> list[dict]:
    client = _get_qdrant_client()
    embedding = _get_embedding(query)

    results = client.query_points(
        collection_name=COLLECTION_NAME,
        query=embedding,
        limit=limit,
    )

    similar = []
    for point in results.points:
        similar.append({
            "email_id": point.payload.get("email_id"),
            "summary": point.payload.get("summary"),
            "request_type": point.payload.get("request_type"),
            "customer": point.payload.get("customer"),
            "project": point.payload.get("project"),
            "primary_route": point.payload.get("primary_route"),
            "assigned_staff": point.payload.get("assigned_staff"),
            "score": point.score,
        })

    return similar
