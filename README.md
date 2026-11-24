# Heron Email Triage

AI-assisted email triage and requirements extraction for Heron Joinery.

## Overview

This proof-of-concept pipeline ingests customer emails (including photos, scanned documents, and handwritten notes), extracts structured requirements, and routes them to the appropriate department and staff member.

**Pipeline:** Ingest → Extract → Understand → Standardise → Triage

## Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/heron-email-triage.git
cd heron-email-triage

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt

# Set your API key
cp .env.example .env
# Edit .env and add your API key
```

## Usage

```bash
# Run the Streamlit web app
streamlit run app.py

# Or process a single email from the command line
python main.py --input "Example_Emails/Heron_1.pdf"

# Process all example emails
python main.py --all
```

## Project Structure

```
├── app.py                  # Streamlit web interface
├── main.py                 # CLI entry point
├── pipeline/
│   ├── ingest.py           # PDF/image parsing and text extraction
│   ├── extract.py          # LLM-based information extraction
│   ├── standardise.py      # Schema mapping and validation
│   └── triage.py           # Department and staff routing
├── config/
│   └── staff_directory.json  # Configurable staff routing directory
├── Example_Emails/         # Provided test emails and attachments
├── output/                 # Structured results for each email
├── docs/
│   └── technical_explanation.md  # Architecture and design writeup
└── heron_mail_sorter_explained.html  # Visual explainer
```

## Technology

- **Python 3.10+**
- **Claude API** (multimodal LLM for extraction and reasoning)
- **Streamlit** (web interface)
- **PyMuPDF (fitz)** (PDF parsing and image extraction)
- **Pydantic** (schema validation)

## Assessment Criteria

| Criterion | Weight |
|-----------|--------|
| Understanding and extraction | 20% |
| Standardisation and requirements understanding | 20% |
| Triage and business reasoning | 20% |
| Handling difficult or ambiguous inputs | 15% |
| Engineering and architecture | 15% |
| Communication and commercial awareness | 10% |
