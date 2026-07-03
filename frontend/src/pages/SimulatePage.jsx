import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import VerdictBadge from "../components/VerdictBadge";
import ScoreBreakdown from "../components/ScoreBar";

const s = {
  page:      { padding: "24px 32px", maxWidth: 780, margin: "0 auto" },
  title:     { fontSize: 22, fontWeight: 700, color: "#1e3a5f", marginBottom: 6 },
  subtitle:  { fontSize: 13, color: "#6b7280", marginBottom: 24 },
  card:      { background: "#fff", borderRadius: 10, padding: "20px 24px",
               boxShadow: "0 1px 4px rgba(0,0,0,0.08)", marginBottom: 20 },
  label:     { display: "block", fontSize: 12, fontWeight: 600, color: "#374151",
               marginBottom: 4 },
  select:    { width: "100%", padding: "9px 12px", borderRadius: 6,
               border: "1px solid #d1d5db", fontSize: 13, background: "#fff" },
  btn:       { padding: "10px 24px", borderRadius: 6, border: "none", fontWeight: 700,
               fontSize: 14, cursor: "pointer", background: "#1e3a5f", color: "#fff",
               marginTop: 16 },
  banner:    { borderRadius: 8, padding: "10px 16px", marginBottom: 16, fontSize: 13 },
  row:       { display: "flex", gap: 8, marginBottom: 10, alignItems: "flex-start" },
  rowLabel:  { fontSize: 12, color: "#9ca3af", minWidth: 160 },
  rowVal:    { fontSize: 13, color: "#111827", fontWeight: 500 },
  pill:      { display: "inline-block", background: "#fef3c7", color: "#92400e",
               border: "1px solid #fbbf24", borderRadius: 10, padding: "1px 8px",
               fontSize: 11, fontWeight: 600, marginRight: 4 },
  code:      { background: "#f3f4f6", borderRadius: 4, padding: "2px 6px",
               fontSize: 12, fontFamily: "monospace", color: "#374151" },
  viewLink:  { color: "#2563eb", fontSize: 13, textDecoration: "none", fontWeight: 600 },
};

const USE_CASE_DESCRIPTIONS = {
  article_to_short_video:    "Article/blog converted to short social video",
  script_to_social:          "Script converted to social media variants",
  brand_post_to_promo_video: "Brand post converted to promo video",
  blog_to_explainer_video:   "Blog post converted to explainer video",
  multi_variant_campaign:    "Multi-variant campaign creative generation",
};

function InfoRow({ label, children }) {
  return (
    <div style={s.row}>
      <span style={s.rowLabel}>{label}</span>
      <span style={s.rowVal}>{children}</span>
    </div>
  );
}

export default function SimulatePage() {
  const [sampleJobs, setSampleJobs]     = useState([]);
  const [selected, setSelected]         = useState("");
  const [loading, setLoading]           = useState(false);
  const [loadingJobs, setLoadingJobs]   = useState(true);
  const [result, setResult]             = useState(null);
  const [resultDetail, setResultDetail] = useState(null);
  const [error, setError]               = useState(null);

  useEffect(() => {
    api.listSampleJobs()
      .then(d => {
        setSampleJobs(d.sample_jobs || []);
        if (d.sample_jobs?.length > 0) setSelected(d.sample_jobs[0].sample_job_id);
      })
      .catch(e => setError(e.message))
      .finally(() => setLoadingJobs(false));
  }, []);

  const selectedJob = sampleJobs.find(j => j.sample_job_id === selected);

  const run = async () => {
    if (!selected) return;
    setLoading(true);
    setError(null);
    setResult(null);
    setResultDetail(null);
    try {
      const sim = await api.simulate({ sample_job_id: selected });
      setResult(sim);
      // Fetch full detail immediately
      const detail = await api.getEvaluation(sim.evaluation_request_id);
      setResultDetail(detail);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const verdict  = resultDetail?.verdict;
  const override = resultDetail?.override;
  const activeVerdict = override?.override_verdict || verdict?.verdict;

  return (
    <div style={s.page}>
      <h1 style={s.title}>Simulation Tester</h1>
      <p style={s.subtitle}>
        Select a seeded sample job and run a full evaluation with mock data.
        No live provider traffic is used.
      </p>

      {/* ── Job Picker ── */}
      <div style={s.card}>
        <label style={s.label}>Select a Sample Job</label>
        {loadingJobs ? (
          <p style={{ color: "#9ca3af", fontSize: 13 }}>Loading sample jobs…</p>
        ) : (
          <select
            style={s.select}
            value={selected}
            onChange={e => { setSelected(e.target.value); setResult(null); setResultDetail(null); }}
          >
            {sampleJobs.map(j => (
              <option key={j.sample_job_id} value={j.sample_job_id}>
                {j.sample_job_id} — {j.use_case?.replace(/_/g, " ")}
                {j.provider ? ` (${j.provider})` : ""}
              </option>
            ))}
          </select>
        )}

        {selectedJob && (
          <div style={{ marginTop: 14, background: "#f9fafb", borderRadius: 8,
                        padding: "12px 16px", fontSize: 12, color: "#6b7280" }}>
            <strong style={{ color: "#374151" }}>Use case:</strong>{" "}
            {USE_CASE_DESCRIPTIONS[selectedJob.use_case] || selectedJob.use_case}
            {"  ·  "}
            <strong style={{ color: "#374151" }}>Provider:</strong>{" "}
            {selectedJob.provider || "—"}
            {"  ·  "}
            <strong style={{ color: "#374151" }}>Platform:</strong>{" "}
            {selectedJob.target_platform || "—"}
          </div>
        )}

        {error && (
          <div style={{ ...s.banner, background: "#fee2e2", color: "#991b1b", marginTop: 14 }}>
            {error}
          </div>
        )}

        <button style={{ ...s.btn, opacity: loading ? 0.65 : 1 }} onClick={run} disabled={loading || !selected}>
          {loading ? "Running Evaluation…" : "▶  Run Evaluation"}
        </button>
      </div>

      {/* ── Result ── */}
      {result && resultDetail && (
        <>
          {/* Quick summary banner */}
          <div style={{
            ...s.card,
            display: "flex", justifyContent: "space-between", alignItems: "center",
            background: "#f0fdf4", border: "1px solid #bbf7d0",
          }}>
            <div>
              <div style={{ fontWeight: 700, color: "#065f46", fontSize: 15, marginBottom: 4 }}>
                Evaluation Complete
              </div>
              <code style={s.code}>{result.evaluation_request_id}</code>
            </div>
            <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
              <VerdictBadge verdict={activeVerdict} />
              <Link to={`/evaluations/${result.evaluation_request_id}`} style={s.viewLink}>
                View Full Detail →
              </Link>
            </div>
          </div>

          {/* Scores */}
          <div style={s.card}>
            <div style={{ fontSize: 13, fontWeight: 700, color: "#6b7280",
                          textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 14 }}>
              Quality Scores
            </div>
            <ScoreBreakdown scores={verdict?.scores} />
          </div>

          {/* Verdict detail */}
          {verdict && (
            <div style={s.card}>
              <div style={{ fontSize: 13, fontWeight: 700, color: "#6b7280",
                            textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 14 }}>
                Verdict
              </div>
              <InfoRow label="Verdict"><VerdictBadge verdict={verdict.verdict} /></InfoRow>
              <InfoRow label="Next Action">
                <span style={s.code}>{verdict.recommended_next_action}</span>
              </InfoRow>
              <InfoRow label="Explanation">
                <span style={{ lineHeight: 1.6 }}>{verdict.explanation}</span>
              </InfoRow>
              {verdict.reason_codes.length > 0 && (
                <InfoRow label="Reason Codes">
                  <div>{verdict.reason_codes.map(c => <span key={c} style={s.pill}>{c}</span>)}</div>
                </InfoRow>
              )}
            </div>
          )}

          {/* Evaluator run summary */}
          {resultDetail.evaluator_runs.length > 0 && (
            <div style={s.card}>
              <div style={{ fontSize: 13, fontWeight: 700, color: "#6b7280",
                            textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 14 }}>
                Evaluator Runs
              </div>
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                <thead>
                  <tr>
                    {["Evaluator", "Status", "Time (ms)", "Reason Codes"].map(h => (
                      <th key={h} style={{ textAlign: "left", padding: "6px 10px",
                                          borderBottom: "1px solid #e5e7eb", color: "#6b7280",
                                          fontWeight: 600, textTransform: "uppercase",
                                          letterSpacing: "0.04em" }}>
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {resultDetail.evaluator_runs.map(run => (
                    <tr key={run.id}>
                      <td style={{ padding: "8px 10px", color: "#374151",
                                   textTransform: "capitalize", fontWeight: 500 }}>
                        {run.evaluator_type.replace(/_/g, " ")}
                      </td>
                      <td style={{ padding: "8px 10px" }}>
                        <VerdictBadge verdict={run.status} />
                      </td>
                      <td style={{ padding: "8px 10px", color: "#6b7280" }}>
                        {run.runtime_ms ?? "—"}
                      </td>
                      <td style={{ padding: "8px 10px" }}>
                        {(run.result_json?.triggered_reason_codes || []).map(c => (
                          <span key={c} style={s.pill}>{c}</span>
                        ))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {/* Raw JSON toggle */}
          <RawJson data={resultDetail} />
        </>
      )}
    </div>
  );
}

function RawJson({ data }) {
  const [open, setOpen] = useState(false);
  return (
    <div style={{ marginBottom: 20 }}>
      <button
        onClick={() => setOpen(o => !o)}
        style={{ background: "none", border: "1px solid #d1d5db", borderRadius: 6,
                 padding: "6px 14px", fontSize: 12, cursor: "pointer", color: "#6b7280" }}
      >
        {open ? "▲ Hide" : "▼ Show"} Raw JSON
      </button>
      {open && (
        <pre style={{ marginTop: 10, background: "#1e293b", color: "#e2e8f0",
                      borderRadius: 8, padding: 16, fontSize: 11,
                      overflowX: "auto", lineHeight: 1.6 }}>
          {JSON.stringify(data, null, 2)}
        </pre>
      )}
    </div>
  );
}
