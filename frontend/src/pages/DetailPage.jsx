import React, { useEffect, useState } from "react";
import { useParams, Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import VerdictBadge from "../components/VerdictBadge";
import ScoreBreakdown from "../components/ScoreBar";

/* ── Styles ─────────────────────────────────────────────── */
const s = {
  page:      { padding: "24px 32px", maxWidth: 900, margin: "0 auto" },
  back:      { color: "#2563eb", fontSize: 13, textDecoration: "none",
               display: "inline-block", marginBottom: 16 },
  card:      { background: "#fff", borderRadius: 10, padding: "20px 24px",
               boxShadow: "0 1px 4px rgba(0,0,0,0.08)", marginBottom: 20 },
  cardTitle: { fontSize: 14, fontWeight: 700, color: "#6b7280",
               textTransform: "uppercase", letterSpacing: "0.06em", marginBottom: 14 },
  row:       { display: "flex", gap: 8, marginBottom: 8, alignItems: "flex-start" },
  label:     { fontSize: 12, color: "#9ca3af", minWidth: 150 },
  value:     { fontSize: 13, color: "#111827", fontWeight: 500, flex: 1 },
  code:      { background: "#f3f4f6", borderRadius: 4, padding: "2px 6px",
               fontSize: 12, fontFamily: "monospace", color: "#374151" },
  pill:      { display: "inline-block", background: "#fef3c7", color: "#92400e",
               border: "1px solid #fbbf24", borderRadius: 10, padding: "1px 8px",
               fontSize: 11, fontWeight: 600, marginRight: 4 },
  btn:       { padding: "8px 18px", borderRadius: 6, border: "none",
               fontWeight: 600, fontSize: 13, cursor: "pointer" },
  btnPrimary:{ background: "#2563eb", color: "#fff" },
  btnDanger: { background: "#dc2626", color: "#fff" },
  input:     { width: "100%", padding: "8px 12px", borderRadius: 6,
               border: "1px solid #d1d5db", fontSize: 13, marginTop: 4 },
  textarea:  { width: "100%", padding: "8px 12px", borderRadius: 6,
               border: "1px solid #d1d5db", fontSize: 13, marginTop: 4,
               minHeight: 72, resize: "vertical" },
  select:    { width: "100%", padding: "8px 12px", borderRadius: 6,
               border: "1px solid #d1d5db", fontSize: 13, marginTop: 4,
               background: "#fff" },
  banner:    { borderRadius: 8, padding: "10px 16px", marginBottom: 16, fontSize: 13 },
};

const VERDICTS = ["approve", "warn", "retry", "escalate", "reject"];

/* ── Helpers ─────────────────────────────────────────────── */
function fmt(iso) {
  return iso ? new Date(iso).toLocaleString() : "—";
}

function InfoRow({ label, children }) {
  return (
    <div style={s.row}>
      <span style={s.label}>{label}</span>
      <span style={s.value}>{children}</span>
    </div>
  );
}

function Section({ title, children }) {
  return (
    <div style={s.card}>
      <div style={s.cardTitle}>{title}</div>
      {children}
    </div>
  );
}

/* ── Override Form ───────────────────────────────────────── */
function OverrideForm({ evalId, originalVerdict, onSuccess }) {
  const [newVerdict, setNewVerdict] = useState("approve");
  const [reason, setReason] = useState("");
  const [reviewerId, setReviewerId] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const submit = async () => {
    if (reason.trim().length < 5) {
      setError("Override reason must be at least 5 characters.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      await api.overrideVerdict(evalId, {
        override_verdict: newVerdict,
        override_reason: reason.trim(),
        reviewer_id: reviewerId.trim() || undefined,
      });
      onSuccess();
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ marginTop: 8 }}>
      {error && (
        <div style={{ ...s.banner, background: "#fee2e2", color: "#991b1b" }}>
          {error}
        </div>
      )}
      <div style={{ marginBottom: 12 }}>
        <label style={{ fontSize: 12, color: "#6b7280", fontWeight: 600 }}>
          New Verdict
        </label>
        <select style={s.select} value={newVerdict} onChange={e => setNewVerdict(e.target.value)}>
          {VERDICTS.map(v => (
            <option key={v} value={v} disabled={v === originalVerdict}>
              {v}{v === originalVerdict ? " (current)" : ""}
            </option>
          ))}
        </select>
      </div>
      <div style={{ marginBottom: 12 }}>
        <label style={{ fontSize: 12, color: "#6b7280", fontWeight: 600 }}>
          Reviewer ID <span style={{ fontWeight: 400 }}>(optional)</span>
        </label>
        <input
          style={s.input}
          placeholder="e.g. reviewer@incubrix.com"
          value={reviewerId}
          onChange={e => setReviewerId(e.target.value)}
        />
      </div>
      <div style={{ marginBottom: 14 }}>
        <label style={{ fontSize: 12, color: "#6b7280", fontWeight: 600 }}>
          Override Reason <span style={{ color: "#ef4444" }}>*</span>
        </label>
        <textarea
          style={s.textarea}
          placeholder="Explain why the system verdict is being overridden…"
          value={reason}
          onChange={e => setReason(e.target.value)}
        />
      </div>
      <button
        style={{ ...s.btn, ...s.btnDanger, opacity: loading ? 0.6 : 1 }}
        onClick={submit}
        disabled={loading}
      >
        {loading ? "Saving…" : "Submit Override"}
      </button>
    </div>
  );
}

/* ── Evaluator Run Accordion ─────────────────────────────── */
function EvaluatorRunRow({ run }) {
  const [open, setOpen] = useState(false);
  const typeColors = {
    metadata:    "#dbeafe",
    rules:       "#ede9fe",
    ai_assisted: "#d1fae5",
  };
  const bg = typeColors[run.evaluator_type] || "#f3f4f6";
  return (
    <div style={{ marginBottom: 8, borderRadius: 8, overflow: "hidden",
                  border: "1px solid #e5e7eb" }}>
      <div
        onClick={() => setOpen(o => !o)}
        style={{ display: "flex", justifyContent: "space-between", alignItems: "center",
                 padding: "9px 14px", background: bg, cursor: "pointer" }}
      >
        <span style={{ fontWeight: 600, fontSize: 13, textTransform: "capitalize" }}>
          {run.evaluator_type.replace(/_/g, " ")} evaluator
        </span>
        <span style={{ display: "flex", gap: 10, alignItems: "center" }}>
          <VerdictBadge verdict={run.status} />
          <span style={{ fontSize: 11, color: "#6b7280" }}>
            {run.runtime_ms != null ? `${run.runtime_ms}ms` : ""}
          </span>
          <span style={{ fontSize: 13, color: "#6b7280" }}>{open ? "▲" : "▼"}</span>
        </span>
      </div>
      {open && (
        <pre style={{ margin: 0, padding: "12px 14px", background: "#f9fafb",
                      fontSize: 11, overflowX: "auto", color: "#374151",
                      lineHeight: 1.6 }}>
          {JSON.stringify(run.result_json, null, 2)}
        </pre>
      )}
    </div>
  );
}

/* ── Main Page ───────────────────────────────────────────── */
export default function DetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData]         = useState(null);
  const [loading, setLoading]   = useState(true);
  const [error, setError]       = useState(null);
  const [showOverride, setShowOverride] = useState(false);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getEvaluation(id);
      setData(res);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [id]);

  if (loading) return (
    <div style={{ textAlign: "center", padding: 80, color: "#9ca3af" }}>Loading…</div>
  );
  if (error) return (
    <div style={{ ...s.page }}>
      <div style={{ ...s.banner, background: "#fee2e2", color: "#991b1b" }}>
        Error: {error}
      </div>
      <Link to="/" style={s.back}>← Back to Queue</Link>
    </div>
  );
  if (!data) return null;

  const verdict   = data.verdict;
  const override  = data.override;
  const runs      = data.evaluator_runs || [];
  const payload   = {}; // request_payload not exposed in list, inferred from use_case
  const activeVerdict = override?.override_verdict || verdict?.verdict;

  return (
    <div style={s.page}>
      <Link to="/" style={s.back}>← Back to Queue</Link>

      {/* ── Header ── */}
      <div style={{ ...s.card, display: "flex", justifyContent: "space-between",
                    alignItems: "flex-start" }}>
        <div>
          <div style={{ fontSize: 18, fontWeight: 700, color: "#1e3a5f", marginBottom: 6 }}>
            Evaluation Detail
          </div>
          <code style={{ fontSize: 11, color: "#9ca3af" }}>{data.evaluation_request_id}</code>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          {override && (
            <span style={{ fontSize: 11, color: "#7c3aed", fontWeight: 600,
                           background: "#ede9fe", padding: "2px 8px", borderRadius: 10 }}>
              OVERRIDDEN
            </span>
          )}
          <VerdictBadge verdict={activeVerdict} />
        </div>
      </div>

      {/* ── Job Info ── */}
      <Section title="Job Information">
        <InfoRow label="Job ID"><code style={s.code}>{data.job_id}</code></InfoRow>
        <InfoRow label="Use Case">{data.use_case.replace(/_/g, " ")}</InfoRow>
        <InfoRow label="Status"><VerdictBadge verdict={data.status} /></InfoRow>
        <InfoRow label="Simulation Mode">{data.simulation_mode ? "Yes" : "No"}</InfoRow>
        <InfoRow label="Created">{fmt(data.created_at)}</InfoRow>
        <InfoRow label="Completed">{fmt(data.completed_at)}</InfoRow>
      </Section>

      {/* ── Scores ── */}
      {verdict && (
        <Section title="Quality Scores">
          <ScoreBreakdown scores={verdict.scores} />
        </Section>
      )}

      {/* ── Verdict ── */}
      {verdict && (
        <Section title="Verdict">
          <InfoRow label="System Verdict">
            <VerdictBadge verdict={verdict.verdict} />
          </InfoRow>
          <InfoRow label="Next Action">
            <span style={s.code}>{verdict.recommended_next_action}</span>
          </InfoRow>
          <InfoRow label="Explanation">
            <span style={{ fontSize: 13, color: "#374151", lineHeight: 1.6 }}>
              {verdict.explanation}
            </span>
          </InfoRow>
          {verdict.reason_codes.length > 0 && (
            <InfoRow label="Reason Codes">
              <div>
                {verdict.reason_codes.map(c => (
                  <span key={c} style={s.pill}>{c}</span>
                ))}
              </div>
            </InfoRow>
          )}
          <InfoRow label="Policy Version">v{verdict.policy_version}</InfoRow>
        </Section>
      )}

      {/* ── Override ── */}
      {override ? (
        <Section title="Human Override">
          <div style={{ ...s.banner, background: "#ede9fe", color: "#5b21b6" }}>
            This evaluation was manually overridden.
          </div>
          <InfoRow label="Original Verdict">
            <VerdictBadge verdict={override.original_verdict} />
          </InfoRow>
          <InfoRow label="Override Verdict">
            <VerdictBadge verdict={override.override_verdict} />
          </InfoRow>
          <InfoRow label="Reason">{override.override_reason}</InfoRow>
          {override.reviewer_id && (
            <InfoRow label="Reviewer">{override.reviewer_id}</InfoRow>
          )}
          <InfoRow label="Overridden At">{fmt(override.created_at)}</InfoRow>
        </Section>
      ) : verdict && data.status === "completed" ? (
        <Section title="Human Override">
          <p style={{ fontSize: 13, color: "#6b7280", marginBottom: 14 }}>
            The system verdict is <strong>{verdict.verdict}</strong>. If you believe
            this is incorrect, you can override it below.
          </p>
          {showOverride ? (
            <OverrideForm
              evalId={id}
              originalVerdict={verdict.verdict}
              onSuccess={() => { setShowOverride(false); load(); }}
            />
          ) : (
            <button
              style={{ ...s.btn, background: "#7c3aed", color: "#fff" }}
              onClick={() => setShowOverride(true)}
            >
              Override Verdict
            </button>
          )}
        </Section>
      ) : null}

      {/* ── Evaluator Runs ── */}
      {runs.length > 0 && (
        <Section title={`Evaluator Runs (${runs.length})`}>
          {runs.map(run => (
            <EvaluatorRunRow key={run.id} run={run} />
          ))}
        </Section>
      )}
    </div>
  );
}
