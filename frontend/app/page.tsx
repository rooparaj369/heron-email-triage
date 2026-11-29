"use client";

import { useState } from "react";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const EXAMPLE_EMAILS = [
  { name: "Heron_1", label: "Sash window remedial", detail: "21 Alpha Road" },
  { name: "Heron_2", label: "Top sash not staying up", detail: "212 Mont Cour" },
  { name: "Heron_3", label: "Remedial images", detail: "WhatsApp photos" },
  { name: "Heron_4", label: "Doorset quotation", detail: "Murray Cottages, Edinburgh" },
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
      ? "bg-emerald-100 text-emerald-700"
      : pct >= 60
        ? "bg-amber-100 text-amber-700"
        : "bg-red-100 text-red-700";
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${color}`}>
      {pct}%
    </span>
  );
}

function SectionCard({ title, children, className = "" }: { title: string; children: React.ReactNode; className?: string }) {
  return (
    <div className={`bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden ${className}`}>
      <div className="px-5 py-3 border-b border-gray-100 bg-gray-50/50">
        <h2 className="text-xs font-bold text-gray-500 uppercase tracking-wider">{title}</h2>
      </div>
      <div className="p-5">{children}</div>
    </div>
  );
}

export default function Home() {
  const [result, setResult] = useState<TriageResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [step, setStep] = useState("");
  const [activeEmail, setActiveEmail] = useState<string | null>(null);

  async function processExample(name: string) {
    setLoading(true);
    setError(null);
    setResult(null);
    setActiveEmail(name);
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
    setActiveEmail(null);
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
    <div className="min-h-screen bg-gradient-to-br from-emerald-50 via-white to-teal-50">
      {/* Header */}
      <header className="bg-emerald-800 text-white shadow-lg">
        <div className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-white/15 flex items-center justify-center">
              <svg className="w-6 h-6 text-emerald-200" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
              </svg>
            </div>
            <div>
              <h1 className="text-xl font-bold tracking-tight">
                Heron Joinery
                <span className="font-normal text-emerald-200 ml-2">Email Triage</span>
              </h1>
              <p className="text-xs text-emerald-300">
                AI-assisted extraction and requirements routing
              </p>
            </div>
          </div>
          <a
            href={`${API_BASE}/docs`}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm text-emerald-200 hover:text-white border border-emerald-600 hover:border-emerald-400 px-4 py-2 rounded-lg transition-colors"
          >
            API Docs
          </a>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left panel */}
          <div className="lg:col-span-1 space-y-5">
            <SectionCard title="Example Emails">
              <div className="space-y-2">
                {EXAMPLE_EMAILS.map((email) => (
                  <button
                    key={email.name}
                    onClick={() => processExample(email.name)}
                    disabled={loading}
                    className={`w-full text-left px-4 py-3 rounded-lg border transition-all disabled:opacity-50 disabled:cursor-not-allowed ${
                      activeEmail === email.name
                        ? "border-emerald-400 bg-emerald-50 shadow-sm"
                        : "border-gray-200 hover:border-emerald-300 hover:bg-emerald-50/50"
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-sm text-gray-800">{email.name}</span>
                      {activeEmail === email.name && result && (
                        <span className="w-2 h-2 rounded-full bg-emerald-500" />
                      )}
                    </div>
                    <div className="text-xs text-gray-500 mt-0.5">{email.label}</div>
                    <div className="text-xs text-gray-400">{email.detail}</div>
                  </button>
                ))}
              </div>
            </SectionCard>

            <SectionCard title="Upload Input">
              <label className="flex flex-col items-center justify-center w-full h-28 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-emerald-400 hover:bg-emerald-50/30 transition-colors group">
                <div className="text-center">
                  <svg className="w-6 h-6 mx-auto text-gray-400 group-hover:text-emerald-500 transition-colors mb-1" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 005.25 21h13.5A2.25 2.25 0 0021 18.75V16.5m-13.5-9L12 3m0 0l4.5 4.5M12 3v13.5" />
                  </svg>
                  <p className="text-sm text-gray-500 group-hover:text-emerald-600">
                    Click to choose a file
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">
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
            </SectionCard>

            {loading && (
              <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-4 shadow-sm">
                <div className="flex items-center gap-3">
                  <div className="animate-spin h-4 w-4 border-2 border-emerald-600 border-t-transparent rounded-full" />
                  <span className="text-sm text-emerald-700 font-medium">{step}</span>
                </div>
              </div>
            )}

            {error && (
              <div className="bg-red-50 border border-red-200 rounded-xl p-4 shadow-sm">
                <p className="text-sm text-red-700">{error}</p>
              </div>
            )}
          </div>

          {/* Right panel */}
          <div className="lg:col-span-2 space-y-5">
            {!result && !loading && (
              <div className="bg-white rounded-xl border border-gray-100 shadow-sm p-16 text-center">
                <svg className="w-12 h-12 mx-auto text-gray-300 mb-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M21.75 6.75v10.5a2.25 2.25 0 01-2.25 2.25h-15a2.25 2.25 0 01-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0019.5 4.5h-15a2.25 2.25 0 00-2.25 2.25m19.5 0v.243a2.25 2.25 0 01-1.07 1.916l-7.5 4.615a2.25 2.25 0 01-2.36 0L3.32 8.91a2.25 2.25 0 01-1.07-1.916V6.75" />
                </svg>
                <p className="text-gray-400 text-sm">
                  Select an example email or upload a file to get started
                </p>
              </div>
            )}

            {result && (
              <>
                {/* Triage routing */}
                {result.triage && (
                  <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
                    <div className="bg-emerald-800 px-5 py-4">
                      <h2 className="text-xs font-bold text-emerald-200 uppercase tracking-wider mb-3">
                        Triage Routing
                      </h2>
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <div className="bg-white/10 backdrop-blur rounded-lg p-4">
                          <div className="text-xs text-emerald-300 font-medium mb-1">Primary Route</div>
                          <div className="text-lg font-bold text-white">
                            {result.triage.primary_route}
                          </div>
                          <div className="mt-1">
                            <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/30 text-emerald-200 font-semibold">
                              {Math.round(result.triage.confidence * 100)}%
                            </span>
                          </div>
                        </div>
                        {result.staff_routing && (
                          <div className="bg-white/10 backdrop-blur rounded-lg p-4">
                            <div className="text-xs text-emerald-300 font-medium mb-1">Assigned Staff</div>
                            <div className="text-lg font-bold text-white">
                              {result.staff_routing.recommended_staff}
                            </div>
                            <div className="text-xs text-emerald-300 mt-0.5">
                              {result.staff_routing.role}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                    <div className="p-5">
                      <p className="text-sm text-gray-600">{result.triage.reason}</p>
                      {result.triage.human_review_required && (
                        <div className="mt-3 bg-amber-50 border border-amber-200 rounded-lg p-3 flex items-start gap-2">
                          <svg className="w-4 h-4 text-amber-500 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                            <path fillRule="evenodd" d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625L8.485 2.495zM10 6a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 6zm0 9a1 1 0 100-2 1 1 0 000 2z" clipRule="evenodd" />
                          </svg>
                          <p className="text-sm text-amber-800 font-medium">
                            Human review required: {result.triage.human_review_reason}
                          </p>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {/* Summary */}
                <SectionCard title="Summary">
                  <p className="text-gray-700 mb-4 leading-relaxed">{result.summary}</p>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                    {result.customer && (
                      <div className="bg-gray-50 rounded-lg p-3">
                        <div className="text-xs text-gray-400 mb-0.5">Customer</div>
                        <div className="text-sm font-semibold text-gray-800 flex items-center gap-2">
                          {result.customer.value}
                          <ConfidenceBadge confidence={result.customer.confidence} />
                        </div>
                      </div>
                    )}
                    {result.project && (
                      <div className="bg-gray-50 rounded-lg p-3">
                        <div className="text-xs text-gray-400 mb-0.5">Project</div>
                        <div className="text-sm font-semibold text-gray-800 flex items-center gap-2">
                          {result.project.value}
                          <ConfidenceBadge confidence={result.project.confidence} />
                        </div>
                      </div>
                    )}
                    <div className="bg-gray-50 rounded-lg p-3">
                      <div className="text-xs text-gray-400 mb-0.5">Type</div>
                      <div className="text-sm font-semibold text-gray-800 capitalize">
                        {result.request_type.replace("_", " ")}
                      </div>
                    </div>
                    {result.site_address && (
                      <div className="bg-gray-50 rounded-lg p-3">
                        <div className="text-xs text-gray-400 mb-0.5">Address</div>
                        <div className="text-sm font-semibold text-gray-800">
                          {result.site_address.value}
                        </div>
                      </div>
                    )}
                    {result.reference && (
                      <div className="bg-gray-50 rounded-lg p-3">
                        <div className="text-xs text-gray-400 mb-0.5">Reference</div>
                        <div className="text-sm font-semibold text-gray-800">
                          {result.reference.value}
                        </div>
                      </div>
                    )}
                  </div>
                </SectionCard>

                {/* Requirements */}
                {result.requirements.length > 0 && (
                  <SectionCard title={`Requirements (${result.requirements.length})`}>
                    <div className="space-y-2">
                      {result.requirements.map((req, i) => (
                        <div
                          key={i}
                          className="bg-gray-50 rounded-lg p-3 hover:bg-emerald-50/50 transition-colors"
                        >
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex items-start gap-2">
                              <span className="text-xs font-bold text-emerald-700 bg-emerald-100 rounded px-1.5 py-0.5 mt-0.5">
                                {i + 1}
                              </span>
                              <span className="text-sm font-medium text-gray-800">
                                {req.description}
                              </span>
                            </div>
                            <ConfidenceBadge confidence={req.confidence} />
                          </div>
                          <div className="mt-2 ml-6 flex flex-wrap gap-2">
                            {req.dimensions && (
                              <span className="text-xs bg-white border border-gray-200 rounded px-2 py-0.5 text-gray-600">
                                {req.dimensions}
                              </span>
                            )}
                            {req.quantity && (
                              <span className="text-xs bg-white border border-gray-200 rounded px-2 py-0.5 text-gray-600">
                                Qty: {req.quantity}
                              </span>
                            )}
                            {req.material && (
                              <span className="text-xs bg-white border border-gray-200 rounded px-2 py-0.5 text-gray-600">
                                {req.material}
                              </span>
                            )}
                            {req.opening_direction && (
                              <span className="text-xs bg-white border border-gray-200 rounded px-2 py-0.5 text-gray-600">
                                {req.opening_direction}
                              </span>
                            )}
                            <span className="text-xs bg-emerald-50 border border-emerald-200 rounded px-2 py-0.5 text-emerald-600 capitalize">
                              {req.source.replace("_", " ")}
                            </span>
                          </div>
                          {req.notes && (
                            <p className="mt-1.5 ml-6 text-xs text-gray-400 italic">
                              {req.notes}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  </SectionCard>
                )}

                {/* Defects */}
                {result.defects && result.defects.length > 0 && (
                  <SectionCard title={`Defects (${result.defects.length})`}>
                    <div className="space-y-2">
                      {result.defects.map((d, i) => (
                        <div key={i} className="bg-red-50 rounded-lg p-3 border border-red-100">
                          <div className="flex items-start justify-between">
                            <span className="text-sm text-red-800">{d.value}</span>
                            <ConfidenceBadge confidence={d.confidence} />
                          </div>
                          <span className="text-xs text-red-500 capitalize mt-1 inline-block">
                            Source: {d.source.replace("_", " ")}
                          </span>
                        </div>
                      ))}
                    </div>
                  </SectionCard>
                )}

                {/* Uncertainties & Missing Info */}
                {(result.uncertainties.length > 0 || result.missing_information.length > 0) && (
                  <SectionCard title="Uncertainties & Missing Info">
                    {result.uncertainties.map((u, i) => (
                      <div
                        key={i}
                        className="mb-2 bg-amber-50 border border-amber-200 rounded-lg p-3"
                      >
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-sm font-semibold text-amber-900">{u.field}:</span>
                          <span className="text-sm text-amber-700">{u.issue}</span>
                          <ConfidenceBadge confidence={u.confidence} />
                        </div>
                        {u.suggested_value && (
                          <p className="text-xs text-amber-600 mt-1">
                            Suggested: {u.suggested_value}
                          </p>
                        )}
                        {u.human_verification_recommended && (
                          <p className="text-xs text-amber-600 mt-1 font-semibold flex items-center gap-1">
                            <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                              <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a.75.75 0 000 1.5h.253a.25.25 0 01.244.304l-.459 2.066A1.75 1.75 0 0010.747 15H11a.75.75 0 000-1.5h-.253a.25.25 0 01-.244-.304l.459-2.066A1.75 1.75 0 009.253 9H9z" clipRule="evenodd" />
                            </svg>
                            Human verification recommended
                          </p>
                        )}
                      </div>
                    ))}
                    {result.missing_information.length > 0 && (
                      <div className={result.uncertainties.length > 0 ? "mt-3 pt-3 border-t border-gray-100" : ""}>
                        <div className="text-xs font-semibold text-gray-500 mb-2">Missing Information</div>
                        <ul className="space-y-1">
                          {result.missing_information.map((item, i) => (
                            <li key={i} className="text-sm text-gray-600 flex items-start gap-2">
                              <span className="text-amber-400 mt-1">&#9679;</span>
                              {item}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </SectionCard>
                )}

                {/* Raw JSON */}
                <details className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
                  <summary className="px-5 py-3 bg-gray-50/50 text-xs font-bold text-gray-500 uppercase tracking-wider cursor-pointer hover:bg-gray-100 transition-colors">
                    Raw JSON Output
                  </summary>
                  <pre className="p-5 text-xs bg-gray-900 text-emerald-400 overflow-x-auto leading-relaxed">
                    {JSON.stringify(result, null, 2)}
                  </pre>
                </details>
              </>
            )}
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-gray-200 mt-12 bg-white/50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <p className="text-xs text-gray-400">
            Proof of concept &mdash; AI-assisted email triage pipeline
          </p>
          <p className="text-xs text-gray-400">
            Built with GPT-4o, FastAPI, Next.js
          </p>
        </div>
      </footer>
    </div>
  );
}
