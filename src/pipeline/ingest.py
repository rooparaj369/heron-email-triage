from __future__ import annotations

import base64
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import fitz
from dotenv import load_dotenv

load_dotenv()

SUPPORTED_PDF = {".pdf"}
SUPPORTED_IMAGE = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
SUPPORTED_AUDIO = {".mp3", ".wav", ".m4a", ".ogg", ".webm", ".mp4"}
SUPPORTED_TEXT = {".txt", ".eml", ".html", ".htm"}


@dataclass
class ImageContent:
    data_b64: str
    mime_type: str
    label: str
    source_file: str
    page: int | None = None


@dataclass
class IngestedEmail:
    email_id: str
    text: str
    images: list[ImageContent] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    attachment_names: list[str] = field(default_factory=list)
    source_type: str = "pdf"


MIN_IMAGE_SIZE = 5_000
MAX_IMAGES_PER_PDF = 10
MAX_IMAGE_DIMENSION = 2048
PAGE_RENDER_DPI = 150
MAX_TOTAL_IMAGES = 15


# --- PDF handling ---

def _extract_text_from_pdf(pdf_path: Path) -> str:
    doc = fitz.open(str(pdf_path))
    pages = []
    for page in doc:
        pages.append(page.get_text())
    doc.close()
    return "\n\n".join(pages)


def _render_pages_as_images(pdf_path: Path, label_prefix: str) -> list[ImageContent]:
    doc = fitz.open(str(pdf_path))
    images: list[ImageContent] = []
    for page_num, page in enumerate(doc):
        pix = page.get_pixmap(dpi=PAGE_RENDER_DPI)
        image_bytes = pix.tobytes("png")
        images.append(ImageContent(
            data_b64=base64.b64encode(image_bytes).decode(),
            mime_type="image/png",
            label=f"{label_prefix} page {page_num + 1} (full page render)",
            source_file=pdf_path.name,
            page=page_num + 1,
        ))
    doc.close()
    return images


def _extract_images_from_pdf(pdf_path: Path, label_prefix: str) -> list[ImageContent]:
    doc = fitz.open(str(pdf_path))
    images: list[ImageContent] = []
    seen_xrefs: set[int] = set()

    for page_num, page in enumerate(doc):
        for img_info in page.get_images(full=True):
            xref = img_info[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)

            base_image = doc.extract_image(xref)
            if not base_image:
                continue

            image_bytes = base_image["image"]
            if len(image_bytes) < MIN_IMAGE_SIZE:
                continue

            ext = base_image.get("ext", "png")
            mime = f"image/{ext}" if ext != "jpg" else "image/jpeg"

            images.append(ImageContent(
                data_b64=base64.b64encode(image_bytes).decode(),
                mime_type=mime,
                label=f"{label_prefix} page {page_num + 1}",
                source_file=pdf_path.name,
                page=page_num + 1,
            ))

            if len(images) >= MAX_IMAGES_PER_PDF:
                break
        if len(images) >= MAX_IMAGES_PER_PDF:
            break

    doc.close()
    return images


# --- Image handling ---

def _load_standalone_image(img_path: Path, label: str) -> ImageContent | None:
    suffix = img_path.suffix.lower()
    mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png",
                ".gif": "image/gif", ".webp": "image/webp", ".bmp": "image/bmp"}
    mime = mime_map.get(suffix)
    if not mime:
        return None

    data = img_path.read_bytes()
    if len(data) < MIN_IMAGE_SIZE:
        return None

    return ImageContent(
        data_b64=base64.b64encode(data).decode(),
        mime_type=mime,
        label=label,
        source_file=img_path.name,
    )


# --- Audio handling (Whisper transcription) ---

def _transcribe_audio(audio_path: Path) -> str:
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    with open(audio_path, "rb") as f:
        transcript = client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="text",
        )
    return transcript


# --- Text/email handling ---

def _read_text_file(text_path: Path) -> str:
    return text_path.read_text(encoding="utf-8", errors="replace")


# --- Email metadata parsing ---

def _parse_email_metadata(text: str) -> dict:
    metadata: dict = {}
    patterns = {
        "subject": r"^(.+?)$",
        "from": r"From\s+(.+?)(?:\n|$)",
        "date": r"Date\s+(.+?)(?:\n|$)",
        "to": r"To\s+(.+?)(?:\n|$)",
        "cc": r"Cc\s+(.+?)(?:\n|$)",
    }

    lines = text.split("\n")
    if len(lines) > 1:
        for line in lines[:10]:
            line = line.strip()
            if not line or line == "Outlook":
                continue
            for key, pattern in patterns.items():
                if key == "subject" and key not in metadata:
                    if not any(line.startswith(prefix) for prefix in ["From", "Date", "To", "Cc", "EXTERNAL"]):
                        metadata["subject"] = line
                        break
                elif line.startswith(key.capitalize()) or line.startswith(key.upper()):
                    match = re.search(pattern, line)
                    if match:
                        metadata[key] = match.group(1).strip()

    return metadata


# --- Attachment discovery ---

def _find_attachments(email_path: Path) -> list[Path]:
    parent = email_path.parent
    stem = email_path.stem

    match = re.match(r"(Heron_\d+)", stem)
    if not match:
        return []

    base_name = match.group(1)
    attachments: list[Path] = []

    for p in sorted(parent.iterdir()):
        if p == email_path:
            continue
        if p.name.startswith(f"{base_name}_attachment") and p.suffix.lower() == ".pdf":
            attachments.append(p)

    attachments_dir = parent / f"{base_name}_attachments"
    if attachments_dir.is_dir():
        for p in sorted(attachments_dir.iterdir()):
            if p.is_file():
                attachments.append(p)

    attachments.sort(key=lambda p: p.stat().st_size)
    return attachments


# --- Format detection and unified ingestion ---

def detect_format(file_path: Path) -> str:
    suffix = file_path.suffix.lower()
    if suffix in SUPPORTED_PDF:
        return "pdf"
    if suffix in SUPPORTED_IMAGE:
        return "image"
    if suffix in SUPPORTED_AUDIO:
        return "audio"
    if suffix in SUPPORTED_TEXT:
        return "text"
    raise ValueError(f"Unsupported file format: {suffix}")


def ingest(file_path: str | Path) -> IngestedEmail:
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    fmt = detect_format(file_path)

    if fmt == "pdf":
        return _ingest_pdf(file_path)
    elif fmt == "image":
        return _ingest_image(file_path)
    elif fmt == "audio":
        return _ingest_audio(file_path)
    elif fmt == "text":
        return _ingest_text(file_path)


def _ingest_pdf(email_path: Path) -> IngestedEmail:
    email_id = email_path.stem
    email_text = _extract_text_from_pdf(email_path)
    metadata = _parse_email_metadata(email_text)

    has_text = bool(email_text.strip())
    if has_text:
        email_images = _extract_images_from_pdf(email_path, f"{email_id} email")
    else:
        email_images = _render_pages_as_images(email_path, f"{email_id} email")

    attachments = _find_attachments(email_path)
    attachment_names: list[str] = []
    all_images = list(email_images)

    for att_path in attachments:
        attachment_names.append(att_path.name)

        if att_path.suffix.lower() == ".pdf":
            att_text = _extract_text_from_pdf(att_path)
            if att_text.strip():
                email_text += f"\n\n--- Attachment: {att_path.name} ---\n{att_text}"
                att_images = _extract_images_from_pdf(att_path, f"attachment:{att_path.stem}")
            else:
                att_images = _render_pages_as_images(att_path, f"attachment:{att_path.stem}")
            all_images.extend(att_images)

        elif att_path.suffix.lower() in SUPPORTED_IMAGE:
            img = _load_standalone_image(att_path, f"attachment:{att_path.name}")
            if img:
                all_images.append(img)

    if len(all_images) > MAX_TOTAL_IMAGES:
        dropped_count = len(all_images) - MAX_TOTAL_IMAGES
        print(f"  Warning: {len(all_images)} images found, capped at {MAX_TOTAL_IMAGES}. {dropped_count} image(s) dropped.")
        all_images = all_images[:MAX_TOTAL_IMAGES]
        metadata["images_truncated"] = True
        metadata["images_total_found"] = len(all_images) + dropped_count
        metadata["images_dropped"] = dropped_count

    return IngestedEmail(
        email_id=email_id,
        text=email_text,
        images=all_images,
        metadata=metadata,
        attachment_names=attachment_names,
        source_type="pdf",
    )


def _ingest_image(image_path: Path) -> IngestedEmail:
    email_id = image_path.stem
    img = _load_standalone_image(image_path, f"{email_id} (uploaded image)")

    return IngestedEmail(
        email_id=email_id,
        text="[Image input — no text content. See attached image.]",
        images=[img] if img else [],
        metadata={},
        attachment_names=[image_path.name],
        source_type="image",
    )


def _ingest_audio(audio_path: Path) -> IngestedEmail:
    email_id = audio_path.stem
    print(f"  Transcribing audio with Whisper: {audio_path.name}...")
    transcript = _transcribe_audio(audio_path)

    return IngestedEmail(
        email_id=email_id,
        text=f"[Voicemail transcription]\n\n{transcript}",
        images=[],
        metadata={"source": "voicemail", "original_file": audio_path.name},
        attachment_names=[audio_path.name],
        source_type="audio",
    )


def _ingest_text(text_path: Path) -> IngestedEmail:
    email_id = text_path.stem
    text = _read_text_file(text_path)
    metadata = _parse_email_metadata(text)

    return IngestedEmail(
        email_id=email_id,
        text=text,
        images=[],
        metadata=metadata,
        attachment_names=[],
        source_type="text",
    )


# Keep backward compatibility
def ingest_email(email_path: str | Path) -> IngestedEmail:
    return ingest(email_path)
