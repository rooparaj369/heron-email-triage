from __future__ import annotations

import json
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from pipeline.ingest import ingest_email
from pipeline.extract import extract
from pipeline.triage import triage
from pipeline.database import init_db, save_result, get_all_results, get_result_by_id, get_staff_from_db, sync_staff_from_json
from pipeline.vectors import init_collection, store_email, find_similar

PROJECT_ROOT = Path(__file__).resolve().parent.parent

app = FastAPI(
    title="Heron Email Triage API",
    description="AI-assisted email triage and requirements extraction for Heron Joinery",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    try:
        init_db()
    except Exception as e:
        print(f"Warning: Could not initialise database: {e}")
    try:
        init_collection()
    except Exception as e:
        print(f"Warning: Could not initialise Qdrant collection: {e}")


@app.get("/")
def root():
    return {"service": "Heron Email Triage API", "status": "running"}


@app.post("/process")
async def process_email_endpoint(
    file: UploadFile = File(...),
    model: str = Query(default="gpt-4o"),
):
    suffix = Path(file.filename).suffix.lower()
    supported = {".pdf", ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp",
                 ".mp3", ".wav", ".m4a", ".ogg", ".webm", ".mp4",
                 ".txt", ".eml", ".html", ".htm"}
    if suffix not in supported:
        raise HTTPException(status_code=400, detail=f"Unsupported file format: {suffix}")

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        ingested = ingest_email(tmp_path)
        ingested.email_id = Path(file.filename).stem

        extracted = extract(ingested, model=model)
        result = triage(extracted, model=model)
        result_dict = result.model_dump(mode="json")

        try:
            save_result(result_dict)
        except Exception as e:
            print(f"Warning: Could not save to database: {e}")

        try:
            store_email(result.email_id, result.summary, result_dict)
        except Exception as e:
            print(f"Warning: Could not store in Qdrant: {e}")

        return JSONResponse(content=result_dict)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        Path(tmp_path).unlink(missing_ok=True)


@app.post("/process-example/{email_name}")
def process_example(
    email_name: str,
    model: str = Query(default="gpt-4o"),
):
    email_path = PROJECT_ROOT / "data" / "examples" / f"{email_name}.pdf"
    if not email_path.exists():
        raise HTTPException(status_code=404, detail=f"Example email not found: {email_name}")

    ingested = ingest_email(email_path)
    extracted = extract(ingested, model=model)
    result = triage(extracted, model=model)
    result_dict = result.model_dump(mode="json")

    try:
        save_result(result_dict)
    except Exception as e:
        print(f"Warning: Could not save to database: {e}")

    try:
        store_email(result.email_id, result.summary, result_dict)
    except Exception as e:
        print(f"Warning: Could not store in Qdrant: {e}")

    output_dir = PROJECT_ROOT / "output"
    output_dir.mkdir(exist_ok=True)
    out_file = output_dir / f"{email_name.lower()}_result.json"
    with open(out_file, "w") as f:
        json.dump(result_dict, f, indent=2)

    return JSONResponse(content=result_dict)


@app.get("/results")
def list_results():
    try:
        return get_all_results()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/results/{email_id}")
def get_result(email_id: str):
    result = get_result_by_id(email_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"No result found for {email_id}")
    return result


@app.get("/similar")
def search_similar(
    query: str = Query(..., description="Search query text"),
    limit: int = Query(default=5, ge=1, le=20),
):
    try:
        return find_similar(query, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/staff")
def list_staff():
    try:
        return get_staff_from_db()
    except Exception:
        config_path = PROJECT_ROOT / "config" / "staff_directory.json"
        if config_path.exists():
            with open(config_path) as f:
                data = json.load(f)
            return data.get("staff", [])
        return []


@app.post("/staff/sync")
def sync_staff():
    try:
        sync_staff_from_json()
        return {"status": "synced"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/examples")
def list_examples():
    examples_dir = PROJECT_ROOT / "data" / "examples"
    emails = []
    for p in sorted(examples_dir.glob("Heron_*.pdf")):
        if "attachment" not in p.name and "attachments" not in p.name:
            emails.append({
                "name": p.stem,
                "filename": p.name,
                "size_kb": round(p.stat().st_size / 1024, 1),
            })
    return emails
