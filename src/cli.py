import argparse
import json
import sys
from pathlib import Path

from pipeline.ingest import ingest_email
from pipeline.extract import extract
from pipeline.triage import triage
from pipeline.database import init_db, save_result
from pipeline.vectors import init_collection, store_email

PROJECT_ROOT = Path(__file__).resolve().parent.parent

EXAMPLE_EMAILS = [
    PROJECT_ROOT / "data" / "examples" / "Heron_1.pdf",
    PROJECT_ROOT / "data" / "examples" / "Heron_2.pdf",
    PROJECT_ROOT / "data" / "examples" / "Heron_3.pdf",
    PROJECT_ROOT / "data" / "examples" / "Heron_4.pdf",
]


def process_email(email_path: str | Path, model: str = "gpt-4o", output_dir: str | None = None) -> dict:
    path = Path(email_path)
    print(f"\n{'='*60}")
    print(f"Processing: {path.name}")
    print(f"{'='*60}")

    print("  [1/3] Ingesting email and attachments...")
    ingested = ingest_email(path)
    print(f"         Text: {len(ingested.text)} chars | Images: {len(ingested.images)} | Attachments: {ingested.attachment_names}")

    print("  [2/3] Extracting information via GPT-4o...")
    extracted = extract(ingested, model=model)
    print(f"         Type: {extracted.request_type.value} | Requirements: {len(extracted.requirements)} | Uncertainties: {len(extracted.uncertainties)}")

    print("  [3/3] Triaging and routing...")
    result = triage(extracted, model=model)
    if result.triage:
        print(f"         Route: {result.triage.primary_route.value} (confidence: {result.triage.confidence:.0%})")
    if result.staff_routing:
        print(f"         Staff: {result.staff_routing.recommended_staff} ({result.staff_routing.role})")

    out_dir = Path(output_dir) if output_dir else PROJECT_ROOT / "output"
    out_dir.mkdir(exist_ok=True)
    out_file = out_dir / f"{path.stem.lower()}_result.json"
    result_dict = result.model_dump(mode="json")
    with open(out_file, "w") as f:
        json.dump(result_dict, f, indent=2)
    print(f"         Saved: {out_file}")

    try:
        save_result(result_dict)
        print("         Saved to Neon SQL database")
    except Exception as e:
        print(f"         Warning: DB save failed: {e}")

    try:
        store_email(result.email_id, result.summary, result_dict)
        print("         Stored in Qdrant vector DB")
    except Exception as e:
        print(f"         Warning: Qdrant store failed: {e}")

    return result_dict


def print_summary(results: list[dict]):
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"{'Email':<15} {'Type':<20} {'Route':<30} {'Staff':<20}")
    print(f"{'-'*15} {'-'*20} {'-'*30} {'-'*20}")

    for r in results:
        email_id = r.get("email_id", "?")
        req_type = r.get("request_type", "?")
        route = r.get("triage", {}).get("primary_route", "?") if r.get("triage") else "?"
        staff = r.get("staff_routing", {}).get("recommended_staff", "?") if r.get("staff_routing") else "?"
        print(f"{email_id:<15} {req_type:<20} {route:<30} {staff:<20}")


def main():
    parser = argparse.ArgumentParser(description="Heron Email Triage Pipeline")
    parser.add_argument("--input", type=str, help="Path to an input file (PDF, image, audio, or text)")
    parser.add_argument("--all", action="store_true", help="Process all example emails")
    parser.add_argument("--model", type=str, default="gpt-4o", help="OpenAI model to use (default: gpt-4o)")
    parser.add_argument("--output", type=str, default=None, help="Output directory (default: project-root/output)")
    parser.add_argument("--init-db", action="store_true", help="Initialise the database and Qdrant collection")
    args = parser.parse_args()

    if args.init_db:
        print("Initialising database...")
        init_db()
        print("Initialising Qdrant collection...")
        init_collection()
        print("Done.")
        return

    if not args.input and not args.all:
        parser.print_help()
        print("\nError: specify --input <path> or --all")
        sys.exit(1)

    if args.input:
        process_email(args.input, model=args.model, output_dir=args.output)
    elif args.all:
        results = []
        for email_path in EXAMPLE_EMAILS:
            try:
                result = process_email(email_path, model=args.model, output_dir=args.output)
                results.append(result)
            except Exception as e:
                print(f"\n  ERROR processing {email_path}: {e}")
                results.append({"email_id": Path(email_path).stem, "error": str(e)})
        print_summary(results)


if __name__ == "__main__":
    main()
