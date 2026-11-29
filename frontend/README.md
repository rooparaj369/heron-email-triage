# Heron Email Triage — Frontend Dashboard

Next.js 16 + TypeScript + Tailwind CSS 4 dashboard for the Heron Email Triage pipeline.

## What It Does

- **Example email buttons** — click to process any of the 4 bundled test emails
- **File upload** — upload PDF, images, audio, or text files for processing
- **Results display** — triage routing cards, confidence badges, requirements list, uncertainties panel
- **Raw JSON view** — full structured output for debugging

## Setup

```bash
npm install
```

Create `.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Development

```bash
npm run dev
```

Opens at http://localhost:3000. Requires the backend API running at the URL specified in `.env.local`.

## Production Build

```bash
npm run build
npm start
```

## Backend Connection

The dashboard connects to the FastAPI backend via `NEXT_PUBLIC_API_URL`. For local development, run:

```bash
cd ../src
uvicorn api:app --reload
```

For the deployed version, the frontend at Vercel connects to the Railway-hosted backend.

## Limitations

- File upload uses a file picker (no drag-and-drop)
- Single file upload per request
- Processing takes approximately 10–30 seconds per email (2 GPT-4o API calls)
