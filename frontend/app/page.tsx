"use client";

import { useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const EXAMPLE_EMAILS = [
  { name: "Heron_1", label: "Sash window remedial — 21 Alpha Road" },
  { name: "Heron_2", label: "Top sash not staying up — 212 Mont Cour" },
  { name: "Heron_3", label: "Remedial images via WhatsApp" },
  { name: "Heron_4", label: "Doorset quotation — Murray Cottages" },
];

type TriageResult = {
  email_id: string;
  customer?: { value: string; confidence: number };
  organisation?: { value: string; confidence: number };
  project?: { value: string; confidence: number };
  site_address?: { value: string; confidence: number };
  reference?: { value: string; confidence: number };
  request_type: string;
  summary: string;
  requirements: Array<{
    description: string;
    dimensions?: string;
    quantity?: number | string;
    material?: string;
    finish?: string;
    opening_direction?: string;
    source: string;
    confidence: number;
    notes?: string;
  }>;
  deadline?: { value: string; confidence: number };
  defects: Array<{ value: string; source: string; confidence: number }>;
  required_action?: string;
  missing_information: string[];
  uncertainties: Array<{
    field: string;
    issue: string;
    suggested_value?: string;
    confidence: number;
    human_verification_recommended: boolean;
  }>;
  triage?: {
    primary_route: string;
    secondary_route?: string;
    reason: string;
    confidence: number;
    human_review_required: boolean;
    human_review_reason?: string;
  };
  staff_routing?: {
    recommended_staff: string;
    role: string;
    team: string;
    reason: string;
    confidence: number;
  };
};

function ConfidenceBadge({ confidence }: { confidence: number }) {
  const pct = Math.round(confidence * 100);
  const color =
    pct >= 80
      ? "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200"
      : pct >= 60
        ? "bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200"
        : "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200";
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${color}`}>
      {pct}%
    </span>
  );
}

export default function Home() {
  const [result, setResult] = useState<TriageResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [step, setStep] = useState("");

  async function processExample(name: string) {
    setLoading(true);
    setError(null);
    setResult(null);
    setStep("Ingesting email and attachments...");

    try {
      const res = await fetch(`${API_BASE}/process-example/${name}`, {
        method: "POST",
      });
      const text = await res.text();
      if (!res.ok) {
        let detail = `Server error (${res.status})`;
        try {
          const parsed = JSON.parse(text);
          detail = parsed.detail || detail;
        } catch {
          if (text) detail = text.slice(0, 200);
        }
        throw new Error(detail);
      }
      setStep("Complete!");
      setResult(JSON.parse(text));
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }

  async function handleUpload(file: File) {
    setLoading(true);
    setError(null);
    setResult(null);
    setStep("Uploading and processing...");

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API_BASE}/process`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || "Processing failed");
      }
      setStep("Complete!");
      const data = await res.json();
      setResult(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950">
      <header className="border-b border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <img src="/heron-logo.svg" alt="Heron Joinery" className="h-10 w-auto" />
            <div>
              <h1 className="text-xl font-semibold text-gray-900 dark:text-white">
                Heron Email Triage
              </h1>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                AI-assisted email triage and requirements extraction
              </p>
            </div>
          </div>
          <a
            href={`${API_BASE}/docs`}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm text-blue-600 dark:text-blue-400 hover:underline"
          >
            API Docs
          </a>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left panel - Input */}
          <div className="lg:col-span-1 space-y-6">
            <div className="bg-white dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-800 p-5">
              <h2 className="text-sm font-semibold text-gray-900 dark:text-white mb-4 uppercase tracking-wide">
                Example Emails
              </h2>
              <div className="space-y-2">
                {EXAMPLE_EMAILS.map((email) => (
                  <button
                    key={email.name}
                    onClick={() => processExample(email.name)}
                    disabled={loading}
                    className="w-full text-left px-4 py-3 rounded-lg border border-gray-200 dark:border-gray-700 hover:border-blue-300 dark:hover:border-blue-600 hover:bg-blue-50 dark:hover:bg-blue-950 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    <div className="font-medium text-sm text-gray-900 dark:text-white">
                      {email.name}
                    </div>
                    <div className="text-xs text-gray-500 dark:text-gray-400">
                      {email.label}
                    </div>
                  </button>
                ))}
              </div>
            </div>

            <div className="bg-white dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-800 p-5">
              <h2 className="text-sm font-semibold text-gray-900 dark:text-white mb-4 uppercase tracking-wide">
                Upload Input
              </h2>
              <label className="flex flex-col items-center justify-center w-full h-32 border-2 border-dashed border-gray-300 dark:border-gray-600 rounded-lg cursor-pointer hover:border-blue-400 dark:hover:border-blue-500 transition-colors">
                <div className="text-center">
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    Click to choose a file
                  </p>
                  <p className="text-xs text-gray-400 dark:text-gray-500 mt-1">
                    PDF, images, audio, or text
                  </p>
                </div>
                <input
                  type="file"
                  accept=".pdf,.jpg,.jpeg,.png,.gif,.webp,.bmp,.mp3,.wav,.m4a,.ogg,.txt,.eml,.html"
                  className="hidden"
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) handleUpload(file);
                  }}
                  disabled={loading}
                />
              </label>
            </div>

            {loading && (
              <div className="bg-blue-50 dark:bg-blue-950 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
                <div className="flex items-center gap-3">
                  <div className="animate-spin h-4 w-4 border-2 border-blue-500 border-t-transparent rounded-full" />
                  <span className="text-sm text-blue-700 dark:text-blue-300">
                    {step}
                  </span>
                </div>
              </div>
            )}

            {error && (
              <div className="bg-red-50 dark:bg-red-950 border border-red-200 dark:border-red-800 rounded-lg p-4">
                <p className="text-sm text-red-700 dark:text-red-300">{error}</p>
              </div>
            )}
          </div>

          {/* Right panel - Results */}
          <div className="lg:col-span-2 space-y-6">
            {!result && !loading && (
              <div className="bg-white dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-800 p-12 text-center">
                <p className="text-gray-400 dark:text-gray-500">
                  Select an example email or upload a PDF to get started.
                </p>
              </div>
            )}

            {result && (
              <>
                {/* Triage routing */}
                {result.triage && (
                  <div className="bg-white dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-800 p-5">
                    <h2 className="text-sm font-semibold text-gray-900 dark:text-white mb-4 uppercase tracking-wide">
                      Triage Routing
                    </h2>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div className="bg-green-50 dark:bg-green-950 rounded-lg p-4 border border-green-200 dark:border-green-800">
                        <div className="text-xs text-green-600 dark:text-green-400 font-medium mb-1">
                          Primary Route
                        </div>
                        <div className="text-lg font-semibold text-green-900 dark:text-green-100">
                          {result.triage.primary_route}
                        </div>
                        <ConfidenceBadge confidence={result.triage.confidence} />
                      </div>
                      {result.staff_routing && (
                        <div className="bg-blue-50 dark:bg-blue-950 rounded-lg p-4 border border-blue-200 dark:border-blue-800">
                          <div className="text-xs text-blue-600 dark:text-blue-400 font-medium mb-1">
                            Assigned Staff
                          </div>
                          <div className="text-lg font-semibold text-blue-900 dark:text-blue-100">
                            {result.staff_routing.recommended_staff}
                          </div>
                          <div className="text-xs text-blue-600 dark:text-blue-400">
                            {result.staff_routing.role}
                          </div>
                        </div>
                      )}
                    </div>
                    <p className="mt-3 text-sm text-gray-600 dark:text-gray-400">
                      {result.triage.reason}
                    </p>
                    {result.triage.human_review_required && (
                      <div className="mt-3 bg-yellow-50 dark:bg-yellow-950 border border-yellow-200 dark:border-yellow-800 rounded-lg p-3">
                        <p className="text-sm text-yellow-800 dark:text-yellow-200 font-medium">
                          Human review required:{" "}
                          {result.triage.human_review_reason}
                        </p>
                      </div>
                    )}
                  </div>
                )}

                {/* Summary & customer info */}
                <div className="bg-white dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-800 p-5">
                  <h2 className="text-sm font-semibold text-gray-900 dark:text-white mb-3 uppercase tracking-wide">
                    Summary
                  </h2>
                  <p className="text-gray-700 dark:text-gray-300 mb-4">
                    {result.summary}
                  </p>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                    {result.customer && (
                      <div>
                        <div className="text-xs text-gray-500 dark:text-gray-400">Customer</div>
                        <div className="text-sm font-medium text-gray-900 dark:text-white flex items-center gap-2">
                          {result.customer.value}
                          <ConfidenceBadge confidence={result.customer.confidence} />
                        </div>
                      </div>
                    )}
                    {result.project && (
                      <div>
                        <div className="text-xs text-gray-500 dark:text-gray-400">Project</div>
                        <div className="text-sm font-medium text-gray-900 dark:text-white flex items-center gap-2">
                          {result.project.value}
                          <ConfidenceBadge confidence={result.project.confidence} />
                        </div>
                      </div>
                    )}
                    <div>
                      <div className="text-xs text-gray-500 dark:text-gray-400">Type</div>
                      <div className="text-sm font-medium text-gray-900 dark:text-white capitalize">
                        {result.request_type.replace("_", " ")}
                      </div>
                    </div>
                    {result.site_address && (
                      <div>
                        <div className="text-xs text-gray-500 dark:text-gray-400">Address</div>
                        <div className="text-sm font-medium text-gray-900 dark:text-white">
                          {result.site_address.value}
                        </div>
                      </div>
                    )}
                    {result.reference && (
                      <div>
                        <div className="text-xs text-gray-500 dark:text-gray-400">Reference</div>
                        <div className="text-sm font-medium text-gray-900 dark:text-white">
                          {result.reference.value}
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                {/* Requirements */}
                {result.requirements.length > 0 && (
                  <div className="bg-white dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-800 p-5">
                    <h2 className="text-sm font-semibold text-gray-900 dark:text-white mb-4 uppercase tracking-wide">
                      Requirements ({result.requirements.length})
                    </h2>
                    <div className="space-y-3">
                      {result.requirements.map((req, i) => (
                        <div
                          key={i}
                          className="border border-gray-100 dark:border-gray-800 rounded-lg p-3"
                        >
                          <div className="flex items-start justify-between">
                            <span className="text-sm font-medium text-gray-900 dark:text-white">
                              {req.description}
                            </span>
                            <ConfidenceBadge confidence={req.confidence} />
                          </div>
                          <div className="mt-2 flex flex-wrap gap-3 text-xs text-gray-500 dark:text-gray-400">
                            {req.dimensions && <span>Dimensions: {req.dimensions}</span>}
                            {req.quantity && <span>Qty: {req.quantity}</span>}
                            {req.material && <span>Material: {req.material}</span>}
                            {req.opening_direction && <span>Opening: {req.opening_direction}</span>}
                            <span className="capitalize">
                              Source: {req.source.replace("_", " ")}
                            </span>
                          </div>
                          {req.notes && (
                            <p className="mt-1 text-xs text-gray-400 dark:text-gray-500 italic">
                              {req.notes}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Uncertainties & Missing Info */}
                {(result.uncertainties.length > 0 ||
                  result.missing_information.length > 0) && (
                  <div className="bg-white dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-800 p-5">
                    <h2 className="text-sm font-semibold text-gray-900 dark:text-white mb-4 uppercase tracking-wide">
                      Uncertainties & Missing Info
                    </h2>
                    {result.uncertainties.map((u, i) => (
                      <div
                        key={i}
                        className="mb-3 bg-yellow-50 dark:bg-yellow-950 border border-yellow-200 dark:border-yellow-800 rounded-lg p-3"
                      >
                        <div className="flex items-center gap-2">
                          <span className="text-sm font-medium text-yellow-900 dark:text-yellow-100">
                            {u.field}:
                          </span>
                          <span className="text-sm text-yellow-700 dark:text-yellow-300">
                            {u.issue}
                          </span>
                          <ConfidenceBadge confidence={u.confidence} />
                        </div>
                        {u.suggested_value && (
                          <p className="text-xs text-yellow-600 dark:text-yellow-400 mt-1">
                            Suggested: {u.suggested_value}
                          </p>
                        )}
                        {u.human_verification_recommended && (
                          <p className="text-xs text-yellow-600 dark:text-yellow-400 mt-1 font-medium">
                            Human verification recommended
                          </p>
                        )}
                      </div>
                    ))}
                    {result.missing_information.length > 0 && (
                      <div className="mt-3">
                        <div className="text-xs font-medium text-gray-500 dark:text-gray-400 mb-2">
                          Missing Information
                        </div>
                        <ul className="list-disc list-inside text-sm text-gray-600 dark:text-gray-400 space-y-1">
                          {result.missing_information.map((item, i) => (
                            <li key={i}>{item}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}

                {/* Raw JSON */}
                <details className="bg-white dark:bg-gray-900 rounded-lg border border-gray-200 dark:border-gray-800 p-5">
                  <summary className="text-sm font-semibold text-gray-900 dark:text-white cursor-pointer uppercase tracking-wide">
                    Raw JSON Output
                  </summary>
                  <pre className="mt-4 text-xs bg-gray-50 dark:bg-gray-950 p-4 rounded-lg overflow-x-auto">
                    {JSON.stringify(result, null, 2)}
                  </pre>
                </details>
              </>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
