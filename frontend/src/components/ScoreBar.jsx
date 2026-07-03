import React from "react";

const DIM_LABELS = {
  relevance: "Relevance",
  publishability: "Publishability",
  brand_fit: "Brand Fit",
  edit_burden: "Edit Burden",
  retry_reason_score: "Retry Reason",
};

function scoreColor(score) {
  if (score == null) return "#d1d5db";
  if (score >= 4.0) return "#34d399";
  if (score >= 3.0) return "#fbbf24";
  return "#f87171";
}

function ScoreBar({ label, score }) {
  const pct = score != null ? ((score - 1) / 4) * 100 : 0;
  const color = scoreColor(score);
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 3 }}>
        <span style={{ fontSize: 13, color: "#374151" }}>{label}</span>
        <span style={{ fontSize: 13, fontWeight: 700, color: "#111827" }}>
          {score != null ? score.toFixed(1) : "—"}
        </span>
      </div>
      <div style={{ background: "#e5e7eb", borderRadius: 4, height: 8, overflow: "hidden" }}>
        <div
          style={{
            width: `${pct}%`,
            background: color,
            height: "100%",
            borderRadius: 4,
            transition: "width 0.4s ease",
          }}
        />
      </div>
    </div>
  );
}

export default function ScoreBreakdown({ scores }) {
  if (!scores) return <p style={{ color: "#9ca3af" }}>No scores available.</p>;
  return (
    <div>
      {Object.entries(DIM_LABELS).map(([key, label]) => (
        <ScoreBar key={key} label={label} score={scores[key]} />
      ))}
    </div>
  );
}
